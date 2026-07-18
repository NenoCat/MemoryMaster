"""Anki 卡片服务：SM-2 间隔重复算法 + 卡片生成"""
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from .data_store import data_store
from ..core.llm import llm_client


def sm2_update(interval: float, easiness: float, repetitions: int, rating: int):
    """
    SM-2 算法核心：根据用户评分计算下次复习间隔

    rating: 1=完全忘记  2=困难  3=一般  4=轻松
    返回: (new_interval, new_easiness, new_repetitions)
    """
    q = {1: 0, 2: 2, 3: 3, 4: 5}[rating]

    if q < 3:
        new_repetitions = 0
        new_interval = 1.0
    else:
        new_repetitions = repetitions + 1
        if repetitions == 0:
            new_interval = 1.0
        elif repetitions == 1:
            new_interval = 6.0
        else:
            new_interval = round(interval * easiness, 1)

    new_easiness = max(1.3, easiness + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    return new_interval, new_easiness, new_repetitions


class AnkiService:
    """Anki 卡片业务逻辑"""

    def create_card(self, user_id: str, chunk_id: str, content_id: str,
                    front: str, back: str, card_type: str = "basic") -> Dict:
        """创建单张 Anki 卡片"""
        card_id = str(uuid.uuid4())
        now = datetime.now()
        card_data = {
            "user_id": user_id,
            "chunk_id": chunk_id,
            "content_id": content_id,
            "front": front,
            "back": back,
            "card_type": card_type,
            "interval": 1.0,
            "easiness": 2.5,
            "repetitions": 0,
            "due_at": now.isoformat(),
            "created_at": now.isoformat(),
        }
        data_store.save_anki_card(card_id, card_data)
        card_data["id"] = card_id
        return card_data

    def get_chunk_cards(self, chunk_id: str, user_id: str) -> List[Dict]:
        """获取某个 chunk 下的所有 Anki 卡片"""
        return data_store.get_anki_cards_by_chunk(chunk_id, user_id)

    def get_due_cards(self, user_id: str) -> List[Dict]:
        """获取用户今日到期的 Anki 卡片"""
        return data_store.get_due_anki_cards(user_id)

    def get_due_count(self, user_id: str) -> int:
        """获取用户到期卡片数量"""
        return data_store.get_due_anki_card_count(user_id)

    def review_card(self, card_id: str, user_id: str, rating: int) -> Dict:
        """复习一张卡片，更新 SM-2 状态"""
        card = data_store.get_anki_card(card_id)
        if not card:
            raise ValueError("卡片不存在")
        if card["user_id"] != user_id:
            raise ValueError("无权操作此卡片")

        prev_interval = card["interval"]
        new_interval, new_easiness, new_repetitions = sm2_update(
            card["interval"], card["easiness"], card["repetitions"], rating
        )

        now = datetime.now()
        due_at = now + timedelta(days=new_interval)

        card["interval"] = new_interval
        card["easiness"] = new_easiness
        card["repetitions"] = new_repetitions
        card["due_at"] = due_at.isoformat()
        data_store.save_anki_card(card_id, card)

        review_id = str(uuid.uuid4())
        data_store.save_anki_review(review_id, {
            "card_id": card_id,
            "user_id": user_id,
            "rating": rating,
            "prev_interval": prev_interval,
            "new_interval": new_interval,
            "reviewed_at": now.isoformat(),
        })

        card["id"] = card_id
        return card

    def delete_card(self, card_id: str):
        """删除一张卡片及其复习记录"""
        data_store.delete_anki_card(card_id)

    async def generate_cards_for_chunk(self, user_id: str, chunk_id: str, content_id: str) -> List[Dict]:
        """使用 LLM 为 chunk 自动生成 Anki 卡片"""
        chunk = data_store.get_chunk(chunk_id)
        if not chunk:
            raise ValueError("内容块不存在")

        content_text = chunk.get("content", "")
        keywords = chunk.get("keywords", [])

        system_prompt = """你是一个专业的 Anki 卡片生成专家。请根据给定的学习内容生成 Anki 闪卡。

要求：
1. 生成 2-3 张卡片
2. 卡片类型混合：
   - basic 类型：正面是问题，背面是答案
   - cloze 类型：挖空关键词，正面用 {{c1::关键词}} 标记挖空处，背面是完整原文
3. 问题要简洁明确，答案要准确
4. 优先围绕关键词出题

请以 JSON 数组格式返回：
[
  {
    "front": "卡片正面（问题或挖空后的文本）",
    "back": "卡片背面（答案或完整原文）",
    "card_type": "basic 或 cloze"
  }
]"""

        user_message = f"内容：{content_text}\n关键词：{', '.join(keywords)}"

        try:
            response = await llm_client.chat(system_prompt, user_message, temperature=0.5)
            cards_data = self._parse_json_array_response(response)
        except Exception as e:
            print(f"LLM 生成 Anki 卡片失败: {e}")
            cards_data = self._fallback_generate_cards(content_text, keywords)

        created_cards = []
        for card_data in cards_data:
            card = self.create_card(
                user_id=user_id,
                chunk_id=chunk_id,
                content_id=content_id,
                front=card_data.get("front", ""),
                back=card_data.get("back", ""),
                card_type=card_data.get("card_type", "basic"),
            )
            created_cards.append(card)

        return created_cards

    def _parse_json_array_response(self, response: str) -> List[Dict[str, Any]]:
        """解析 LLM 返回的 JSON 数组"""
        import json
        import re

        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass

        blocks = re.findall(r'```(?:\w+)?\n(.*?)\n```', response, re.DOTALL)
        for block in blocks:
            try:
                return json.loads(block.strip())
            except json.JSONDecodeError:
                continue

        start = response.find('[')
        end = response.rfind(']')
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(response[start:end + 1])
            except json.JSONDecodeError:
                pass

        raise ValueError("无法从响应中解析 JSON 数组")

    def _fallback_generate_cards(self, content: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """LLM 生成失败时的回退策略：基于关键词生成 basic 卡片"""
        cards = []
        if keywords:
            for kw in keywords[:2]:
                cards.append({
                    "front": f"请解释以下关键词：{kw}",
                    "back": content,
                    "card_type": "basic",
                })
        if not cards and content:
            mid = len(content) // 2
            snippet = content[:mid] + "____" + content[mid + 5:] if len(content) > 10 else content
            cards.append({
                "front": snippet,
                "back": content,
                "card_type": "cloze",
            })
        return cards


anki_service = AnkiService()
