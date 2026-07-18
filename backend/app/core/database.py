import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "memory_master.db"


def safe_json_loads(value: Any, default: Any = None) -> Any:
    """安全地解析 JSON 字符串，失败时返回默认值"""
    if not value:
        return default if default is not None else []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else []


def get_db_connection():
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 内容表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contents (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            tags TEXT DEFAULT '[]',
            created_at TEXT NOT NULL
        )
    """)

    # 内容块表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            content_id TEXT NOT NULL,
            content TEXT NOT NULL,
            keywords TEXT DEFAULT '[]',
            tags TEXT DEFAULT '[]',
            difficulty TEXT DEFAULT 'medium',
            created_at TEXT NOT NULL,
            FOREIGN KEY (content_id) REFERENCES contents(id) ON DELETE CASCADE
        )
    """)

    # 学习记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS learning_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            session_id TEXT,
            question_id TEXT,
            content_id TEXT,
            chunk_id TEXT,
            mode TEXT,
            correct BOOLEAN,
            score REAL,
            user_answer TEXT,
            correct_answer TEXT,
            explanation TEXT,
            suggestions TEXT DEFAULT '[]',
            date TEXT NOT NULL
        )
    """)

    # 复习计划表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS review_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            chunk_id TEXT NOT NULL,
            content_id TEXT,
            next_review_at TEXT NOT NULL,
            review_count INTEGER DEFAULT 0,
            retention_rate REAL DEFAULT 1.0,
            UNIQUE(user_id, chunk_id)
        )
    """)

    # 会话表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            mode TEXT,
            questions TEXT NOT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT
        )
    """)

    # 用户表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            nickname TEXT,
            token_version INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)

    # 题目生成任务表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS question_generation_tasks (
            task_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            mode TEXT NOT NULL,
            total_count INTEGER NOT NULL,
            generated_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'pending',
            questions TEXT DEFAULT '[]',
            error_message TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 记忆事件表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            content_id TEXT,
            chunk_id TEXT,
            session_id TEXT,
            data TEXT DEFAULT '{}',
            memory_type TEXT DEFAULT 'short_term',
            weight REAL DEFAULT 1.0,
            consolidated BOOLEAN DEFAULT 0
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_memory_events_user_type ON memory_events(user_id, event_type)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_memory_events_user_timestamp ON memory_events(user_id, timestamp)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_memory_events_user_memory_type ON memory_events(user_id, memory_type)"
    )

    # 知识掌握图谱表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_mastery (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            chunk_id TEXT NOT NULL,
            content_id TEXT NOT NULL,
            mastery_level REAL DEFAULT 0,
            attempt_count INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            avg_score REAL DEFAULT 0,
            best_score REAL DEFAULT 0,
            last_reviewed_at TEXT,
            review_stage INTEGER DEFAULT 0,
            retention_rate REAL DEFAULT 1.0,
            is_weak_point BOOLEAN DEFAULT 0,
            is_mastered BOOLEAN DEFAULT 0,
            UNIQUE(user_id, chunk_id)
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_knowledge_mastery_user ON knowledge_mastery(user_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_knowledge_mastery_weak ON knowledge_mastery(user_id, is_weak_point)"
    )

    # Anki 卡片表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anki_cards (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            chunk_id TEXT NOT NULL,
            content_id TEXT NOT NULL,
            front TEXT NOT NULL,
            back TEXT NOT NULL,
            card_type TEXT DEFAULT 'basic',
            interval REAL DEFAULT 1.0,
            easiness REAL DEFAULT 2.5,
            repetitions INTEGER DEFAULT 0,
            due_at TEXT,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_anki_cards_user ON anki_cards(user_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_anki_cards_chunk ON anki_cards(chunk_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_anki_cards_due ON anki_cards(user_id, due_at)"
    )

    # Anki 复习记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anki_reviews (
            id TEXT PRIMARY KEY,
            card_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            rating INTEGER NOT NULL,
            prev_interval REAL,
            new_interval REAL,
            reviewed_at TEXT NOT NULL
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_anki_reviews_card ON anki_reviews(card_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_anki_reviews_user ON anki_reviews(user_id)"
    )

    # 用户画像快照表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profile_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            learning_style TEXT,
            memory_speed TEXT,
            memory_retention TEXT,
            learning_stability TEXT,
            progress_trend TEXT,
            weak_points TEXT DEFAULT '[]',
            strengths TEXT DEFAULT '[]',
            analysis_summary TEXT,
            updated_at TEXT NOT NULL
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_profile_snapshots_user ON profile_snapshots(user_id, updated_at)"
    )

    # Chat 会话表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            title TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON chat_sessions(user_id, updated_at)"
    )

    # Chat 消息表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            action_data TEXT,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id, created_at)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_messages_user ON chat_messages(user_id)"
    )

    conn.commit()
    conn.close()


def migrate_db():
    """数据库迁移：添加缺失的列"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 检查 learning_records 表是否有新字段
    cursor.execute("PRAGMA table_info(learning_records)")
    columns = [row[1] for row in cursor.fetchall()]

    migrations = []
    if "user_answer" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN user_answer TEXT")
    if "correct_answer" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN correct_answer TEXT")
    if "explanation" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN explanation TEXT")
    if "suggestions" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN suggestions TEXT DEFAULT '[]'")
    if "question_text" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN question_text TEXT")
    if "options" not in columns:
        migrations.append("ALTER TABLE learning_records ADD COLUMN options TEXT DEFAULT '[]'")

    for migration in migrations:
        cursor.execute(migration)

    # 检查 sessions 表是否有 ended_at 字段
    cursor.execute("PRAGMA table_info(sessions)")
    session_columns = [row[1] for row in cursor.fetchall()]
    if "ended_at" not in session_columns:
        cursor.execute("ALTER TABLE sessions ADD COLUMN ended_at TEXT")

    # 检查 users 表是否有 token_version 字段
    cursor.execute("PRAGMA table_info(users)")
    user_columns = [row[1] for row in cursor.fetchall()]
    if "token_version" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN token_version INTEGER DEFAULT 1")

    # 检查 review_schedules 表是否有 content_id 字段
    cursor.execute("PRAGMA table_info(review_schedules)")
    rs_columns = [row[1] for row in cursor.fetchall()]
    if "content_id" not in rs_columns:
        cursor.execute("ALTER TABLE review_schedules ADD COLUMN content_id TEXT")

    conn.commit()
    conn.close()


class DatabaseStore:
    """SQLite 数据存储"""

    def __init__(self):
        init_db()
        migrate_db()

    # ========== 用户管理 ==========
    def save_user(self, user_id: str, user_data: dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO users (id, username, email, password_hash, nickname, token_version, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                user_data.get("username", ""),
                user_data.get("email", ""),
                user_data.get("password_hash", ""),
                user_data.get("nickname", ""),
                user_data.get("token_version", 1),
                user_data.get("created_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_user_by_username(self, username: str) -> Optional[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row["id"],
                "username": row["username"],
                "email": row["email"],
                "password_hash": row["password_hash"],
                "nickname": row["nickname"],
                "token_version": row["token_version"] if "token_version" in row.keys() else 1,
                "created_at": row["created_at"]
            }
        return None

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row["id"],
                "username": row["username"],
                "email": row["email"],
                "password_hash": row["password_hash"],
                "nickname": row["nickname"],
                "token_version": row["token_version"] if "token_version" in row.keys() else 1,
                "created_at": row["created_at"]
            }
        return None

    def update_user(self, user_id: str, updates: dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        fields = []
        values = []
        for key in ["username", "email", "password_hash", "nickname", "token_version"]:
            if key in updates:
                fields.append(f"{key} = ?")
                values.append(updates[key])
        if not fields:
            conn.close()
            return
        values.append(user_id)
        cursor.execute(
            f"UPDATE users SET {', '.join(fields)} WHERE id = ?",
            values
        )
        conn.commit()
        conn.close()

    # 内容管理
    def save_content(self, content_id: str, content_data: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO contents (id, title, tags, created_at)
               VALUES (?, ?, ?, ?)""",
            (
                content_id,
                content_data.get("title", ""),
                json.dumps(content_data.get("tags", [])),
                content_data.get("created_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_content(self, content_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM contents WHERE id = ?", (content_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row["id"],
                "title": row["title"],
                "tags": safe_json_loads(row["tags"]),
                "created_at": row["created_at"]
            }
        return None

    def get_all_contents(self) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM contents ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "tags": safe_json_loads(row["tags"]),
                "created_at": row["created_at"]
            }
            for row in rows
        ]

    def delete_content(self, content_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        # 先级联删除 chunks，确保数据一致性
        cursor.execute("DELETE FROM chunks WHERE content_id = ?", (content_id,))
        cursor.execute("DELETE FROM contents WHERE id = ?", (content_id,))
        conn.commit()
        conn.close()

    # 内容块管理
    def save_chunk(self, chunk_id: str, chunk_data: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO chunks
               (id, content_id, content, keywords, tags, difficulty, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                chunk_id,
                chunk_data.get("content_id", ""),
                chunk_data.get("content", ""),
                json.dumps(chunk_data.get("keywords", [])),
                json.dumps(chunk_data.get("tags", [])),
                chunk_data.get("difficulty", "medium"),
                chunk_data.get("created_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_chunk(self, chunk_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chunks WHERE id = ?", (chunk_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_chunk(row)
        return None

    def get_chunks_by_content(self, content_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM chunks WHERE content_id = ? ORDER BY created_at",
            (content_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_chunk(row) for row in rows]

    def delete_chunk(self, chunk_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chunks WHERE id = ?", (chunk_id,))
        conn.commit()
        conn.close()

    def search_chunks(self, query: str, limit: int = 10) -> List[Dict]:
        """使用中文文本匹配搜索内容块（基于 SQLite LIKE）"""
        conn = get_db_connection()
        cursor = conn.cursor()
        q = f"%{query}%"

        cursor.execute("""
            SELECT
                c.id as chunk_id,
                c.content_id,
                c.content,
                c.keywords,
                c.tags,
                c.difficulty,
                co.title
            FROM chunks c
            JOIN contents co ON c.content_id = co.id
            WHERE c.content LIKE ? OR co.title LIKE ? OR c.keywords LIKE ? OR c.tags LIKE ?
            ORDER BY
                CASE WHEN co.title LIKE ? THEN 0 ELSE 1 END,
                CASE WHEN c.content LIKE ? THEN 0 ELSE 1 END,
                c.created_at DESC
            LIMIT ?
        """, (q, q, q, q, q, q, limit))

        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            results.append({
                "chunk_id": row["chunk_id"],
                "content_id": row["content_id"],
                "content": row["content"],
                "title": row["title"],
                "keywords": safe_json_loads(row["keywords"]),
                "tags": safe_json_loads(row["tags"]),
                "difficulty": row["difficulty"],
            })
        return results

    def _row_to_chunk(self, row) -> Dict:
        return {
            "id": row["id"],
            "content_id": row["content_id"],
            "content": row["content"],
            "keywords": safe_json_loads(row["keywords"]),
            "tags": safe_json_loads(row["tags"]),
            "difficulty": row["difficulty"],
            "created_at": row["created_at"]
        }

    # 学习记录
    def add_learning_record(self, user_id: str, record: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO learning_records
               (user_id, session_id, question_id, content_id, chunk_id, mode, correct, score, user_answer, correct_answer, explanation, suggestions, question_text, options, date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                record.get("session_id", ""),
                record.get("question_id", ""),
                record.get("content_id", ""),
                record.get("chunk_id", ""),
                record.get("mode", ""),
                record.get("correct", False),
                record.get("score", 0),
                record.get("user_answer", ""),
                record.get("correct_answer", ""),
                record.get("explanation", ""),
                json.dumps(record.get("suggestions", [])),
                record.get("question_text", ""),
                json.dumps(record.get("options", [])),
                record.get("date", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_learning_records(self, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM learning_records WHERE user_id = ? ORDER BY date DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        result = []
        for row in rows:
            try:
                question_text = row["question_text"]
            except (KeyError, IndexError):
                question_text = ""

            try:
                options = safe_json_loads(row["options"])
            except (KeyError, IndexError):
                options = []

            result.append({
                "id": row["id"],
                "session_id": row["session_id"],
                "question_id": row["question_id"],
                "content_id": row["content_id"],
                "chunk_id": row["chunk_id"],
                "mode": row["mode"],
                "correct": bool(row["correct"]),
                "score": row["score"],
                "user_answer": row["user_answer"],
                "correct_answer": row["correct_answer"],
                "explanation": row["explanation"],
                "suggestions": safe_json_loads(row["suggestions"]),
                "question_text": question_text,
                "options": options,
                "date": row["date"]
            })
        return result

    def get_wrong_records(self, user_id: str, limit: int = 10) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM learning_records WHERE user_id = ? AND correct = 0 ORDER BY date DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        all_wrong = []
        for row in rows:
            try:
                question_text = row["question_text"]
            except (KeyError, IndexError):
                question_text = ""

            try:
                options = safe_json_loads(row["options"])
            except (KeyError, IndexError):
                options = []

            all_wrong.append({
                "id": row["id"],
                "session_id": row["session_id"],
                "question_id": row["question_id"],
                "content_id": row["content_id"],
                "chunk_id": row["chunk_id"],
                "mode": row["mode"],
                "correct": bool(row["correct"]),
                "score": row["score"],
                "user_answer": row["user_answer"],
                "correct_answer": row["correct_answer"],
                "explanation": row["explanation"],
                "suggestions": safe_json_loads(row["suggestions"]),
                "question_text": question_text,
                "options": options,
                "date": row["date"]
            })

        import random as _random
        _random.shuffle(all_wrong)
        return all_wrong[:limit]

    # 复习计划
    def add_review_schedule(self, user_id: str, schedule: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO review_schedules
               (user_id, chunk_id, content_id, next_review_at, review_count, retention_rate)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                schedule.get("chunk_id", ""),
                schedule.get("content_id"),
                schedule.get("next_review_at", ""),
                schedule.get("review_count", 0),
                schedule.get("retention_rate", 1.0)
            )
        )
        conn.commit()
        conn.close()

    def get_review_schedules(self, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM review_schedules WHERE user_id = ? ORDER BY next_review_at",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "user_id": row["user_id"],
                "chunk_id": row["chunk_id"],
                "content_id": row["content_id"] if "content_id" in row.keys() else None,
                "next_review_at": row["next_review_at"],
                "review_count": row["review_count"],
                "retention_rate": row["retention_rate"]
            }
            for row in rows
        ]

    # 会话管理
    def save_session(self, session_id: str, session_data: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO sessions
               (session_id, user_id, mode, questions, started_at, ended_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                session_data.get("user_id", ""),
                session_data.get("mode", ""),
                json.dumps(session_data.get("questions", [])),
                session_data.get("started_at", datetime.now().isoformat()),
                session_data.get("ended_at")
            )
        )
        conn.commit()
        conn.close()

    def get_session(self, session_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "mode": row["mode"],
                "questions": safe_json_loads(row["questions"]),
                "started_at": row["started_at"],
                "ended_at": row["ended_at"] if "ended_at" in row.keys() else None
            }
        return None

    # 题目生成任务管理
    def create_question_task(self, task_id: str, session_id: str, user_id: str, mode: str, total_count: int):
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            """INSERT INTO question_generation_tasks
               (task_id, session_id, user_id, mode, total_count, generated_count, status, questions, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 0, 'pending', '[]', ?, ?)""",
            (task_id, session_id, user_id, mode, total_count, now, now)
        )
        conn.commit()
        conn.close()

    def update_question_task_progress(self, task_id: str, generated_count: int, questions: List[Dict]):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE question_generation_tasks
               SET generated_count = ?, questions = ?, updated_at = ?
               WHERE task_id = ?""",
            (generated_count, json.dumps(questions), datetime.now().isoformat(), task_id)
        )
        conn.commit()
        conn.close()

    def complete_question_task(self, task_id: str, questions: List[Dict]):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE question_generation_tasks
               SET status = 'completed', generated_count = total_count, questions = ?, updated_at = ?
               WHERE task_id = ?""",
            (json.dumps(questions), datetime.now().isoformat(), task_id)
        )
        conn.commit()
        conn.close()

    def fail_question_task(self, task_id: str, error_message: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE question_generation_tasks
               SET status = 'failed', error_message = ?, updated_at = ?
               WHERE task_id = ?""",
            (error_message, datetime.now().isoformat(), task_id)
        )
        conn.commit()
        conn.close()

    def get_question_task(self, task_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM question_generation_tasks WHERE task_id = ?", (task_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "task_id": row["task_id"],
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "mode": row["mode"],
                "total_count": row["total_count"],
                "generated_count": row["generated_count"],
                "status": row["status"],
                "questions": json.loads(row["questions"]),
                "error_message": row["error_message"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
        return None

    def get_question_task_by_session(self, session_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM question_generation_tasks WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "task_id": row["task_id"],
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "mode": row["mode"],
                "total_count": row["total_count"],
                "generated_count": row["generated_count"],
                "status": row["status"],
                "questions": json.loads(row["questions"]),
                "error_message": row["error_message"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
        return None

    # ========== 记忆事件管理 ==========
    def add_memory_event(self, user_id: str, event: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO memory_events
               (user_id, event_type, timestamp, content_id, chunk_id, session_id, data, memory_type, weight, consolidated)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                event.get("event_type", ""),
                event.get("timestamp", datetime.now().isoformat()),
                event.get("content_id"),
                event.get("chunk_id"),
                event.get("session_id"),
                json.dumps(event.get("data", {})),
                event.get("memory_type", "short_term"),
                event.get("weight", 1.0),
                event.get("consolidated", False)
            )
        )
        conn.commit()
        conn.close()

    def get_memory_events(self, user_id: str, memory_type: Optional[str] = None,
                          event_type: Optional[str] = None, limit: int = 100) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        conditions = ["user_id = ?"]
        params: list = [user_id]
        if memory_type:
            conditions.append("memory_type = ?")
            params.append(memory_type)
        if event_type:
            conditions.append("event_type = ?")
            params.append(event_type)
        params.append(limit)
        cursor.execute(
            f"SELECT * FROM memory_events WHERE {' AND '.join(conditions)} ORDER BY timestamp DESC LIMIT ?",
            params
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "user_id": row["user_id"],
                "event_type": row["event_type"],
                "timestamp": row["timestamp"],
                "content_id": row["content_id"],
                "chunk_id": row["chunk_id"],
                "session_id": row["session_id"],
                "data": safe_json_loads(row["data"], {}),
                "memory_type": row["memory_type"],
                "weight": row["weight"],
                "consolidated": bool(row["consolidated"])
            }
            for row in rows
        ]

    def get_unconsolidated_events(self, user_id: str, session_id: Optional[str] = None) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        conditions = ["user_id = ?", "consolidated = 0"]
        params: list = [user_id]
        if session_id:
            conditions.append("session_id = ?")
            params.append(session_id)
        cursor.execute(
            f"SELECT * FROM memory_events WHERE {' AND '.join(conditions)} ORDER BY timestamp ASC",
            params
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "user_id": row["user_id"],
                "event_type": row["event_type"],
                "timestamp": row["timestamp"],
                "content_id": row["content_id"],
                "chunk_id": row["chunk_id"],
                "session_id": row["session_id"],
                "data": safe_json_loads(row["data"], {}),
                "memory_type": row["memory_type"],
                "weight": row["weight"],
                "consolidated": bool(row["consolidated"])
            }
            for row in rows
        ]

    def consolidate_events(self, user_id: str, session_id: Optional[str] = None):
        conn = get_db_connection()
        cursor = conn.cursor()
        conditions = ["user_id = ?", "consolidated = 0"]
        params: list = [user_id]
        if session_id:
            conditions.append("session_id = ?")
            params.append(session_id)
        cursor.execute(
            f"UPDATE memory_events SET consolidated = 1, memory_type = 'long_term' WHERE {' AND '.join(conditions)}",
            params
        )
        conn.commit()
        conn.close()

    # ========== 知识掌握图谱 ==========
    def upsert_knowledge_mastery(self, user_id: str, chunk_id: str, content_id: str, updates: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_mastery WHERE user_id = ? AND chunk_id = ?",
            (user_id, chunk_id)
        )
        row = cursor.fetchone()
        if row:
            fields = []
            values = []
            for key in ["mastery_level", "attempt_count", "correct_count", "avg_score",
                        "best_score", "last_reviewed_at", "review_stage", "retention_rate",
                        "is_weak_point", "is_mastered"]:
                if key in updates:
                    fields.append(f"{key} = ?")
                    values.append(updates[key])
            if not fields:
                conn.close()
                return
            values.extend([user_id, chunk_id])
            cursor.execute(
                f"UPDATE knowledge_mastery SET {', '.join(fields)} WHERE user_id = ? AND chunk_id = ?",
                values
            )
        else:
            cursor.execute(
                """INSERT INTO knowledge_mastery
                   (user_id, chunk_id, content_id, mastery_level, attempt_count, correct_count,
                    avg_score, best_score, last_reviewed_at, review_stage, retention_rate,
                    is_weak_point, is_mastered)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    chunk_id,
                    content_id,
                    updates.get("mastery_level", 0),
                    updates.get("attempt_count", 0),
                    updates.get("correct_count", 0),
                    updates.get("avg_score", 0),
                    updates.get("best_score", 0),
                    updates.get("last_reviewed_at"),
                    updates.get("review_stage", 0),
                    updates.get("retention_rate", 1.0),
                    updates.get("is_weak_point", False),
                    updates.get("is_mastered", False)
                )
            )
        conn.commit()
        conn.close()

    def get_knowledge_mastery(self, user_id: str, chunk_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_mastery WHERE user_id = ? AND chunk_id = ?",
            (user_id, chunk_id)
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_mastery(row)
        return None

    def get_all_mastery(self, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_mastery WHERE user_id = ? ORDER BY mastery_level ASC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_mastery(row) for row in rows]

    def get_weak_point_mastery(self, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM knowledge_mastery WHERE user_id = ? AND is_weak_point = 1 ORDER BY mastery_level ASC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_mastery(row) for row in rows]

    def _row_to_mastery(self, row) -> Dict:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "chunk_id": row["chunk_id"],
            "content_id": row["content_id"],
            "mastery_level": row["mastery_level"],
            "attempt_count": row["attempt_count"],
            "correct_count": row["correct_count"],
            "avg_score": row["avg_score"],
            "best_score": row["best_score"],
            "last_reviewed_at": row["last_reviewed_at"],
            "review_stage": row["review_stage"],
            "retention_rate": row["retention_rate"],
            "is_weak_point": bool(row["is_weak_point"]),
            "is_mastered": bool(row["is_mastered"])
        }

    # ========== Anki 卡片管理 ==========
    def save_anki_card(self, card_id: str, card_data: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT OR REPLACE INTO anki_cards
               (id, user_id, chunk_id, content_id, front, back, card_type,
                interval, easiness, repetitions, due_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                card_id,
                card_data.get("user_id", ""),
                card_data.get("chunk_id", ""),
                card_data.get("content_id", ""),
                card_data.get("front", ""),
                card_data.get("back", ""),
                card_data.get("card_type", "basic"),
                card_data.get("interval", 1.0),
                card_data.get("easiness", 2.5),
                card_data.get("repetitions", 0),
                card_data.get("due_at"),
                card_data.get("created_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_anki_card(self, card_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM anki_cards WHERE id = ?", (card_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return self._row_to_anki_card(row)
        return None

    def get_anki_cards_by_chunk(self, chunk_id: str, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM anki_cards WHERE chunk_id = ? AND user_id = ? ORDER BY created_at",
            (chunk_id, user_id)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_anki_card(row) for row in rows]

    def get_due_anki_cards(self, user_id: str) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            "SELECT * FROM anki_cards WHERE user_id = ? AND due_at <= ? ORDER BY due_at",
            (user_id, now)
        )
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_anki_card(row) for row in rows]

    def get_due_anki_card_count(self, user_id: str) -> int:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM anki_cards WHERE user_id = ? AND due_at <= ?",
            (user_id, now)
        )
        row = cursor.fetchone()
        conn.close()
        return row["cnt"] if row else 0

    def delete_anki_card(self, card_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM anki_reviews WHERE card_id = ?", (card_id,))
        cursor.execute("DELETE FROM anki_cards WHERE id = ?", (card_id,))
        conn.commit()
        conn.close()

    def delete_anki_cards_by_chunk(self, chunk_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM anki_cards WHERE chunk_id = ?", (chunk_id,))
        card_ids = [row["id"] for row in cursor.fetchall()]
        for cid in card_ids:
            cursor.execute("DELETE FROM anki_reviews WHERE card_id = ?", (cid,))
        cursor.execute("DELETE FROM anki_cards WHERE chunk_id = ?", (chunk_id,))
        conn.commit()
        conn.close()

    def save_anki_review(self, review_id: str, review_data: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO anki_reviews
               (id, card_id, user_id, rating, prev_interval, new_interval, reviewed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                review_id,
                review_data.get("card_id", ""),
                review_data.get("user_id", ""),
                review_data.get("rating", 3),
                review_data.get("prev_interval"),
                review_data.get("new_interval"),
                review_data.get("reviewed_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def _row_to_anki_card(self, row) -> Dict:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "chunk_id": row["chunk_id"],
            "content_id": row["content_id"],
            "front": row["front"],
            "back": row["back"],
            "card_type": row["card_type"],
            "interval": row["interval"],
            "easiness": row["easiness"],
            "repetitions": row["repetitions"],
            "due_at": row["due_at"],
            "created_at": row["created_at"]
        }

    # ========== 画像快照 ==========
    def save_profile_snapshot(self, user_id: str, snapshot: Dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO profile_snapshots
               (user_id, learning_style, memory_speed, memory_retention, learning_stability,
                progress_trend, weak_points, strengths, analysis_summary, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                snapshot.get("learning_style"),
                snapshot.get("memory_speed"),
                snapshot.get("memory_retention"),
                snapshot.get("learning_stability"),
                snapshot.get("progress_trend"),
                json.dumps(snapshot.get("weak_points", [])),
                json.dumps(snapshot.get("strengths", [])),
                snapshot.get("analysis_summary"),
                snapshot.get("updated_at", datetime.now().isoformat())
            )
        )
        conn.commit()
        conn.close()

    def get_latest_profile_snapshot(self, user_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM profile_snapshots WHERE user_id = ? ORDER BY updated_at DESC LIMIT 1",
            (user_id,)
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row["id"],
                "user_id": row["user_id"],
                "learning_style": row["learning_style"],
                "memory_speed": row["memory_speed"],
                "memory_retention": row["memory_retention"],
                "learning_stability": row["learning_stability"],
                "progress_trend": row["progress_trend"],
                "weak_points": safe_json_loads(row["weak_points"]),
                "strengths": safe_json_loads(row["strengths"]),
                "analysis_summary": row["analysis_summary"],
                "updated_at": row["updated_at"]
            }
        return None

    def get_recent_learning_records(self, user_id: str, limit: int = 50) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM learning_records WHERE user_id = ? ORDER BY date DESC LIMIT ?",
            (user_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()
        result = []
        for row in rows:
            try:
                question_text = row["question_text"]
            except (KeyError, IndexError):
                question_text = ""
            try:
                options = safe_json_loads(row["options"])
            except (KeyError, IndexError):
                options = []
            result.append({
                "id": row["id"],
                "session_id": row["session_id"],
                "question_id": row["question_id"],
                "content_id": row["content_id"],
                "chunk_id": row["chunk_id"],
                "mode": row["mode"],
                "correct": bool(row["correct"]),
                "score": row["score"],
                "user_answer": row["user_answer"],
                "correct_answer": row["correct_answer"],
                "explanation": row["explanation"],
                "suggestions": safe_json_loads(row["suggestions"]),
                "question_text": question_text,
                "options": options,
                "date": row["date"]
            })
        return result

    # ========== Chat 会话 & 消息 ==========
    def create_chat_session(self, session_id: str, user_id: str, title: Optional[str] = None) -> Dict:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            """INSERT INTO chat_sessions (id, user_id, title, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (session_id, user_id, title, now, now)
        )
        conn.commit()
        conn.close()
        return {"id": session_id, "user_id": user_id, "title": title, "created_at": now, "updated_at": now}

    def get_chat_sessions(self, user_id: str, limit: int = 20) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM chat_sessions WHERE user_id = ? ORDER BY updated_at DESC LIMIT ?",
            (user_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "user_id": row["user_id"],
                "title": row["title"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        ]

    def get_chat_session(self, session_id: str) -> Optional[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_sessions WHERE id = ?", (session_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row["id"],
                "user_id": row["user_id"],
                "title": row["title"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        return None

    def update_chat_session_title(self, session_id: str, title: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE chat_sessions SET title = ?, updated_at = ? WHERE id = ?",
            (title, datetime.now().isoformat(), session_id)
        )
        conn.commit()
        conn.close()

    def update_chat_session_timestamp(self, session_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE chat_sessions SET updated_at = ? WHERE id = ?",
            (datetime.now().isoformat(), session_id)
        )
        conn.commit()
        conn.close()

    def add_chat_message(self, session_id: str, user_id: str, role: str,
                         content: str, action_data: Optional[str] = None) -> int:
        conn = get_db_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute(
            """INSERT INTO chat_messages (session_id, user_id, role, content, action_data, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (session_id, user_id, role, content, action_data, now)
        )
        msg_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return msg_id

    def get_chat_messages(self, session_id: str, limit: int = 100) -> List[Dict]:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
            (session_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "role": row["role"],
                "content": row["content"],
                "action_data": row["action_data"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_recent_chat_messages(self, session_id: str, limit: int = 20) -> List[Dict]:
        """获取最近 N 条消息（用于 LLM 上下文）"""
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM (
                SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at DESC LIMIT ?
            ) ORDER BY created_at ASC""",
            (session_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()
        return [
            {
                "id": row["id"],
                "session_id": row["session_id"],
                "user_id": row["user_id"],
                "role": row["role"],
                "content": row["content"],
                "action_data": row["action_data"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def delete_chat_session(self, session_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        cursor.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
        conn.commit()
        conn.close()


db_store = DatabaseStore()
