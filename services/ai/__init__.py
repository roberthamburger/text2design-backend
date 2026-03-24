"""AI服务模块"""
from .client import AIClient, get_ai_client
from .base import BaseGenerator
from .storybook import StorybookGenerator, get_storybook_generator
from .memory_cards import MemoryCardsGenerator, get_memory_cards_generator

# 生成器注册表 - 便于扩展
GENERATORS = {
    "storybook": get_storybook_generator,
    "memory_cards": get_memory_cards_generator,
}


def get_generator(product_type: str) -> BaseGenerator:
    """根据产品类型获取对应的生成器"""
    generator_factory = GENERATORS.get(product_type)
    if not generator_factory:
        raise ValueError(f"Unknown product type: {product_type}")
    return generator_factory()


__all__ = [
    "AIClient",
    "get_ai_client",
    "BaseGenerator",
    "StorybookGenerator",
    "get_storybook_generator",
    "get_generator",
    "GENERATORS"
]