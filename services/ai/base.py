"""AI生成器基类"""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from schemas.generation import GenerationRequest

T = TypeVar("T")


class BaseGenerator(ABC, Generic[T]):
    """内容生成器抽象基类"""

    @property
    @abstractmethod
    def product_type(self) -> str:
        """产品类型"""
        pass

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> T:
        """生成内容"""
        pass

    @abstractmethod
    def build_system_prompt(self, request: GenerationRequest) -> str:
        """构建系统提示词"""
        pass

    @abstractmethod
    def build_user_prompt(self, request: GenerationRequest) -> str:
        """构建用户提示词"""
        pass