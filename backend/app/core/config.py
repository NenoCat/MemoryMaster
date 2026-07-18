from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    APP_NAME: str = "MemoryMaster API"
    DEBUG: bool = True

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite:///./memory_master.db"

    # Chroma (Vector DB)
    CHROMA_PERSIST_DIR: str = "./chroma_db"

    # LLM Provider (SiliconFlow)
    LLM_API_KEY: str = os.getenv("LLM_API_KEY")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL")
    LLM_MODEL: str = os.getenv("LLM_MODEL")

    # Speech Recognition (SiliconFlow SenseVoiceSmall)
    STT_API_KEY: str = os.getenv("LLM_API_KEY")
    STT_BASE_URL: str = os.getenv("LLM_BASE_URL")
    STT_MODEL: str = os.getenv("STT_MODEL")

    # OCR
    OCR_API_KEY: str = os.getenv("LLM_API_KEY")
    OCR_BASE_URL: str = os.getenv("LLM_BASE_URL")
    OCR_MODEL: str = os.getenv("OCR_MODEL")

    # Embedding
    EMBEDDING_API_KEY: str = os.getenv("LLM_API_KEY")
    EMBEDDING_BASE_URL: str = os.getenv("LLM_BASE_URL")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL")

    # Text-to-Speech (SiliconFlow CosyVoice2-0.5B)
    TTS_API_KEY: str = os.getenv("LLM_API_KEY")
    TTS_BASE_URL: str = os.getenv("LLM_BASE_URL")
    TTS_MODEL: str = os.getenv("TTS_MODEL")

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
