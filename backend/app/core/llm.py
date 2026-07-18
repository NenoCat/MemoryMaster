import os
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from .config import get_settings

settings = get_settings()


class LLMClient:
    """LLM 客户端封装 - 使用 SiliconFlow API"""

    _instance: Optional["LLMClient"] = None
    _llm: Optional[ChatOpenAI] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _init_llm(self):
        """初始化 LLM 客户端"""
        if self._initialized:
            return

        api_key = settings.LLM_API_KEY
        base_url = settings.LLM_BASE_URL
        model = settings.LLM_MODEL

        if api_key and base_url:
            self._llm = ChatOpenAI(
                model=model,
                temperature=0.7,
                api_key=api_key,
                base_url=base_url
            )
            self._initialized = True
        else:
            print("警告: LLM API Key 或 Base URL 未配置，请检查 .env 文件")
            self._initialized = False

    @property
    def llm(self) -> ChatOpenAI:
        """获取 LLM 实例"""
        self._init_llm()
        if self._llm is None:
            raise RuntimeError("LLM 未正确初始化，请检查 API Key 和 Base URL 配置")
        return self._llm

    def is_configured(self) -> bool:
        """检查 LLM 是否已配置"""
        self._init_llm()
        return self._initialized and self._llm is not None

    async def chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: Optional[float] = None
    ) -> str:
        """
        单轮对话

        Args:
            system_prompt: 系统提示词
            user_message: 用户消息
            temperature: 温度参数（可选）

        Returns:
            AI 回复内容
        """
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]

        if temperature is not None:
            response = await self.llm.ainvoke(
                messages,
                temperature=temperature
            )
        else:
            response = await self.llm.ainvoke(messages)

        return response.content

    async def chat_with_history(
        self,
        system_prompt: str,
        messages_history: list,
        user_message: str
    ) -> str:
        """
        带历史记录的多轮对话

        Args:
            system_prompt: 系统提示词
            messages_history: 历史消息列表，格式为 [("user", "msg"), ("ai", "msg")]
            user_message: 当前用户消息

        Returns:
            AI 回复内容
        """
        messages = [SystemMessage(content=system_prompt)]

        for role, content in messages_history:
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "ai":
                messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=user_message))

        response = await self.llm.ainvoke(messages)
        return response.content


# 全局 LLM 客户端实例
llm_client = LLMClient()
