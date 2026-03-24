"""内容生成相关的 Schema"""
from pydantic import BaseModel, Field
from typing import List, Optional
from constants.config import ProductType, StyleType


class StoryInput(BaseModel):
    """单个故事输入"""
    title: str = Field(..., description="故事标题")
    content: str = Field(..., description="故事内容描述")
    image_ids: List[str] = Field(default=[], description="关联的图片ID列表")


class GenerationRequest(BaseModel):
    """生成请求"""
    product_type: ProductType = Field(..., description="产品类型")
    recipient_name: str = Field(..., description="收礼人名字")
    relationship: str = Field(..., description="与收礼人的关系")
    occasion: str = Field(..., description="送礼场合")
    stories: List[StoryInput] = Field(..., min_length=1, description="故事列表")
    style: StyleType = Field(default=StyleType.WARM, description="风格")
    message: Optional[str] = Field(default="", description="寄语/祝福语")


class BookPage(BaseModel):
    """绘本页面"""
    page_number: int = Field(..., description="页码")
    page_type: str = Field(..., description="页面类型: cover/content/ending")
    title: str = Field(..., description="页面标题")
    content: str = Field(..., description="页面内容")
    illustration_prompt: Optional[str] = Field(None, description="插画生成提示词")
    illustration_url: Optional[str] = Field(None, description="插画图片URL")
    background_style: str = Field(default="from-white to-stone-50", description="背景样式")


class StorybookResult(BaseModel):
    """故事绘本生成结果"""
    id: str = Field(..., description="生成结果ID")
    product_type: ProductType = ProductType.STORYBOOK
    recipient_name: str
    total_pages: int
    pages: List[BookPage]
    style: StyleType
    created_at: str


class MemoryCard(BaseModel):
    """记忆扑克卡牌"""
    card_number: int = Field(..., description="卡牌编号 1-54")
    suit: str = Field(..., description="花色: hearts/diamonds/clubs/spades/joker")
    rank: str = Field(..., description="点数: A/2-10/J/Q/K/Joker")
    memory_title: str = Field(..., description="记忆标题")
    memory_content: str = Field(..., description="记忆内容")
    illustration_prompt: Optional[str] = Field(None, description="插画生成提示词")


class MemoryCardsResult(BaseModel):
    """记忆扑克生成结果"""
    id: str = Field(..., description="生成结果ID")
    product_type: ProductType = ProductType.MEMORY_CARDS
    recipient_name: str
    total_cards: int = 54
    cards: List[MemoryCard]
    style: StyleType
    created_at: str


class GenerationResponse(BaseModel):
    """通用生成响应"""
    success: bool
    message: str
    data: Optional[StorybookResult | MemoryCardsResult] = None