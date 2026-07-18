from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """处理输入数据并返回结果"""
        pass
    
    def __str__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name})"
