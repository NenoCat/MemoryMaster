from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
from enum import Enum


# ============== 用户认证 ==============

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    nickname: Optional[str] = None


class UserUpdate(BaseModel):
    """用户信息更新（密码需通过 change-password 接口修改）"""
    email: Optional[EmailStr] = None
    nickname: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    nickname: Optional[str] = None
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=6, max_length=128)


# ============== 内容管理 ==============

class ContentChunk(BaseModel):
    id: str
    content: str
    keywords: List[str] = []
    tags: List[str] = []
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    created_at: datetime = Field(default_factory=datetime.now)


class ContentImportRequest(BaseModel):
    text: Optional[str] = None
    title: Optional[str] = None
    tags: List[str] = []
    file_type: Optional[str] = "text"  # "text" | "pdf"
    file_content: Optional[str] = None  # base64 encoded file content
    pages: List[str] = []  # base64 encoded images for PDF OCR


class ContentImportResponse(BaseModel):
    content_id: str
    chunks: List[ContentChunk]
    total_chunks: int


class ContentDetail(BaseModel):
    id: str
    title: str
    chunks: List[ContentChunk]
    tags: List[str]
    created_at: datetime


class SimilarChunk(BaseModel):
    chunk_id: str
    content_id: str
    content: str
    keywords: List[str] = []
    tags: List[str] = []
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    similarity: float  # 0-100 的相似度分数


class SimilarContentResponse(BaseModel):
    content_id: str
    similar_chunks: List[SimilarChunk]


class SearchResult(BaseModel):
    chunk_id: str
    content_id: str
    content: str
    title: str = ""  # 由 API 层填充
    keywords: List[str] = []
    tags: List[str] = []
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    similarity: float


class SearchContentResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total_count: int


# ============== 训练 ==============

class TrainingMode(str, Enum):
    FILL_BLANK = "fill_blank"
    CHOICE = "choice"
    WRONG_BOOK = "wrong_book"
    VOICE = "voice"


class Question(BaseModel):
    id: str
    content_id: str
    chunk_id: str
    mode: TrainingMode
    question: str
    options: Optional[List[str]] = None
    answer: str
    hints: List[str] = []


class TrainingStartRequest(BaseModel):
    user_id: Optional[str] = None  # 已弃用，从 JWT token 获取
    content_ids: Optional[List[str]] = None
    mode: TrainingMode = TrainingMode.FILL_BLANK
    question_count: int = 5
    voice_selections: Optional[List[Dict[str, Any]]] = None  # 语音背诵模式下的选择


class TrainingStartResponse(BaseModel):
    session_id: str
    task_id: str
    questions: List[Question] = []
    status: str = "pending"
    progress: int = 0


class QuestionGenerationTask(BaseModel):
    task_id: str
    session_id: str
    user_id: str
    mode: TrainingMode
    total_count: int
    generated_count: int = 0
    status: str = "pending"  # pending, generating, completed, failed
    questions: List[Question] = []
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class QuestionGenerationProgress(BaseModel):
    task_id: str
    session_id: str
    status: str
    progress: int  # 0-100
    total_count: int
    generated_count: int
    questions: List[Question] = []
    error_message: Optional[str] = None


class AnswerSubmitRequest(BaseModel):
    session_id: str
    question_id: str
    answer: str


class AnswerSubmitResponse(BaseModel):
    correct: bool
    score: float
    correct_answer: str
    explanation: str
    suggestions: List[str] = []


# ============== 用户画像 ==============

class LearningStyle(str, Enum):
    VISUAL = "visual"
    AUDITORY = "auditory"
    READING = "reading"
    MIXED = "mixed"


class MemorySpeed(str, Enum):
    FAST = "fast"
    MEDIUM = "medium"
    SLOW = "slow"


class MemoryRetention(str, Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class LearningStability(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ProgressTrend(str, Enum):
    UP = "up"
    STABLE = "stable"
    DOWN = "down"


class UserProfile(BaseModel):
    user_id: str
    learning_style: LearningStyle = LearningStyle.MIXED
    memory_speed: MemorySpeed = MemorySpeed.MEDIUM
    memory_retention: MemoryRetention = MemoryRetention.MEDIUM
    learning_stability: LearningStability = LearningStability.MEDIUM
    progress_trend: ProgressTrend = ProgressTrend.STABLE
    weak_points: List[str] = []
    strengths: List[str] = []


class LearningStats(BaseModel):
    total_study_time: int
    total_questions: int
    correct_rate: float
    streak_days: int
    last_study_date: Optional[datetime]


# ============== 记忆复习 ==============

class ReviewItem(BaseModel):
    chunk_id: str
    content_id: str
    content_preview: str
    content_full: str = ""
    keywords: List[str] = []
    review_stage: int
    next_review_date: datetime
    priority: Literal["high", "medium", "low"]


class ReviewListResponse(BaseModel):
    user_id: str
    items: List[ReviewItem]
    total_count: int


class ReviewScheduleRequest(BaseModel):
    chunk_id: str
    performance_score: float


class ReviewScheduleResponse(BaseModel):
    success: bool
    next_review_date: datetime
    review_stage: int


# ============== 记忆事件 ==============

class MemoryEventType(str, Enum):
    ANSWER_SUBMITTED = "answer_submitted"
    STREAK_CORRECT = "streak_correct"
    STREAK_WRONG = "streak_wrong"
    FIRST_MASTERY = "first_mastery"
    RETENTION_CONFIRMED = "retention_confirmed"
    RETENTION_DECAYED = "retention_decayed"
    DIFFICULTY_BREAKTHROUGH = "difficulty_breakthrough"
    MODE_PREFERENCE = "mode_preference"
    SESSION_SUMMARY = "session_summary"
    SPEED_MILESTONE = "speed_milestone"


class MemoryEvent(BaseModel):
    id: Optional[int] = None
    user_id: str
    event_type: MemoryEventType
    timestamp: datetime = Field(default_factory=datetime.now)
    content_id: Optional[str] = None
    chunk_id: Optional[str] = None
    session_id: Optional[str] = None
    data: Dict[str, Any] = {}
    memory_type: Literal["short_term", "long_term"] = "short_term"
    weight: float = 1.0
    consolidated: bool = False


class MemoryEventResponse(BaseModel):
    id: int
    user_id: str
    event_type: str
    timestamp: str
    content_id: Optional[str] = None
    chunk_id: Optional[str] = None
    session_id: Optional[str] = None
    data: Dict[str, Any] = {}
    memory_type: str
    weight: float
    consolidated: bool


class MemoryEventListResponse(BaseModel):
    events: List[MemoryEventResponse]
    total_count: int


# ============== 知识掌握图谱 ==============

class KnowledgeMastery(BaseModel):
    chunk_id: str
    content_id: str
    mastery_level: float = 0
    attempt_count: int = 0
    correct_count: int = 0
    avg_score: float = 0
    best_score: float = 0
    last_reviewed_at: Optional[str] = None
    review_stage: int = 0
    retention_rate: float = 1.0
    is_weak_point: bool = False
    is_mastered: bool = False
    chunk_content: Optional[str] = None
    content_title: Optional[str] = None


class KnowledgeMasteryListResponse(BaseModel):
    items: List[KnowledgeMastery]
    total_count: int


class WeakPointDetail(BaseModel):
    chunk_id: str
    content_id: str
    content_title: Optional[str] = None
    chunk_content: Optional[str] = None
    mastery_level: float
    attempt_count: int
    correct_count: int
    avg_score: float
    is_mastered: bool


class WeakPointListResponse(BaseModel):
    items: List[WeakPointDetail]
    total_count: int


# ============== Anki 卡片 ==============

class AnkiCardCreate(BaseModel):
    """手动创建 Anki 卡片"""
    front: str
    back: str
    card_type: Literal["basic", "cloze"] = "basic"


class AnkiCardResponse(BaseModel):
    id: str
    user_id: str
    chunk_id: str
    content_id: str
    front: str
    back: str
    card_type: str = "basic"
    interval: float = 1.0
    easiness: float = 2.5
    repetitions: int = 0
    due_at: Optional[str] = None
    created_at: str


class AnkiCardListResponse(BaseModel):
    cards: List[AnkiCardResponse]
    total_count: int


class AnkiReviewRequest(BaseModel):
    rating: int = Field(..., ge=1, le=4, description="1=忘了 2=困难 3=一般 4=轻松")


class AnkiReviewResponse(BaseModel):
    card: AnkiCardResponse
    prev_interval: float
    new_interval: float


class AnkiDueCountResponse(BaseModel):
    count: int


# ============== 画像快照 ==============

class ProfileSnapshot(BaseModel):
    user_id: str
    learning_style: Optional[LearningStyle] = None
    memory_speed: Optional[MemorySpeed] = None
    memory_retention: Optional[MemoryRetention] = None
    learning_stability: Optional[LearningStability] = None
    progress_trend: Optional[ProgressTrend] = None
    weak_points: List[str] = []
    strengths: List[str] = []
    analysis_summary: Optional[str] = None
    updated_at: datetime


# ============== AI 助手对话 ==============

class ActionData(BaseModel):
    """结构化动作数据，前端可据此执行操作"""
    type: Literal["start_training", "start_review", "navigate", "none"] = "none"
    params: Dict[str, Any] = {}


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None  # 为空则新建会话


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    action: Optional[ActionData] = None


class ChatMessageItem(BaseModel):
    id: int
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    action_data: Optional[ActionData] = None
    created_at: str


class ChatSessionItem(BaseModel):
    id: str
    title: Optional[str] = None
    created_at: str
    updated_at: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: List[ChatMessageItem]
    total_count: int


class ChatSessionListResponse(BaseModel):
    sessions: List[ChatSessionItem]
    total_count: int
