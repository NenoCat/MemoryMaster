import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from ..models.schemas import MemoryEventType


class EventDetector:
    """从答题过程中检测关键事件"""

    STREAK_CORRECT_THRESHOLD = 3
    STREAK_WRONG_THRESHOLD = 2
    MASTERY_SCORE_THRESHOLD = 80
    RETENTION_CONFIRM_THRESHOLD = 80
    RETENTION_DECAY_THRESHOLD = 50
    DIFFICULTY_BREAKTHROUGH_SCORE = 70

    def detect(self, user_id: str, answer_result: Dict,
               recent_records: List[Dict],
               existing_mastery: Optional[Dict] = None) -> List[Dict]:
        events = []

        events.append(self._create_answer_event(user_id, answer_result))

        streak_correct = self._detect_streak_correct(user_id, answer_result, recent_records)
        if streak_correct:
            events.append(streak_correct)

        streak_wrong = self._detect_streak_wrong(user_id, answer_result, recent_records)
        if streak_wrong:
            events.append(streak_wrong)

        first_mastery = self._detect_first_mastery(user_id, answer_result, existing_mastery)
        if first_mastery:
            events.append(first_mastery)

        retention_event = self._detect_retention_change(user_id, answer_result, existing_mastery)
        if retention_event:
            events.append(retention_event)

        breakthrough = self._detect_difficulty_breakthrough(user_id, answer_result)
        if breakthrough:
            events.append(breakthrough)

        speed_milestone = self._detect_speed_milestone(user_id, answer_result, existing_mastery)
        if speed_milestone:
            events.append(speed_milestone)

        return events

    def detect_session_summary(self, user_id: str, session_id: str,
                               session_records: List[Dict]) -> Optional[Dict]:
        if not session_records:
            return None

        total = len(session_records)
        correct_count = sum(1 for r in session_records if r.get("correct", False))
        avg_score = sum(r.get("score", 0) for r in session_records) / total if total else 0
        modes = list(set(r.get("mode", "") for r in session_records))

        return {
            "event_type": MemoryEventType.SESSION_SUMMARY,
            "timestamp": datetime.now().isoformat(),
            "content_id": None,
            "chunk_id": None,
            "session_id": session_id,
            "data": {
                "total_questions": total,
                "correct_count": correct_count,
                "correct_rate": round(correct_count / total * 100, 1) if total else 0,
                "avg_score": round(avg_score, 1),
                "modes": modes,
            },
            "memory_type": "long_term",
            "weight": 2.0,
        }

    def detect_mode_preference(self, user_id: str, all_records: List[Dict]) -> Optional[Dict]:
        if len(all_records) < 10:
            return None

        mode_count: Dict[str, int] = {}
        for r in all_records:
            mode = r.get("mode", "unknown")
            mode_count[mode] = mode_count.get(mode, 0) + 1

        total = len(all_records)
        dominant_mode = max(mode_count.items(), key=lambda x: x[1])
        if dominant_mode[1] / total > 0.6:
            return {
                "event_type": MemoryEventType.MODE_PREFERENCE,
                "timestamp": datetime.now().isoformat(),
                "content_id": None,
                "chunk_id": None,
                "session_id": None,
                "data": {
                    "dominant_mode": dominant_mode[0],
                    "ratio": round(dominant_mode[1] / total, 2),
                    "mode_distribution": mode_count,
                },
                "memory_type": "long_term",
                "weight": 1.5,
            }
        return None

    def _create_answer_event(self, user_id: str, answer_result: Dict) -> Dict:
        return {
            "event_type": MemoryEventType.ANSWER_SUBMITTED,
            "timestamp": datetime.now().isoformat(),
            "content_id": answer_result.get("content_id"),
            "chunk_id": answer_result.get("chunk_id"),
            "session_id": answer_result.get("session_id"),
            "data": {
                "score": answer_result.get("score", 0),
                "correct": answer_result.get("correct", False),
                "mode": answer_result.get("mode", ""),
            },
            "memory_type": "short_term",
            "weight": 0.5,
        }

    def _detect_streak_correct(self, user_id: str, answer_result: Dict,
                               recent_records: List[Dict]) -> Optional[Dict]:
        if not answer_result.get("correct", False):
            return None

        streak = 1
        for r in reversed(recent_records):
            if r.get("correct", False):
                streak += 1
            else:
                break

        if streak >= self.STREAK_CORRECT_THRESHOLD:
            return {
                "event_type": MemoryEventType.STREAK_CORRECT,
                "timestamp": datetime.now().isoformat(),
                "content_id": answer_result.get("content_id"),
                "chunk_id": answer_result.get("chunk_id"),
                "session_id": answer_result.get("session_id"),
                "data": {
                    "streak_length": streak,
                    "mode": answer_result.get("mode", ""),
                },
                "memory_type": "long_term",
                "weight": 1.5,
            }
        return None

    def _detect_streak_wrong(self, user_id: str, answer_result: Dict,
                             recent_records: List[Dict]) -> Optional[Dict]:
        if answer_result.get("correct", False):
            return None

        streak = 1
        for r in reversed(recent_records):
            if not r.get("correct", False):
                streak += 1
            else:
                break

        if streak >= self.STREAK_WRONG_THRESHOLD:
            return {
                "event_type": MemoryEventType.STREAK_WRONG,
                "timestamp": datetime.now().isoformat(),
                "content_id": answer_result.get("content_id"),
                "chunk_id": answer_result.get("chunk_id"),
                "session_id": answer_result.get("session_id"),
                "data": {
                    "streak_length": streak,
                    "mode": answer_result.get("mode", ""),
                },
                "memory_type": "long_term",
                "weight": 2.0,
            }
        return None

    def _detect_first_mastery(self, user_id: str, answer_result: Dict,
                              existing_mastery: Optional[Dict]) -> Optional[Dict]:
        score = answer_result.get("score", 0)
        if score < self.MASTERY_SCORE_THRESHOLD:
            return None

        if existing_mastery and existing_mastery.get("is_mastered"):
            return None

        return {
            "event_type": MemoryEventType.FIRST_MASTERY,
            "timestamp": datetime.now().isoformat(),
            "content_id": answer_result.get("content_id"),
            "chunk_id": answer_result.get("chunk_id"),
            "session_id": answer_result.get("session_id"),
            "data": {
                "score": score,
                "mode": answer_result.get("mode", ""),
            },
            "memory_type": "long_term",
            "weight": 2.0,
        }

    def _detect_retention_change(self, user_id: str, answer_result: Dict,
                                 existing_mastery: Optional[Dict]) -> Optional[Dict]:
        if not existing_mastery:
            return None

        review_stage = existing_mastery.get("review_stage", 0)
        if review_stage < 1:
            return None

        score = answer_result.get("score", 0)

        if score >= self.RETENTION_CONFIRM_THRESHOLD:
            return {
                "event_type": MemoryEventType.RETENTION_CONFIRMED,
                "timestamp": datetime.now().isoformat(),
                "content_id": answer_result.get("content_id"),
                "chunk_id": answer_result.get("chunk_id"),
                "session_id": answer_result.get("session_id"),
                "data": {
                    "score": score,
                    "review_stage": review_stage,
                },
                "memory_type": "long_term",
                "weight": 1.5,
            }
        elif score < self.RETENTION_DECAY_THRESHOLD:
            return {
                "event_type": MemoryEventType.RETENTION_DECAYED,
                "timestamp": datetime.now().isoformat(),
                "content_id": answer_result.get("content_id"),
                "chunk_id": answer_result.get("chunk_id"),
                "session_id": answer_result.get("session_id"),
                "data": {
                    "score": score,
                    "review_stage": review_stage,
                },
                "memory_type": "long_term",
                "weight": 2.0,
            }
        return None

    def _detect_difficulty_breakthrough(self, user_id: str, answer_result: Dict) -> Optional[Dict]:
        difficulty = answer_result.get("difficulty", "")
        score = answer_result.get("score", 0)

        if difficulty == "hard" and score >= self.DIFFICULTY_BREAKTHROUGH_SCORE:
            return {
                "event_type": MemoryEventType.DIFFICULTY_BREAKTHROUGH,
                "timestamp": datetime.now().isoformat(),
                "content_id": answer_result.get("content_id"),
                "chunk_id": answer_result.get("chunk_id"),
                "session_id": answer_result.get("session_id"),
                "data": {
                    "score": score,
                    "difficulty": difficulty,
                },
                "memory_type": "long_term",
                "weight": 2.5,
            }
        return None

    def _detect_speed_milestone(self, user_id: str, answer_result: Dict,
                                existing_mastery: Optional[Dict]) -> Optional[Dict]:
        if not answer_result.get("correct", False):
            return None
        if not existing_mastery:
            return None

        attempt_count = existing_mastery.get("attempt_count", 0)
        if attempt_count > 4:
            return None

        correct_count = existing_mastery.get("correct_count", 0) + 1
        new_attempt = attempt_count + 1

        if new_attempt <= 2 and correct_count / new_attempt >= 0.8:
            speed = "fast"
        elif new_attempt <= 4 and correct_count / new_attempt >= 0.8:
            speed = "medium"
        else:
            return None

        return {
            "event_type": MemoryEventType.SPEED_MILESTONE,
            "timestamp": datetime.now().isoformat(),
            "content_id": answer_result.get("content_id"),
            "chunk_id": answer_result.get("chunk_id"),
            "session_id": answer_result.get("session_id"),
            "data": {
                "speed": speed,
                "attempts": new_attempt,
                "correct_count": correct_count,
            },
            "memory_type": "long_term",
            "weight": 1.5,
        }


event_detector = EventDetector()
