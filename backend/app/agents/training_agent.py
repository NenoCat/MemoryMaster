import uuid
import json
import random
import asyncio
import difflib
import re
from typing import List, Dict, Any, Optional
from .base import BaseAgent
from ..models.schemas import (
    Question, TrainingMode, TrainingStartResponse,
    AnswerSubmitResponse, ContentChunk
)
from ..core.llm import llm_client


class TrainingAgent(BaseAgent):
    """训练智能体：使用 LLM 生成训练题目、评估答案"""

    def __init__(self):
        super().__init__("TrainingAgent")

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理训练请求"""
        action = input_data.get("action")

        if action == "start":
            return await self._start_training(input_data)
        elif action == "evaluate":
            return await self._evaluate_answer(input_data)

        return {"error": "Unknown action"}

    async def _start_training(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """开始训练会话 - 支持薄弱点优先"""
        chunks = input_data.get("chunks", [])
        mode = input_data.get("mode", TrainingMode.FILL_BLANK)
        question_count = max(int(input_data.get("question_count", 5)), 1)
        user_id = input_data.get("user_id")
        learning_records = input_data.get("learning_records", [])

        # 分析薄弱点：统计每个 chunk 的错误率
        weak_chunk_ids = self._analyze_weak_chunks(learning_records)

        # 优先选择薄弱点内容
        selected_chunks = self._select_chunks_with_priority(
            chunks, weak_chunk_ids, question_count
        )

        # 并行生成所有题目（限制并发数避免触发速率限制）
        semaphore = asyncio.Semaphore(5)

        async def generate_with_limit(chunk):
            async with semaphore:
                return await self._generate_question_with_llm(chunk, mode)

        tasks = [generate_with_limit(chunk) for chunk in selected_chunks]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        questions = []
        for result in results:
            if isinstance(result, Exception):
                print(f"生成题目失败: {result}")
                continue
            if result:
                questions.append(result)

        session_id = str(uuid.uuid4())

        return {
            "session_id": session_id,
            "task_id": session_id,
            "questions": questions,
            "status": "pending",
            "progress": 0
        }

    def _analyze_weak_chunks(self, learning_records: List[Dict[str, Any]]) -> List[str]:
        """分析薄弱内容块：返回错误率高的 chunk_id 列表"""
        if not learning_records:
            return []

        chunk_stats: Dict[str, Dict[str, Any]] = {}

        for record in learning_records:
            chunk_id = record.get("chunk_id")
            if not chunk_id:
                continue

            if chunk_id not in chunk_stats:
                chunk_stats[chunk_id] = {"total": 0, "correct": 0}

            chunk_stats[chunk_id]["total"] += 1
            if record.get("correct", False):
                chunk_stats[chunk_id]["correct"] += 1

        # 计算错误率并筛选薄弱点（错误率 > 50% 且至少练习过 2 次）
        weak_chunks = []
        for chunk_id, stats in chunk_stats.items():
            if stats["total"] >= 2:
                error_rate = 1 - (stats["correct"] / stats["total"])
                if error_rate > 0.5:
                    weak_chunks.append(chunk_id)

        # 按错误率排序
        weak_chunks.sort(
            key=lambda cid: (1 - chunk_stats[cid]["correct"] / chunk_stats[cid]["total"]),
            reverse=True
        )

        return weak_chunks

    def _select_chunks_with_priority(
        self,
        chunks: List[Dict[str, Any]],
        weak_chunk_ids: List[str],
        question_count: int
    ) -> List[Dict[str, Any]]:
        """优先选择薄弱点内容块，再随机选择其他内容"""
        if not chunks or question_count <= 0:
            return []

        # 将 chunks 分为薄弱点和其他
        weak_chunks = [c for c in chunks if c.get("id") in weak_chunk_ids]
        other_chunks = [c for c in chunks if c.get("id") not in weak_chunk_ids]

        selected = []

        # 优先选择薄弱点（最多占 60%）
        weak_quota = min(len(weak_chunks), int(question_count * 0.6))
        if weak_chunks and weak_quota > 0:
            selected.extend(random.sample(weak_chunks, min(weak_quota, len(weak_chunks))))

        # 剩余名额随机选择其他内容
        remaining = question_count - len(selected)
        if remaining > 0 and other_chunks:
            selected.extend(random.sample(
                other_chunks,
                min(remaining, len(other_chunks))
            ))

        # 如果还不够，从所有 chunks 中补充
        if len(selected) < question_count and len(chunks) > len(selected):
            remaining_ids = {c.get("id") for c in selected}
            extra_chunks = [c for c in chunks if c.get("id") not in remaining_ids]
            if extra_chunks:
                needed = question_count - len(selected)
                selected.extend(random.sample(extra_chunks, min(needed, len(extra_chunks))))

        # 打乱顺序，避免总是先出薄弱点
        random.shuffle(selected)

        return selected

    async def _generate_question_with_llm(
        self,
        chunk: Dict[str, Any],
        mode: TrainingMode
    ) -> Optional[Question]:
        """使用 LLM 生成题目（同时预生成答案和提示）"""
        content = chunk.get("content", "")
        keywords = chunk.get("keywords", [])
        chunk_id = chunk.get("id", "")
        content_id = chunk.get("content_id", "")

        if mode == TrainingMode.FILL_BLANK:
            return await self._generate_fill_blank_question(
                content, keywords, chunk_id, content_id
            )
        elif mode == TrainingMode.CHOICE:
            return await self._generate_choice_question(
                content, keywords, chunk_id, content_id
            )
        elif mode == TrainingMode.VOICE:
            return await self._generate_voice_question(
                content, keywords, chunk_id, content_id
            )

        return None

    async def _generate_fill_blank_question(
        self,
        content: str,
        keywords: List[str],
        chunk_id: str,
        content_id: str
    ) -> Question:
        """生成填空题（同时预生成答案和提示）"""
        system_prompt = """你是一个专业的教育题目生成专家。请根据给定的内容生成一道填空题。

要求：
1. 选择内容中最重要的关键词作为填空处
2. 用 "____" 替换关键词
3. 确保填空后句子仍然通顺
4. 提供准确的答案
5. 提供 1-2 个有用的提示（提示不要直接透露答案，而是引导思考）

请以 JSON 格式返回：
{
    "question": "填空题题干",
    "answer": "正确答案",
    "hints": ["提示1", "提示2"]
}"""

        user_message = f"内容：{content}\n关键词：{', '.join(keywords)}"

        try:
            response = await llm_client.chat(system_prompt, user_message, temperature=0.5)
            result = self._parse_json_response(response)

            return Question(
                id=str(uuid.uuid4()),
                content_id=content_id,
                chunk_id=chunk_id,
                mode=TrainingMode.FILL_BLANK,
                question=result.get("question", ""),
                answer=result.get("answer", ""),
                hints=result.get("hints", [])
            )
        except Exception as e:
            print(f"LLM 生成填空题失败: {e}")
            return self._fallback_fill_blank(content, keywords, chunk_id, content_id)

    async def _generate_choice_question(
        self,
        content: str,
        keywords: List[str],
        chunk_id: str,
        content_id: str
    ) -> Question:
        """生成选择题（同时预生成答案和提示）"""
        system_prompt = """你是一个专业的教育题目生成专家。请根据给定的内容生成一道选择题。

要求：
1. 基于内容设计一个明确的问题
2. 提供 4 个选项，其中只有 1 个正确答案
3. 错误选项要有一定迷惑性，但不能是明显错误
4. 选项长度尽量保持一致
5. 提供 1 个有用的提示（提示不要直接透露答案）

请以 JSON 格式返回：
{
    "question": "选择题题干",
    "options": ["选项A", "选项B", "选项C", "选项D"],
    "answer": "正确答案",
    "hints": ["提示1"]
}"""

        user_message = f"内容：{content}\n关键词：{', '.join(keywords)}"

        try:
            response = await llm_client.chat(system_prompt, user_message, temperature=0.5)
            result = self._parse_json_response(response)

            return Question(
                id=str(uuid.uuid4()),
                content_id=content_id,
                chunk_id=chunk_id,
                mode=TrainingMode.CHOICE,
                question=result.get("question", ""),
                options=result.get("options", []),
                answer=result.get("answer", ""),
                hints=result.get("hints", [])
            )
        except Exception as e:
            print(f"LLM 生成选择题失败: {e}")
            return self._fallback_choice(content, keywords, chunk_id, content_id)

    async def _generate_voice_question(
        self,
        content: str,
        keywords: List[str],
        chunk_id: str,
        content_id: str
    ) -> Question:
        """生成语音背诵题：用户选择文章/chunk，直接返回原文用于背诵匹配

        流程说明：
        1. 用户在前端选择要背诵的文章或 chunk
        2. 后端直接返回该 chunk 的原文作为标准文本
        3. 前端显示原文内容供用户参考背诵
        4. 用户进行语音背诵，语音服务将语音转为文字
        5. 提交识别后的文字，后端与原文进行相似度匹配，判断背诵准确度
        
        注意：此模式不使用 LLM 生成题目，只使用语音识别（STT）进行语音转文字，
        然后使用规则（相似度匹配）判断背诵准确度。
        """
        return Question(
            id=str(uuid.uuid4()),
            content_id=content_id,
            chunk_id=chunk_id,
            mode=TrainingMode.VOICE,
            question=content,  # 显示原文内容供用户背诵
            answer=content,    # 标准原文，用于后续匹配
            hints=[
                "请先阅读并理解原文内容",
                "可以在理解文意的基础上进行背诵",
                "注意段落之间的逻辑关系",
                "如果卡住了，可以先记住关键词再串联起来"
            ]
        )

    async def _evaluate_answer(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """评估用户答案：基于预生成的标准答案进行快速评估，不调用 LLM

        评估策略根据题目模式不同而不同：
        - fill_blank: 精确匹配（去除空格和标点），容错率较低
        - choice: 精确匹配选项
        - voice: 计算语音识别文本与原文的相似度
        - 其他模式: 计算语义相似度，容错率较高
        """
        correct_answer = input_data.get("correct_answer", "")
        user_answer = input_data.get("answer", "")
        question = input_data.get("question", "")
        mode = input_data.get("mode", TrainingMode.FILL_BLANK)

        # 清理输入
        correct_answer = (correct_answer or "").strip()
        user_answer = (user_answer or "").strip()

        if not user_answer:
            return {
                "correct": False,
                "score": 0.0,
                "correct_answer": correct_answer,
                "explanation": "未提交答案",
                "suggestions": ["请提交你的答案后再进行评估"]
            }

        # 根据不同模式选择评估策略
        if mode == TrainingMode.CHOICE or mode == "choice":
            return self._evaluate_choice(correct_answer, user_answer)
        elif mode == TrainingMode.FILL_BLANK or mode == "fill_blank":
            return self._evaluate_fill_blank(correct_answer, user_answer)
        elif mode == TrainingMode.VOICE or mode == "voice":
            return self._evaluate_voice(correct_answer, user_answer)
        else:
            return self._evaluate_generic(correct_answer, user_answer)

    def _evaluate_choice(self, correct_answer: str, user_answer: str) -> Dict[str, Any]:
        """评估选择题：精确匹配"""
        is_correct = correct_answer.strip() == user_answer.strip()
        score = 100.0 if is_correct else 0.0

        return {
            "correct": is_correct,
            "score": score,
            "correct_answer": correct_answer,
            "explanation": "回答正确" if is_correct else "回答错误",
            "suggestions": [] if is_correct else [f"正确答案是：{correct_answer}"]
        }

    def _evaluate_fill_blank(self, correct_answer: str, user_answer: str) -> Dict[str, Any]:
        """评估填空题：去除空格和标点后进行匹配，允许一定容错"""
        # 清理：去除空格、标点，统一小写
        def clean(text):
            return re.sub(r'[^\w\u4e00-\u9fff]', '', text.lower())

        clean_correct = clean(correct_answer)
        clean_user = clean(user_answer)

        if not clean_correct:
            return self._evaluate_generic(correct_answer, user_answer)

        # 完全匹配
        if clean_correct == clean_user:
            score = 100.0
            is_correct = True
            explanation = "回答正确"
            suggestions = []
        else:
            # 计算相似度
            similarity = difflib.SequenceMatcher(None, clean_correct, clean_user).ratio()
            score = similarity * 100
            is_correct = score >= 80

            if is_correct:
                explanation = f"回答基本正确（相似度 {score:.1f}%），但有细微差别"
                suggestions = [f"标准答案是：{correct_answer}", "注意用词准确性"]
            else:
                explanation = f"回答不够准确（相似度 {score:.1f}%）"
                suggestions = [f"正确答案是：{correct_answer}", "建议对照原文复习关键词"]

        return {
            "correct": is_correct,
            "score": round(score, 1),
            "correct_answer": correct_answer,
            "explanation": explanation,
            "suggestions": suggestions
        }

    def _evaluate_voice(self, correct_answer: str, user_answer: str) -> Dict[str, Any]:
        """评估语音背诵题：计算语音识别文本与原文的相似度

        由于语音识别可能存在误差（同音字、断句差异等），容错率较高。
        """
        # 清理：保留文字内容，去除多余空格和标点
        def clean(text):
            return re.sub(r'[^\w\u4e00-\u9fff]', '', text.lower())

        clean_correct = clean(correct_answer)
        clean_user = clean(user_answer)

        if not clean_correct:
            return self._evaluate_generic(correct_answer, user_answer)

        if not clean_user:
            return {
                "correct": False,
                "score": 0.0,
                "correct_answer": correct_answer,
                "explanation": "语音识别结果为空，请检查语音输入是否清晰",
                "suggestions": ["请确保环境安静，发音清晰", "可以尝试放慢语速重新背诵"]
            }

        # 计算文本相似度
        similarity = difflib.SequenceMatcher(None, clean_correct, clean_user).ratio()

        # 同时计算逐字匹配率（考虑语音识别可能漏字/多字）
        if len(clean_correct) > 0:
            char_match_rate = sum(1 for a, b in zip(clean_correct, clean_user) if a == b) / len(clean_correct)
        else:
            char_match_rate = 0

        # 综合评分：文本相似度权重 60%，逐字匹配率权重 40%
        score = (similarity * 0.6 + char_match_rate * 0.4) * 100
        is_correct = score >= 75  # 语音背诵容错率较高

        if is_correct:
            if score >= 95:
                explanation = "背诵非常准确，几乎与原文一致！"
                suggestions = ["继续保持，尝试加快语速"]
            elif score >= 85:
                explanation = f"背诵基本准确（匹配度 {score:.1f}%），有少量差异"
                suggestions = ["注意个别字词的准确性", "可以多朗读几遍加强记忆"]
            else:
                explanation = f"背诵内容大致正确（匹配度 {score:.1f}%），但遗漏或错读了一些内容"
                suggestions = [
                    "建议对照原文，找出遗漏的部分",
                    "可以分段背诵，先记住每段的关键词"
                ]
        else:
            explanation = f"背诵内容与原文差异较大（匹配度 {score:.1f}%）"
            # 找出差异部分用于提示
            diff_hints = self._generate_diff_hints(clean_correct, clean_user)
            suggestions = [
                "建议先通读几遍原文，熟悉整体内容",
                f"原文预览：{correct_answer[:80]}...",
            ] + diff_hints

        return {
            "correct": is_correct,
            "score": round(score, 1),
            "correct_answer": correct_answer,
            "explanation": explanation,
            "suggestions": suggestions
        }

    def _evaluate_generic(self, correct_answer: str, user_answer: str) -> Dict[str, Any]:
        """通用评估方法：基于字符串相似度"""
        similarity = difflib.SequenceMatcher(None, correct_answer, user_answer).ratio()
        score = similarity * 100
        is_correct = score >= 80

        return {
            "correct": is_correct,
            "score": round(score, 1),
            "correct_answer": correct_answer,
            "explanation": "基于文本相似度评估",
            "suggestions": [] if is_correct else ["请对照正确答案复习"]
        }

    def _generate_diff_hints(self, correct: str, user: str) -> List[str]:
        """生成差异提示，帮助用户了解哪里背错了"""
        import difflib as dl
        sm = dl.SequenceMatcher(None, correct, user)

        hints = []
        missed_parts = []

        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'delete':
                # 用户遗漏的内容
                missed = correct[i1:i2]
                if len(missed) >= 2:
                    missed_parts.append(missed)

        if missed_parts:
            hints.append(f"你遗漏了这些内容：{'... '.join(missed_parts[:3])}")

        return hints[:2]

    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """解析 LLM 返回的 JSON，支持多种格式和错误恢复"""
        # 先尝试直接解析整个响应
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass

        # 尝试提取所有代码块
        import re
        blocks = re.findall(r'```(?:\w+)?\n(.*?)\n```', response, re.DOTALL)
        for block in blocks:
            try:
                return json.loads(block.strip())
            except json.JSONDecodeError:
                continue

        # 最后尝试查找第一个 { 和最后一个 } 之间的内容
        start = response.find('{')
        end = response.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(response[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("无法从响应中解析 JSON")

    def _fallback_fill_blank(
        self,
        content: str,
        keywords: List[str],
        chunk_id: str,
        content_id: str
    ) -> Question:
        """填空题回退策略"""
        if keywords:
            target_word = keywords[0]
        else:
            mid = len(content) // 2
            target_word = content[max(0, mid - 1):mid + 1] if len(content) >= 2 else content

        if not content or not target_word:
            target_word = "..."
            question_text = "（内容为空，无法生成填空题）"
        else:
            question_text = content.replace(target_word, "____", 1)

        return Question(
            id=str(uuid.uuid4()),
            content_id=content_id,
            chunk_id=chunk_id,
            mode=TrainingMode.FILL_BLANK,
            question=question_text,
            answer=target_word,
            hints=[f"这是一个{len(target_word)}个字的关键词"]
        )

    def _fallback_choice(
        self,
        content: str,
        keywords: List[str],
        chunk_id: str,
        content_id: str
    ) -> Question:
        """选择题回退策略"""
        target_word = keywords[0] if keywords else "答案"
        question_text = f"以下哪一项是这段内容的关键词？"

        options = [target_word]
        for kw in keywords[1:]:
            if kw != target_word and len(options) < 4:
                options.append(kw)

        while len(options) < 4:
            options.append(f"选项{len(options)+1}")

        random.shuffle(options)

        return Question(
            id=str(uuid.uuid4()),
            content_id=content_id,
            chunk_id=chunk_id,
            mode=TrainingMode.CHOICE,
            question=question_text,
            options=options,
            answer=target_word,
            hints=[]
        )
