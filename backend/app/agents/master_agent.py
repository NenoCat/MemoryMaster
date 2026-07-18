"""
Master Agent — 主控智能体
自然语言意图识别 + 多 Agent 编排 + 自然语言回复生成
"""
import json
from typing import Dict, Any, List, Optional
from .base import BaseAgent
from .training_agent import TrainingAgent
from .memory_agent import MemoryAgent
from .profile_agent import ProfileAgent
from .content_agent import ContentAgent
from ..core.llm import llm_client
from ..models.schemas import ActionData

# 每道题预估用时（分钟）
MINUTES_PER_QUESTION = {
    "fill_blank": 1.5,
    "choice": 1.0,
    "voice": 2.5,
    "wrong_book": 1.5,
}


class MasterAgent(BaseAgent):
    """主控智能体：自然语言意图识别 + 多 Agent 编排"""

    INTENT_PROMPT = """你是「背书侠」智能记忆训练系统的 AI 助手。你的任务是根据用户消息，识别用户意图并提取参数。

系统支持以下意图：
1. arrange_review — 安排复习计划（筛选待复习内容，估算时间）
2. start_training — 开始训练（选择模式、选题数量）
3. query_progress — 查询学习进度/统计
4. import_content — 导入新内容
5. query_content — 搜索/查询已有内容
6. general_chat — 闲聊、问候、或无法归类的消息

请分析用户消息，返回 JSON：
{
    "intent": "意图名称",
    "params": {
        "subject": "学科/主题关键词（如 历史、数学），没有则为 null",
        "duration_minutes": 数字或null,
        "mode": "fill_blank/choice/voice/null",
        "question_count": 数字或null
    },
    "confidence": 0.0~1.0
}

注意：
- 用户说"复习""回顾""温习" → arrange_review
- 用户说"练一练""做题""训练""背书" → start_training
- 用户说"进度""成绩""统计""正确率" → query_progress
- 用户说"导入""添加内容" → import_content
- 用户说"有什么内容""搜索" → query_content
- 问候、闲聊、与学习无关 → general_chat
- duration_minutes: 用户提到时间（如"20分钟""半小时"）则转换为分钟数
- subject: 提取学科/主题关键词（如"历史""英语"），没有则为 null
- 只返回 JSON，不要其他文字"""

    REPLY_PROMPT = """你是「背书侠」智能记忆训练系统的 AI 助手，名叫小侠。你友好、简洁、高效。

根据以下信息，用自然语言回复用户：
- 用户消息：{user_message}
- 识别意图：{intent}
- 执行结果：{result_summary}

回复要求：
1. 简洁，1-3 句话
2. 如果有数据，用数据说话（如筛选了多少内容块、预计多少分钟）
3. 如果是安排复习/训练，最后问一句"开始了吗？"或"准备好了吗？"
4. 不要重复用户的话
5. 语气轻松友好"""

    def __init__(self):
        super().__init__("MasterAgent")
        self.training_agent = TrainingAgent()
        self.memory_agent = MemoryAgent()
        self.profile_agent = ProfileAgent()
        self.content_agent = ContentAgent()

    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        action = input_data.get("action")
        if action == "chat":
            return await self._handle_chat(input_data)
        return {"error": "Unknown action"}

    async def _handle_chat(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """核心聊天流程：意图识别 → 编排执行 → 生成回复"""
        message = input_data.get("message", "")
        user_id = input_data.get("user_id", "")
        history = input_data.get("history", [])

        # 1. 意图识别
        intent_data = await self._detect_intent(message, history)

        # 2. 编排执行
        action_result = await self._execute_intent(intent_data, user_id)

        # 3. 生成自然语言回复
        reply = await self._generate_reply(message, intent_data, action_result)

        # 4. 构造 ActionData
        action = self._build_action(intent_data, action_result)

        return {
            "reply": reply,
            "action": action,
            "intent": intent_data.get("intent", "general_chat"),
        }

    # ------------------------------------------------------------------ #
    # 意图识别
    # ------------------------------------------------------------------ #

    async def _detect_intent(self, message: str, history: List[Dict]) -> Dict[str, Any]:
        """用 LLM 识别用户意图"""
        # 构造历史对话摘要（最近 6 轮）
        history_text = ""
        for h in history[-6:]:
            role = h.get("role", "user")
            content = h.get("content", "")
            label = "用户" if role == "user" else "助手"
            history_text += f"{label}: {content}\n"

        user_message = f"历史对话:\n{history_text}\n当前用户消息: {message}" if history_text else f"用户消息: {message}"

        try:
            response = await llm_client.chat(self.INTENT_PROMPT, user_message, temperature=0.1)
            result = self._parse_json_response(response)

            # 验证必填字段
            if "intent" not in result:
                result["intent"] = "general_chat"
            if "params" not in result:
                result["params"] = {}

            return result

        except Exception as e:
            print(f"Master Agent 意图识别失败: {e}")
            return {"intent": "general_chat", "params": {}, "confidence": 0.0}

    # ------------------------------------------------------------------ #
    # 编排执行
    # ------------------------------------------------------------------ #

    async def _execute_intent(self, intent_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """根据意图调用子 Agent"""
        from ..services import data_store

        intent = intent_data.get("intent", "general_chat")
        params = intent_data.get("params", {})

        try:
            if intent == "arrange_review":
                return await self._arrange_review(user_id, params)
            elif intent == "start_training":
                return await self._start_training(user_id, params)
            elif intent == "query_progress":
                return await self._query_progress(user_id)
            elif intent == "import_content":
                return {"message": "请在内容库页面导入内容，支持文本和 PDF 格式。", "type": "navigate", "route": "/content"}
            elif intent == "query_content":
                return await self._query_content(user_id, params)
            else:
                return {"message": "", "type": "none"}

        except Exception as e:
            print(f"Master Agent 执行失败: {e}")
            return {"message": f"操作执行遇到问题: {str(e)}", "type": "none"}

    async def _arrange_review(self, user_id: str, params: Dict) -> Dict[str, Any]:
        """安排复习：获取待复习内容 → 按标签筛选 → 估算时间"""
        from ..services import data_store

        schedules = data_store.get_review_schedules(user_id)
        subject = params.get("subject")
        duration_minutes = params.get("duration_minutes")

        # 获取待复习内容
        contents = {}
        for schedule in schedules:
            content_id = schedule.get("content_id")
            if content_id:
                content = data_store.get_content(content_id)
                if content:
                    chunks = data_store.get_chunks_by_content(content_id)
                    if chunks:
                        contents[content_id] = {
                            "title": content.get("title", ""),
                            "chunks": chunks,
                            "tags": content.get("tags", []),
                        }

        # 按学科/主题筛选
        filtered_chunks = []
        for content_id, info in contents.items():
            # 标题或标签匹配
            if subject:
                title_match = subject.lower() in info["title"].lower()
                tags_match = any(subject.lower() in str(t).lower() for t in info["tags"])
                chunk_match = any(subject.lower() in c.get("content", "").lower() for c in info["chunks"])

                if title_match or tags_match or chunk_match:
                    filtered_chunks.extend(info["chunks"])
            else:
                filtered_chunks.extend(info["chunks"])

        # 去重
        seen = set()
        unique_chunks = []
        for c in filtered_chunks:
            if c.get("id") not in seen:
                seen.add(c.get("id"))
                unique_chunks.append(c)

        # 估算时间
        minutes_per = MINUTES_PER_QUESTION.get("fill_blank", 1.5)
        estimated_time = len(unique_chunks) * minutes_per

        # 如果用户指定了时间，截断内容块
        if duration_minutes and duration_minutes > 0:
            max_chunks = int(duration_minutes / minutes_per)
            unique_chunks = unique_chunks[:max_chunks]
            estimated_time = len(unique_chunks) * minutes_per

        return {
            "type": "review_plan",
            "chunk_count": len(unique_chunks),
            "chunks": unique_chunks[:20],  # 限制返回数量
            "estimated_minutes": round(estimated_time),
            "subject": subject,
            "content_ids": list(set(c.get("content_id", "") for c in unique_chunks)),
        }

    async def _start_training(self, user_id: str, params: Dict) -> Dict[str, Any]:
        """开始训练：筛选内容 → 估算题目数量和时间"""
        from ..services import data_store

        subject = params.get("subject")
        duration_minutes = params.get("duration_minutes")
        mode = params.get("mode", "fill_blank")
        question_count = params.get("question_count")

        # 获取所有内容
        all_contents = data_store.get_all_contents()
        filtered_contents = []

        if subject:
            for c in all_contents:
                title_match = subject.lower() in c.get("title", "").lower()
                tags_match = any(subject.lower() in str(t).lower() for t in c.get("tags", []))
                if title_match or tags_match:
                    filtered_contents.append(c)
        else:
            filtered_contents = all_contents

        # 收集所有 chunks
        all_chunks = []
        for content in filtered_contents:
            chunks = data_store.get_chunks_by_content(content["id"])
            all_chunks.extend(chunks)

        # 确定题目数量
        minutes_per = MINUTES_PER_QUESTION.get(mode, 1.5)

        if question_count and question_count > 0:
            count = min(question_count, len(all_chunks))
        elif duration_minutes and duration_minutes > 0:
            count = min(int(duration_minutes / minutes_per), len(all_chunks))
        else:
            count = min(5, len(all_chunks))

        estimated_minutes = round(count * minutes_per)

        return {
            "type": "training_plan",
            "question_count": count,
            "total_chunks_available": len(all_chunks),
            "estimated_minutes": estimated_minutes,
            "mode": mode,
            "subject": subject,
            "content_ids": [c["id"] for c in filtered_contents[:20]],
        }

    async def _query_progress(self, user_id: str) -> Dict[str, Any]:
        """查询学习进度"""
        from ..services import data_store

        records = data_store.get_learning_records(user_id)
        total = len(records)
        correct = sum(1 for r in records if r.get("correct", False))
        correct_rate = round(correct / total * 100, 1) if total > 0 else 0
        avg_score = round(sum(r.get("score", 0) for r in records) / total, 1) if total > 0 else 0

        # 今日统计
        from datetime import datetime
        today_str = datetime.now().date().isoformat()
        today_records = [r for r in records if r.get("date", "").startswith(today_str)]
        today_count = len(today_records)

        return {
            "type": "progress",
            "total_questions": total,
            "correct_rate": correct_rate,
            "avg_score": avg_score,
            "today_count": today_count,
        }

    async def _query_content(self, user_id: str, params: Dict) -> Dict[str, Any]:
        """搜索查询内容"""
        from ..services import data_store

        subject = params.get("subject", "")
        if not subject:
            contents = data_store.get_all_contents()
            return {
                "type": "content_list",
                "total_count": len(contents),
                "titles": [c.get("title", "") for c in contents[:10]],
            }

        results = data_store.search_chunks(subject, limit=10)
        return {
            "type": "content_search",
            "query": subject,
            "result_count": len(results),
            "titles": list(set(r.get("title", "") for r in results[:10])),
        }

    # ------------------------------------------------------------------ #
    # 回复生成
    # ------------------------------------------------------------------ #

    async def _generate_reply(self, message: str, intent_data: Dict, action_result: Dict) -> str:
        """用 LLM 生成自然语言回复"""
        intent = intent_data.get("intent", "general_chat")

        # 对于 general_chat，直接用 LLM 对话
        if intent == "general_chat":
            try:
                return await llm_client.chat(
                    "你是「背书侠」的 AI 助手小侠，友好简洁。用1-2句话回复。",
                    message,
                    temperature=0.7
                )
            except Exception:
                return "你好！我是小侠，你的智能学习助手。你可以让我帮你安排复习、开始训练或查看学习进度。"

        # 对于有数据的意图，用模板 + LLM 润色
        result_summary = self._summarize_result(intent, action_result)
        prompt = self.REPLY_PROMPT.format(
            user_message=message,
            intent=intent,
            result_summary=result_summary
        )

        try:
            reply = await llm_client.chat(prompt, message, temperature=0.5)
            return reply
        except Exception:
            # LLM 失败时用模板回复
            return self._fallback_reply(intent, action_result)

    def _summarize_result(self, intent: str, result: Dict) -> str:
        """将执行结果摘要为文本"""
        if intent == "arrange_review":
            return (f"筛选了 {result.get('chunk_count', 0)} 个内容块，"
                    f"预计 {result.get('estimated_minutes', 0)} 分钟完成。"
                    f"学科筛选: {result.get('subject') or '全部'}")
        elif intent == "start_training":
            return (f"可生成 {result.get('question_count', 0)} 道题目，"
                    f"预计 {result.get('estimated_minutes', 0)} 分钟完成。"
                    f"训练模式: {result.get('mode', 'fill_blank')}，"
                    f"学科筛选: {result.get('subject') or '全部'}")
        elif intent == "query_progress":
            return (f"累计答题 {result.get('total_questions', 0)} 道，"
                    f"正确率 {result.get('correct_rate', 0)}%，"
                    f"平均分 {result.get('avg_score', 0)}，"
                    f"今日答题 {result.get('today_count', 0)} 道")
        elif intent == "query_content":
            return (f"搜索到 {result.get('result_count', result.get('total_count', 0))} 条结果，"
                    f"相关内容: {', '.join(result.get('titles', [])[:5])}")
        else:
            return str(result)

    def _fallback_reply(self, intent: str, result: Dict) -> str:
        """LLM 生成回复失败时的模板回复"""
        if intent == "arrange_review":
            count = result.get("chunk_count", 0)
            minutes = result.get("estimated_minutes", 0)
            return f"好的，我为你筛选了 {count} 个内容块，预计 {minutes} 分钟完成，开始了吗？"
        elif intent == "start_training":
            count = result.get("question_count", 0)
            minutes = result.get("estimated_minutes", 0)
            return f"好的，我为你准备了 {count} 道题目，预计 {minutes} 分钟完成，准备好了吗？"
        elif intent == "query_progress":
            return f"你累计答题 {result.get('total_questions', 0)} 道，正确率 {result.get('correct_rate', 0)}%，今日答题 {result.get('today_count', 0)} 道。"
        elif intent == "import_content":
            return "请在内容库页面导入内容，支持文本和 PDF 格式。"
        elif intent == "query_content":
            return f"搜索到 {result.get('result_count', result.get('total_count', 0))} 条相关内容。"
        return "你好！我是小侠，有什么可以帮你的吗？"

    # ------------------------------------------------------------------ #
    # ActionData 构建
    # ------------------------------------------------------------------ #

    def _build_action(self, intent_data: Dict, action_result: Dict) -> Optional[ActionData]:
        """根据意图和执行结果构造前端可执行的动作"""
        intent = intent_data.get("intent", "general_chat")
        result_type = action_result.get("type", "none")

        if intent == "arrange_review" and result_type == "review_plan":
            content_ids = action_result.get("content_ids", [])
            if content_ids:
                return ActionData(
                    type="start_review",
                    params={
                        "content_ids": content_ids,
                        "chunk_count": action_result.get("chunk_count", 0),
                        "estimated_minutes": action_result.get("estimated_minutes", 0),
                    }
                )
        elif intent == "start_training" and result_type == "training_plan":
            content_ids = action_result.get("content_ids", [])
            if content_ids:
                return ActionData(
                    type="start_training",
                    params={
                        "content_ids": content_ids,
                        "mode": action_result.get("mode", "fill_blank"),
                        "question_count": action_result.get("question_count", 5),
                        "estimated_minutes": action_result.get("estimated_minutes", 0),
                    }
                )
        elif intent == "query_progress":
            return ActionData(type="navigate", params={"route": "/profile"})
        elif intent == "import_content":
            return ActionData(type="navigate", params={"route": "/content"})

        return ActionData(type="none", params={})

    # ------------------------------------------------------------------ #
    # 工具方法
    # ------------------------------------------------------------------ #

    def _parse_json_response(self, response: str) -> Dict[str, Any]:
        """解析 LLM 返回的 JSON"""
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass

        import re
        blocks = re.findall(r'```(?:\w+)?\n(.*?)\n```', response, re.DOTALL)
        for block in blocks:
            try:
                return json.loads(block.strip())
            except json.JSONDecodeError:
                continue

        start = response.find('{')
        end = response.rfind('}')
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(response[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("无法从响应中解析 JSON")
