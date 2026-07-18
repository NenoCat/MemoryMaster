import asyncio
from typing import Optional
import httpx
from .config import get_settings

settings = get_settings()


class TTSClient:
    """语音合成客户端 - 使用 SiliconFlow CosyVoice API"""

    _instance: Optional["TTSClient"] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not TTSClient._initialized:
            self.api_key = settings.TTS_API_KEY
            self.base_url = settings.TTS_BASE_URL
            self.model = settings.TTS_MODEL
            TTSClient._initialized = True

    def is_configured(self) -> bool:
        """检查 TTS 是否已配置"""
        return bool(self.api_key and self.base_url and self.model)

    async def synthesize(self, text: str, voice: str = "中文女") -> bytes:
        """
        将文本合成为语音

        Args:
            text: 要合成的文本
            voice: 语音类型 (中文女/中文男/英文女/英文男/日语男/粤语女/韩语女)

        Returns:
            音频文件的字节数据 (wav格式)
        """
        if not self.is_configured():
            raise RuntimeError("TTS 未配置，请检查 .env 中的 TTS_API_KEY、TTS_BASE_URL 和 TTS_MODEL")

        voice_map = {
            "中文女": "anna",
            "中文男": "alex",
            "英文女": "anna",
            "英文男": "alex",
            "日语男": "alex",
            "粤语女": "anna",
            "韩语女": "anna",
        }
        
        mapped_voice = voice_map.get(voice, "anna")
        full_voice = f"{self.model}:{mapped_voice}"

        url = f"{self.base_url}/audio/speech"

        async with httpx.AsyncClient(timeout=60.0) as client:
            data = {
                "model": self.model,
                "input": text,
                "voice": full_voice,
                "response_format": "wav",
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }

            response = await client.post(url, json=data, headers=headers)
            response.raise_for_status()
            return response.content


tts_client = TTSClient()
