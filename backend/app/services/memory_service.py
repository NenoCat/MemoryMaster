from datetime import datetime
from typing import List, Dict, Any, Optional
from .data_store import data_store
from ..agents.event_detector import event_detector


class MemoryService:
    """记忆系统核心服务：管理短期/长期记忆、知识掌握图谱"""

    PROFILE_CACHE_HOURS = 24
    PROFILE_MIN_EVENTS_FOR_UPDATE = 10

    def record_events(self, user_id: str, events: List[Dict]):
        for event in events:
            data_store.add_memory_event(user_id, event)

    def detect_and_record(self, user_id: str, answer_result: Dict,
                          recent_records: List[Dict],
                          existing_mastery: Optional[Dict] = None) -> List[Dict]:
        events = event_detector.detect(user_id, answer_result, recent_records, existing_mastery)
        self.record_events(user_id, events)
        return events

    def update_knowledge_mastery(self, user_id: str, chunk_id: str,
                                 content_id: str, answer_result: Dict):
        existing = data_store.get_knowledge_mastery(user_id, chunk_id)

        score = answer_result.get("score", 0)
        correct = answer_result.get("correct", False)

        if existing:
            old_attempt = existing["attempt_count"]
            old_correct = existing["correct_count"]
            old_avg = existing["avg_score"]
            old_best = existing["best_score"]

            new_attempt = old_attempt + 1
            new_correct = old_correct + (1 if correct else 0)
            new_avg = round((old_avg * old_attempt + score) / new_attempt, 1)
            new_best = max(old_best, score)

            mastery_level = self._calculate_mastery_level(
                new_avg, new_correct, new_attempt, existing.get("review_stage", 0)
            )

            is_weak = mastery_level < 40 and new_attempt >= 2
            is_mastered = mastery_level >= 80

            updates = {
                "mastery_level": mastery_level,
                "attempt_count": new_attempt,
                "correct_count": new_correct,
                "avg_score": new_avg,
                "best_score": new_best,
                "last_reviewed_at": datetime.now().isoformat(),
                "is_weak_point": is_weak,
                "is_mastered": is_mastered,
            }
        else:
            mastery_level = self._calculate_mastery_level(score, 1 if correct else 0, 1, 0)
            updates = {
                "mastery_level": mastery_level,
                "attempt_count": 1,
                "correct_count": 1 if correct else 0,
                "avg_score": score,
                "best_score": score,
                "last_reviewed_at": datetime.now().isoformat(),
                "is_weak_point": mastery_level < 40,
                "is_mastered": mastery_level >= 80,
            }

        data_store.upsert_knowledge_mastery(user_id, chunk_id, content_id, updates)

    def consolidate_short_term(self, user_id: str, session_id: Optional[str] = None):
        unconsolidated = data_store.get_unconsolidated_events(user_id, session_id)
        if not unconsolidated:
            return

        data_store.consolidate_events(user_id, session_id)

    def record_session_summary(self, user_id: str, session_id: str,
                               session_records: List[Dict]):
        summary_event = event_detector.detect_session_summary(user_id, session_id, session_records)
        if summary_event:
            data_store.add_memory_event(user_id, summary_event)

        self.consolidate_short_term(user_id, session_id)

    def get_short_term_memory(self, user_id: str, limit: int = 50) -> List[Dict]:
        return data_store.get_memory_events(user_id, memory_type="short_term", limit=limit)

    def get_long_term_memory(self, user_id: str, event_type: Optional[str] = None,
                             limit: int = 100) -> List[Dict]:
        return data_store.get_memory_events(
            user_id, memory_type="long_term", event_type=event_type, limit=limit
        )

    def get_all_memory_events(self, user_id: str, event_type: Optional[str] = None,
                              limit: int = 100) -> List[Dict]:
        return data_store.get_memory_events(
            user_id, event_type=event_type, limit=limit
        )

    def get_weak_points(self, user_id: str) -> List[Dict]:
        weak_mastery = data_store.get_weak_point_mastery(user_id)
        result = []
        for m in weak_mastery:
            chunk_data = data_store.get_chunk(m["chunk_id"])
            content_data = data_store.get_content(m["content_id"]) if m.get("content_id") else None

            result.append({
                "chunk_id": m["chunk_id"],
                "content_id": m["content_id"],
                "content_title": content_data.get("title", "") if content_data else "",
                "chunk_content": (chunk_data.get("content", "")[:100] + "...") if chunk_data else "",
                "mastery_level": m["mastery_level"],
                "attempt_count": m["attempt_count"],
                "correct_count": m["correct_count"],
                "avg_score": m["avg_score"],
                "is_mastered": m["is_mastered"],
            })
        return result

    def get_knowledge_mastery_list(self, user_id: str) -> List[Dict]:
        mastery_list = data_store.get_all_mastery(user_id)
        result = []
        for m in mastery_list:
            chunk_data = data_store.get_chunk(m["chunk_id"])
            content_data = data_store.get_content(m["content_id"]) if m.get("content_id") else None

            result.append({
                "chunk_id": m["chunk_id"],
                "content_id": m["content_id"],
                "mastery_level": m["mastery_level"],
                "attempt_count": m["attempt_count"],
                "correct_count": m["correct_count"],
                "avg_score": m["avg_score"],
                "best_score": m["best_score"],
                "last_reviewed_at": m["last_reviewed_at"],
                "review_stage": m["review_stage"],
                "retention_rate": m["retention_rate"],
                "is_weak_point": m["is_weak_point"],
                "is_mastered": m["is_mastered"],
                "chunk_content": (chunk_data.get("content", "")[:100] + "...") if chunk_data else None,
                "content_title": content_data.get("title", "") if content_data else None,
            })
        return result

    def should_update_profile(self, user_id: str) -> bool:
        snapshot = data_store.get_latest_profile_snapshot(user_id)
        if not snapshot:
            return True

        updated_at = snapshot.get("updated_at", "")
        if not updated_at:
            return True

        try:
            last_update = datetime.fromisoformat(updated_at)
            hours_since = (datetime.now() - last_update).total_seconds() / 3600
            if hours_since >= self.PROFILE_CACHE_HOURS:
                return True
        except (ValueError, TypeError):
            return True

        unconsolidated = data_store.get_unconsolidated_events(user_id)
        if len(unconsolidated) >= self.PROFILE_MIN_EVENTS_FOR_UPDATE:
            return True

        return False

    def _calculate_mastery_level(self, avg_score: float, correct_count: int,
                                 attempt_count: int, review_stage: int) -> float:
        if attempt_count == 0:
            return 0

        score_factor = avg_score / 100.0
        accuracy_factor = correct_count / attempt_count

        review_bonus = min(review_stage * 5, 20) / 100.0

        consistency_factor = 1.0
        if attempt_count >= 3:
            consistency_factor = min(accuracy_factor * 1.2, 1.0)

        mastery = (score_factor * 0.5 + accuracy_factor * 0.3 + review_bonus * 0.2) * consistency_factor * 100
        return round(min(max(mastery, 0), 100), 1)


memory_service = MemoryService()
