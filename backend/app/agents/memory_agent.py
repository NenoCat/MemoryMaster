import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from .base import BaseAgent
from ..models.schemas import ReviewItem, ReviewScheduleResponse


class MemoryAgent(BaseAgent):
    """记忆管理智能体：基于艾宾浩斯遗忘曲线管理复习"""
    
    # 基础复习间隔（天）
    BASE_INTERVALS = [1, 2, 4, 7, 15, 30]
    
    def __init__(self):
        super().__init__("MemoryAgent")
    
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理记忆管理请求"""
        action = input_data.get("action")
        
        if action == "get_reviews":
            return await self._get_pending_reviews(input_data)
        elif action == "schedule":
            return await self._schedule_review(input_data)
        elif action == "calculate_retention":
            return await self._calculate_retention(input_data)
        
        return {"error": "Unknown action"}
    
    async def _get_pending_reviews(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """获取待复习内容"""
        user_id = input_data.get("user_id")
        review_schedules = input_data.get("review_schedules", [])
        chunk_contents = input_data.get("chunk_contents", {})
        chunk_keywords = input_data.get("chunk_keywords", {})
        
        today = datetime.now()
        all_items = []
        
        for schedule in review_schedules:
            next_review_raw = schedule.get("next_review_at")
            next_review = None
            if next_review_raw:
                try:
                    if isinstance(next_review_raw, str):
                        next_review = datetime.fromisoformat(next_review_raw)
                    else:
                        next_review = next_review_raw
                except (ValueError, TypeError):
                    next_review = None
            
            if next_review:
                chunk_id = schedule.get("chunk_id")
                content_id = schedule.get("content_id") or chunk_id
                stage = schedule.get("review_count", 0)
                
                chunk_text = chunk_contents.get(chunk_id, "")
                content_preview = (chunk_text[:50] + "...") if len(chunk_text) > 50 else chunk_text if chunk_text else "内容预览不可用"
                keywords = chunk_keywords.get(chunk_id, [])
                
                days_overdue = (today - next_review).days
                priority = "high" if days_overdue > 1 else "medium" if days_overdue > 0 else "low"
                
                item = ReviewItem(
                    chunk_id=chunk_id or "",
                    content_id=content_id,
                    content_preview=content_preview,
                    content_full=chunk_text,
                    keywords=keywords,
                    review_stage=stage,
                    next_review_date=next_review,
                    priority=priority
                )
                all_items.append(item)
        
        all_items.sort(key=lambda x: (x.priority != "high", x.priority != "medium", x.next_review_date))
        
        return {
            "user_id": user_id,
            "items": all_items,
            "total_count": len(all_items)
        }
    
    async def _schedule_review(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """安排复习计划"""
        user_id = input_data.get("user_id")
        chunk_id = input_data.get("chunk_id")
        current_stage = int(input_data.get("current_stage", 0))
        performance_score = float(input_data.get("performance_score", 50))
        
        next_stage = current_stage + 1
        
        base_interval = self.BASE_INTERVALS[min(current_stage, len(self.BASE_INTERVALS) - 1)]
        
        if performance_score >= 80:
            multiplier = 1.2
        elif performance_score >= 60:
            multiplier = 1.0
        else:
            multiplier = 0.8
        
        adjusted_interval = base_interval * multiplier
        next_review_date = datetime.now() + timedelta(days=adjusted_interval)

        return {
            "success": True,
            "next_review_date": next_review_date.isoformat(),
            "review_stage": next_stage,
            "interval_days": adjusted_interval
        }
    
    async def _calculate_retention(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """计算记忆保留率"""
        days_since_review = float(input_data.get("days_since_review", 0))
        memory_strength = float(input_data.get("memory_strength", 1.0))
        
        # 防止除零错误
        memory_strength = max(memory_strength, 0.01)
        
        # 艾宾浩斯遗忘曲线: R = e^(-t/S)
        # R: 记忆保留率, t: 时间, S: 记忆强度
        retention = math.exp(-days_since_review / (memory_strength * 10))
        
        return {
            "retention_rate": round(retention * 100, 2),
            "days_since_review": days_since_review,
            "memory_strength": memory_strength
        }
    
    def calculate_optimal_review_time(
        self, 
        last_review: datetime, 
        stage: int, 
        performance_history: List[float]
    ) -> datetime:
        """计算最佳复习时间"""
        avg_performance = sum(performance_history) / len(performance_history) if performance_history else 50
        
        base_interval = self.BASE_INTERVALS[min(stage, len(self.BASE_INTERVALS) - 1)]
        
        if avg_performance >= 80:
            multiplier = 1.2
        elif avg_performance >= 60:
            multiplier = 1.0
        else:
            multiplier = 0.8
        
        adjusted_interval = base_interval * multiplier
        return last_review + timedelta(days=adjusted_interval)
