"""常量配置 - 与前端 config.js 保持一致"""
from enum import Enum
from typing import List


class ProductType(str, Enum):
    """产品类型枚举"""
    STORYBOOK = "storybook"
    MEMORY_CARDS = "memory_cards"


class StyleType(str, Enum):
    """风格类型枚举"""
    WARM = "warm"
    ROMANTIC = "romantic"
    RETRO = "retro"
    FRESH = "fresh"


# 产品配置
PRODUCTS = [
    {
        "id": ProductType.STORYBOOK,
        "title": "故事绘本",
        "subtitle": "Story Book",
        "description": "将你们的故事编织成一本精美的绘本，每一页都承载着独特的记忆与情感。",
        "features": [
            "AI智能创作专属故事",
            "精美手绘风格插画",
            "高品质印刷装订"
        ],
        "pages": "约20-30页",
        "price": 299,
        "enabled": True
    },
    {
        "id": ProductType.MEMORY_CARDS,
        "title": "记忆扑克",
        "subtitle": "Memory Cards",
        "description": "54张扑克牌，每一张都是一个专属记忆，在游戏中重温你们的故事。",
        "features": [
            "54张定制卡牌",
            "配套精美铁盒",
            "附赠游戏玩法说明"
        ],
        "pages": "54张卡牌",
        "price": 199,
        "enabled": True
    }
]

# 关系选项
RELATIONSHIPS: List[str] = [
    "恋人", "夫妻", "父母", "子女", "朋友", "闺蜜", "同事", "老师"
]

# 场合选项
OCCASIONS: List[str] = [
    "生日", "纪念日", "情人节", "母亲节", "父亲节", "毕业季", "感谢", "道歉"
]

# 风格配置
STYLES = [
    {"id": StyleType.WARM, "name": "温暖治愈", "color": "from-amber-100 to-orange-100"},
    {"id": StyleType.ROMANTIC, "name": "浪漫唯美", "color": "from-rose-100 to-pink-100"},
    {"id": StyleType.RETRO, "name": "复古怀旧", "color": "from-stone-200 to-amber-100"},
    {"id": StyleType.FRESH, "name": "清新自然", "color": "from-green-100 to-teal-100"}
]

# 风格到提示词的映射
STYLE_PROMPTS = {
    StyleType.WARM: "温暖治愈的风格，色调柔和，给人以温馨舒适的感觉",
    StyleType.ROMANTIC: "浪漫唯美的风格，色调偏粉紫，充满诗意和浪漫气息",
    StyleType.RETRO: "复古怀旧的风格，色调偏棕黄，有时光沉淀的韵味",
    StyleType.FRESH: "清新自然的风格，色调偏绿蓝，给人以活力清爽的感觉"
}
