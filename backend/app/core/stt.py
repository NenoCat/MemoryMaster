import os
import asyncio
from typing import Optional
import httpx
from .config import get_settings

settings = get_settings()


class STTClient:
    """语音识别客户端 - 使用 SiliconFlow SenseVoice API (OpenAI 兼容格式)"""

    _instance: Optional["STTClient"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        self.api_key = settings.STT_API_KEY or settings.LLM_API_KEY
        self.base_url = settings.STT_BASE_URL or settings.LLM_BASE_URL
        self.model = settings.STT_MODEL
        self._initialized = bool(self.api_key and self.base_url)

    def is_configured(self) -> bool:
        """检查 STT 是否已配置"""
        return self._initialized

    def _read_file(self, path: str) -> bytes:
        """同步读取文件（用于 asyncio.to_thread 包装）"""
        with open(path, "rb") as f:
            return f.read()

    async def transcribe(self, audio_file_path: str) -> str:
        """
        将音频文件转录为文本

        Args:
            audio_file_path: 音频文件路径

        Returns:
            识别出的文本
        """
        if not self.is_configured():
            raise RuntimeError("STT 未配置，请检查 .env 中的 STT_API_KEY 和 STT_BASE_URL")

        url = f"{self.base_url}/audio/transcriptions"

        async with httpx.AsyncClient(timeout=60.0) as client:
            # 使用 asyncio.to_thread 避免同步文件 I/O 阻塞事件循环
            file_content = await asyncio.to_thread(self._read_file, audio_file_path)
            files = {
                "file": (os.path.basename(audio_file_path), file_content, "audio/wav"),
            }
            data = {
                "model": self.model,
                "language": "zh",
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }

            response = await client.post(url, files=files, data=data, headers=headers)
            response.raise_for_status()
            result = response.json()
            return result.get("text", "").strip()

    async def transcribe_bytes(self, audio_bytes: bytes, filename: str = "audio.wav") -> str:
        """
        将音频字节流转录为文本

        Args:
            audio_bytes: 音频文件字节
            filename: 文件名（用于推断格式）

        Returns:
            识别出的文本
        """
        if not self.is_configured():
            raise RuntimeError("STT 未配置，请检查 .env 中的 STT_API_KEY 和 STT_BASE_URL")

        url = f"{self.base_url}/audio/transcriptions"

        # 根据文件扩展名确定 MIME 类型
        ext = filename.lower().split('.')[-1] if '.' in filename else 'wav'
        mime_map = {
            'wav': 'audio/wav',
            'mp3': 'audio/mpeg',
            'webm': 'audio/webm',
            'ogg': 'audio/ogg',
            'm4a': 'audio/mp4',
            'mp4': 'audio/mp4',
            'flac': 'audio/flac',
        }
        mime_type = mime_map.get(ext, 'audio/wav')

        async with httpx.AsyncClient(timeout=60.0) as client:
            files = {
                "file": (filename, audio_bytes, mime_type),
            }
            data = {
                "model": self.model,
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }

            response = await client.post(url, files=files, data=data, headers=headers)
            response.raise_for_status()
            result = response.json()
            return result.get("text", "").strip()


# 全局 STT 客户端实例
stt_client = STTClient()
