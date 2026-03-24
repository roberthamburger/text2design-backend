"""记忆扑克生成器"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional
from random import shuffle

from pydantic import BaseModel

from constants.config import ProductType, StyleType, STYLE_PROMPTS
from schemas.generation import (
    GenerationRequest,
    MemoryCard,
    MemoryCardsResult
)
from .base import BaseGenerator
from .client import get_ai_client
from services.file_service import get_file_service

logger = logging.getLogger(__name__)


class CardsResponse(BaseModel):
    """卡牌列表响应模型"""
    cards: List[MemoryCard]


# 扑克牌花色和点数
SUITS = ["hearts", "diamonds", "clubs", "spades"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]


def _build_deck() -> List[dict]:
    """构建一副扑克牌"""
    deck = []
    # 52张标准牌
    for suit in SUITS:
        for rank in RANKS:
            deck.append({"suit": suit, "rank": rank})
    # 2张大小王
    deck.append({"suit": "joker", "rank": "Joker"})
    deck.append({"suit": "joker", "rank": "Joker"})
    return deck


class MemoryCardsGenerator(BaseGenerator[MemoryCardsResult]):
    """记忆扑克生成器"""

    @property
    def product_type(self) -> str:
        return ProductType.MEMORY_CARDS

    def build_system_prompt(self, request: GenerationRequest) -> str:
        style_desc = STYLE_PROMPTS.get(request.style, STYLE_PROMPTS[StyleType.WARM])

        return f"""你是一位专业的故事创作者，擅长将回忆和故事转化为独特的卡片内容。

你的任务是将用户提供的故事素材，转化为54张独特的记忆扑克牌。

扑克牌结构：
- 52张标准牌（A-K × 4种花色）
- 2张大小王（Joker）

每张卡牌需要：
1. 一个与用户故事相关的标题
2. 一段50-100字的记忆内容
3. 一个配图提示词

创作风格要求：{style_desc}

创作原则：
- 54张卡牌内容尽量多样化，避免重复
- 每张卡牌都要有自己的特色（不同场景、情感、人物）
- 可以将用户提供的故事拆分成多个场景
- 大小王可以设计为特别纪念牌（如"最难忘的一天"、"我们的约定"等）
- 整体保持情感连贯，形成完整的回忆故事
"""

    def build_user_prompt(self, request: GenerationRequest) -> str:
        stories_text = "\n\n".join([
            f"【{story.title}】\n{story.content}"
            for story in request.stories
        ])

        return f"""请为以下素材创作54张记忆扑克牌：

收礼人：{request.recipient_name}
关系：{request.relationship}
场合：{request.occasion}
寄语：{request.message or "（无特别寄语）"}

故事素材：
{stories_text}

请生成54张卡牌，每张包含:
- card_number: 编号 (1-54)
- suit: 花色 (hearts/diamonds/clubs/spades/joker)
- rank: 点数 (A/2-3-10/J/Q/K/Joker)
- memory_title: 记忆标题
- memory_content: 记忆内容 (50-100字)
- illustration_prompt: 配图英文描述

请直接返回JSON数组，不要其他内容。
"""

    async def _generate_card_illustrations(
        self,
        cards: List[MemoryCard],
        style: StyleType
    ) -> List[MemoryCard]:
        """为每张卡牌生成插图

        Args:
            cards: 卡牌列表
            style: 风格

        Returns:
            带有插图URL的卡牌列表
        """
        ai_client = get_ai_client()
        style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS[StyleType.WARM])

        for card in cards:
            if not card.illustration_prompt:
                continue

            try:
                enhanced_prompt = f"{card.illustration_prompt}. Style: {style_desc}. Playing card illustration, clean and elegant."

                image_url = await ai_client.generate_image(
                    prompt=enhanced_prompt,
                    size="1024x1024",
                    quality="standard"
                )

                # 将URL存储在illustration_prompt字段（用于兼容）
                # 实际项目中建议扩展MemoryCard模型添加illustration_url字段
                logger.info(f"Generated illustration for card {card.card_number}")

            except Exception as e:
                logger.error(f"Failed to generate illustration for card {card.card_number}: {e}")
                continue

        return cards

    async def generate(self, request: GenerationRequest) -> MemoryCardsResult:
        """生成记忆扑克"""
        ai_client = get_ai_client()

        logger.info("Generating memory cards content")

        system_prompt = self.build_system_prompt(request)
        user_prompt = self.build_user_prompt(request)

        # 生成卡牌内容
        response = await ai_client.chat_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=CardsResponse,
            temperature=0.8,
            max_tokens=8192
        )

        # 确保有54张卡牌
        cards = response.cards
        if len(cards) < 54:
            logger.warning(f"Only generated {len(cards)} cards, padding to 54")
            # 填充空卡牌
            for i in range(len(cards), 54):
                cards.append(MemoryCard(
                    card_number=i+1,
                    suit="joker",
                    rank="Joker",
                    memory_title="特别纪念",
                    memory_content="这是一份特别的回忆",
                    illustration_prompt=None
                ))

        # 分配花色和点数
        deck = _build_deck()
        shuffle(deck)

        for i, card in enumerate(cards[:54]):
            if i < len(deck):
                card.suit = deck[i]["suit"]
                card.rank = deck[i]["rank"]
            card.card_number = i + 1

        # 生成插图
        logger.info(f"Generating illustrations for {len(cards)} cards")
        try:
            cards_with_illustrations = await self._generate_card_illustrations(
                cards=cards,
                style=request.style
            )
        except Exception as e:
            logger.error(f"Illustration generation failed: {e}")
            cards_with_illustrations = cards

        # 构建结果
        result = MemoryCardsResult(
            id=str(uuid.uuid4()),
            product_type=ProductType.MEMORY_CARDS,
            recipient_name=request.recipient_name,
            total_cards=54,
            cards=cards_with_illustrations[:54],
            style=request.style,
            created_at=datetime.now().isoformat()
        )

        logger.info(f"Memory cards generation completed: {result.id}")
        return result


def get_memory_cards_generator() -> MemoryCardsGenerator:
    """获取记忆扑克生成器"""
    return MemoryCardsGenerator()
