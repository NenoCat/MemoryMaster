from typing import Dict, List, Any, Optional
from datetime import datetime
from ..core.database import db_store


class DataStore:
    """数据存储代理类，使用 SQLite 持久化存储"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # 用户管理 - 委托给 db_store
    def save_user(self, user_id: str, user_data: Dict):
        db_store.save_user(user_id, user_data)

    def get_user_by_username(self, username: str) -> Optional[Dict]:
        return db_store.get_user_by_username(username)

    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        return db_store.get_user_by_id(user_id)

    def update_user(self, user_id: str, updates: Dict):
        db_store.update_user(user_id, updates)

    # 内容管理 - 委托给 db_store
    def save_content(self, content_id: str, content_data: Dict):
        db_store.save_content(content_id, content_data)

    def get_content(self, content_id: str) -> Optional[Dict]:
        return db_store.get_content(content_id)

    def get_all_contents(self) -> List[Dict]:
        return db_store.get_all_contents()

    def delete_content(self, content_id: str):
        db_store.delete_content(content_id)

    # 内容块管理 - 委托给 db_store
    def save_chunk(self, chunk_id: str, chunk_data: Dict):
        db_store.save_chunk(chunk_id, chunk_data)

    def get_chunk(self, chunk_id: str) -> Optional[Dict]:
        return db_store.get_chunk(chunk_id)

    def get_chunks_by_content(self, content_id: str) -> List[Dict]:
        return db_store.get_chunks_by_content(content_id)

    def search_chunks(self, query: str, limit: int = 10) -> List[Dict]:
        return db_store.search_chunks(query, limit)

    # 学习记录 - 委托给 db_store
    def add_learning_record(self, user_id: str, record: Dict):
        db_store.add_learning_record(user_id, record)

    def get_learning_records(self, user_id: str) -> List[Dict]:
        return db_store.get_learning_records(user_id)

    def get_wrong_records(self, user_id: str, limit: int = 10) -> List[Dict]:
        return db_store.get_wrong_records(user_id, limit)

    # 复习计划 - 委托给 db_store
    def add_review_schedule(self, user_id: str, schedule: Dict):
        db_store.add_review_schedule(user_id, schedule)

    def get_review_schedules(self, user_id: str) -> List[Dict]:
        return db_store.get_review_schedules(user_id)

    # 会话管理 - 委托给 db_store
    def save_session(self, session_id: str, session_data: Dict):
        db_store.save_session(session_id, session_data)

    def get_session(self, session_id: str) -> Optional[Dict]:
        return db_store.get_session(session_id)

    # Chat 会话 & 消息 - 委托给 db_store
    def create_chat_session(self, session_id: str, user_id: str, title: Optional[str] = None) -> Dict:
        return db_store.create_chat_session(session_id, user_id, title)

    def get_chat_sessions(self, user_id: str, limit: int = 20) -> List[Dict]:
        return db_store.get_chat_sessions(user_id, limit)

    def get_chat_session(self, session_id: str) -> Optional[Dict]:
        return db_store.get_chat_session(session_id)

    def update_chat_session_title(self, session_id: str, title: str):
        db_store.update_chat_session_title(session_id, title)

    def update_chat_session_timestamp(self, session_id: str):
        db_store.update_chat_session_timestamp(session_id)

    def add_chat_message(self, session_id: str, user_id: str, role: str,
                         content: str, action_data: Optional[str] = None) -> int:
        return db_store.add_chat_message(session_id, user_id, role, content, action_data)

    def get_chat_messages(self, session_id: str, limit: int = 100) -> List[Dict]:
        return db_store.get_chat_messages(session_id, limit)

    def get_recent_chat_messages(self, session_id: str, limit: int = 20) -> List[Dict]:
        return db_store.get_recent_chat_messages(session_id, limit)

    def delete_chat_session(self, session_id: str):
        db_store.delete_chat_session(session_id)

    # 题目生成任务管理 - 委托给 db_store
    def create_question_task(self, task_id: str, session_id: str, user_id: str, mode: str, total_count: int):
        db_store.create_question_task(task_id, session_id, user_id, mode, total_count)

    def update_question_task_progress(self, task_id: str, generated_count: int, questions: List[Dict]):
        db_store.update_question_task_progress(task_id, generated_count, questions)

    def complete_question_task(self, task_id: str, questions: List[Dict]):
        db_store.complete_question_task(task_id, questions)

    def fail_question_task(self, task_id: str, error_message: str):
        db_store.fail_question_task(task_id, error_message)

    def get_question_task(self, task_id: str) -> Optional[Dict]:
        return db_store.get_question_task(task_id)

    def get_question_task_by_session(self, session_id: str) -> Optional[Dict]:
        return db_store.get_question_task_by_session(session_id)

    # 记忆事件 - 委托给 db_store
    def add_memory_event(self, user_id: str, event: Dict):
        db_store.add_memory_event(user_id, event)

    def get_memory_events(self, user_id: str, memory_type: Optional[str] = None,
                          event_type: Optional[str] = None, limit: int = 100) -> List[Dict]:
        return db_store.get_memory_events(user_id, memory_type, event_type, limit)

    def get_unconsolidated_events(self, user_id: str, session_id: Optional[str] = None) -> List[Dict]:
        return db_store.get_unconsolidated_events(user_id, session_id)

    def consolidate_events(self, user_id: str, session_id: Optional[str] = None):
        db_store.consolidate_events(user_id, session_id)

    # 知识掌握图谱 - 委托给 db_store
    def upsert_knowledge_mastery(self, user_id: str, chunk_id: str, content_id: str, updates: Dict):
        db_store.upsert_knowledge_mastery(user_id, chunk_id, content_id, updates)

    def get_knowledge_mastery(self, user_id: str, chunk_id: str) -> Optional[Dict]:
        return db_store.get_knowledge_mastery(user_id, chunk_id)

    def get_all_mastery(self, user_id: str) -> List[Dict]:
        return db_store.get_all_mastery(user_id)

    def get_weak_point_mastery(self, user_id: str) -> List[Dict]:
        return db_store.get_weak_point_mastery(user_id)

    # Anki 卡片管理 - 委托给 db_store
    def save_anki_card(self, card_id: str, card_data: Dict):
        db_store.save_anki_card(card_id, card_data)

    def get_anki_card(self, card_id: str) -> Optional[Dict]:
        return db_store.get_anki_card(card_id)

    def get_anki_cards_by_chunk(self, chunk_id: str, user_id: str) -> List[Dict]:
        return db_store.get_anki_cards_by_chunk(chunk_id, user_id)

    def get_due_anki_cards(self, user_id: str) -> List[Dict]:
        return db_store.get_due_anki_cards(user_id)

    def get_due_anki_card_count(self, user_id: str) -> int:
        return db_store.get_due_anki_card_count(user_id)

    def delete_anki_card(self, card_id: str):
        db_store.delete_anki_card(card_id)

    def delete_anki_cards_by_chunk(self, chunk_id: str):
        db_store.delete_anki_cards_by_chunk(chunk_id)

    def save_anki_review(self, review_id: str, review_data: Dict):
        db_store.save_anki_review(review_id, review_data)

    # 画像快照 - 委托给 db_store
    def save_profile_snapshot(self, user_id: str, snapshot: Dict):
        db_store.save_profile_snapshot(user_id, snapshot)

    def get_latest_profile_snapshot(self, user_id: str) -> Optional[Dict]:
        return db_store.get_latest_profile_snapshot(user_id)

    def get_recent_learning_records(self, user_id: str, limit: int = 50) -> List[Dict]:
        return db_store.get_recent_learning_records(user_id, limit)


data_store = DataStore()
