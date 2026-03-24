"""故事绘本生成器"""
import uuid
import logging
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from constants.config import ProductType, StyleType, STYLE_PROMPTS
from schemas.generation import (
    GenerationRequest,
    BookPage,
    StorybookResult
)
from .base import BaseGenerator
from .client import get_ai_client
from services.file_service import get_file_service

logger = logging.getLogger(__name__)


class PagesResponse(BaseModel):
    """页面列表响应模型"""
    pages: List[BookPage]


class StorybookGenerator(BaseGenerator[StorybookResult]):
    """故事绘本生成器"""

    @property
    def product_type(self) -> str:
        return ProductType.STORYBOOK

    def build_system_prompt(self, request: GenerationRequest) -> str:
        style_desc = STYLE_PROMPTS.get(request.style, STYLE_PROMPTS[StyleType.WARM])

        return f"""你是一位专业的故事绘本创作者，擅长将真实的故事和记忆转化为温馨动人的绘本内容。

你的任务是根据用户提供的故事素材，创作一本个性化的故事绘本。

创作风格要求：{style_desc}

绘本结构要求：
1. 封面页（cover）：包含标题和献词/寄语
2. 内容页（content）：根据用户故事创作，每个故事可以扩展为1-3页
3. 结尾页（ending）：温馨的结束语和祝福

创作原则：
- 保留用户故事的核心情感和细节
- 用富有画面感的语言描述场景
- 每页内容适合配图，约50-150字
- 整体保持情感连贯，循序渐进
- 结尾要温馨感人，呼应主题

总页数控制在8-15页左右。
"""

    async def _analyze_reference_images(self, request: GenerationRequest) -> Optional[str]:
        """分析用户上传的参考图片

        Args:
            request: 生成请求

        Returns:
            图片分析结果文本，如果没有图片或分析失败则返回None
        """
        file_service = get_file_service()
        ai_client = get_ai_client()

        image_analyses = []

        for story in request.stories:
            if not story.image_ids:
                continue

            for image_id in story.image_ids:
                try:
                    # 获取图片路径
                    image_path = file_service.get_file_path(image_id, subfolder="stories")
                    if not image_path:
                        logger.warning(f"Image {image_id} not found")
                        continue

                    # 分析图片
                    analysis_prompt = f"""请分析这张照片，描述以下信息：
1. 照片中的人物（外貌特征、表情、服饰）
2. 场景和环境（地点、时间、氛围）
3. 可能的故事背景或情感
4. 适合用于绘本创作的视觉元素

请用简洁的中文描述，突出有助于故事创作的细节。"""

                    analysis = await ai_client.analyze_image(
                        image_path=image_path,
                        prompt=analysis_prompt,
                        max_tokens=500
                    )

                    image_analyses.append(f"【{story.title} - 参考照片】\n{analysis}")

                except Exception as e:
                    logger.error(f"Failed to analyze image {image_id}: {e}")
                    continue

        if not image_analyses:
            return None

        return "\n\n".join(image_analyses)

    def build_user_prompt(
        self,
        request: GenerationRequest,
        image_context: Optional[str] = None
    ) -> str:
        """构建用户提示词

        Args:
            request: 生成请求
            image_context: 图片分析上下文（可选）

        Returns:
            用户提示词
        """
        stories_text = "\n\n".join([
            f"【{story.title}】\n{story.content}"
            for story in request.stories
        ])

        base_prompt = f"""请为以下信息创作一本故事绘本：

收礼人：{request.recipient_name}
关系：{request.relationship}
场合：{request.occasion}
寄语：{request.message or "（无特别寄语）"}

故事素材：
{stories_text}"""

        # 如果有图片分析结果，添加到提示词中
        if image_context:
            base_prompt += f"""

参考照片分析：
{image_context}

请在创作时融入照片中的视觉元素和情感氛围，使绘本更加真实和个性化。"""

        base_prompt += """

请创作完整的绘本内容，包含封面、内容页和结尾页。
每一页都需要提供:
- page_number: 页码（从1开始）
- page_type: 页面类型（cover/content/ending）
- title: 页面标题
- content: 页面正文内容
- illustration_prompt: 为这一页配图的英文描述提示词（详细描述画面内容、风格、色调）
- background_style: Tailwind CSS渐变背景样式（如 from-amber-50 to-rose-50）
"""

        return base_prompt

    async def _generate_illustrations(
        self,
        pages: List[BookPage],
        style: StyleType
    ) -> List[BookPage]:
        """为每页生成插图

        Args:
            pages: 页面列表
            style: 绘本风格

        Returns:
            带有插图URL的页面列表
        """
        ai_client = get_ai_client()
        style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS[StyleType.WARM])

        # 为每页生成插图
        for page in pages:
            if not page.illustration_prompt:
                continue

            try:
                # 增强提示词，添加风格信息
                enhanced_prompt = f"{page.illustration_prompt}. Style: {style_desc}. Children's storybook illustration."

                # 调用 DALL-E 生成图片
                image_url = await ai_client.generate_image(
                    prompt=enhanced_prompt,
                    size="1024x1024",
                    quality="standard"
                )

                # 更新页面的插图URL
                page.illustration_url = image_url
                logger.info(f"Generated illustration for page {page.page_number}")

            except Exception as e:
                logger.error(f"Failed to generate illustration for page {page.page_number}: {e}")
                # 生成失败不影响整体，继续处理下一页
                continue

        return pages

    async def generate(self, request: GenerationRequest) -> StorybookResult:
        """生成故事绘本（三阶段流程）

        阶段1: 分析参考图片（如果有）
        阶段2: 生成绘本文字内容
        阶段3: 为每页生成插图
        """
        ai_client = get_ai_client()

        # 阶段1: 分析参考图片
        logger.info("Phase 1: Analyzing reference images")
        image_context = None
        try:
            image_context = await self._analyze_reference_images(request)
            if image_context:
                logger.info(f"Image analysis completed: {len(image_context)} characters")
        except Exception as e:
            logger.warning(f"Image analysis failed, continuing without it: {e}")

        # 阶段2: 生成绘本文字内容
        logger.info("Phase 2: Generating storybook text content")
        system_prompt = self.build_system_prompt(request)
        user_prompt = self.build_user_prompt(request, image_context=image_context)

        response = await ai_client.chat_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            response_model=PagesResponse,
            temperature=0.8,
            max_tokens=8192
        )

        # 阶段3: 为每页生成插图
        logger.info(f"Phase 3: Generating illustrations for {len(response.pages)} pages")
        try:
            pages_with_illustrations = await self._generate_illustrations(
                pages=response.pages,
                style=request.style
            )
        except Exception as e:
            logger.error(f"Illustration generation failed, using text-only pages: {e}")
            pages_with_illustrations = response.pages

        # 构建结果
        result = StorybookResult(
            id=str(uuid.uuid4()),
            product_type=ProductType.STORYBOOK,
            recipient_name=request.recipient_name,
            total_pages=len(pages_with_illustrations),
            pages=pages_with_illustrations,
            style=request.style,
            created_at=datetime.now().isoformat()
        )

        logger.info(f"Storybook generation completed: {result.id}")
        return result


def get_storybook_generator() -> StorybookGenerator:
    """获取故事绘本生成器"""
    return StorybookGenerator()