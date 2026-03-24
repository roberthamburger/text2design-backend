"""OpenAI 客户端封装"""
import json
import base64
import uuid
import aiohttp
from pathlib import Path
from typing import Optional, Type, TypeVar
from openai import AsyncOpenAI
from pydantic import BaseModel

from config import get_settings

T = TypeVar("T", bound=BaseModel)


class AIClient:
    """AI 客户端（支持多个 API 端点）"""

    _instance: Optional["AIClient"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        settings = get_settings()

        # 文字生成客户端（可以是 Poe 或其他端点）
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url
        )
        self.model = settings.openai_model

        # 图片生成客户端（支持 Poe 或 OpenAI）
        image_key = settings.image_api_key or settings.openai_api_key
        self.image_client = AsyncOpenAI(
            api_key=image_key,
            base_url=settings.image_base_url
        )
        self.image_model = settings.image_model
        self.image_provider = settings.image_provider

        self._initialized = True

    async def chat(
            self,
            system_prompt: str,
            user_prompt: str,
            temperature: float = 0.7,
            max_tokens: int = 4096
    ) -> str:
        """基础聊天接口"""
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    async def chat_json(
            self,
            system_prompt: str,
            user_prompt: str,
            response_model: Type[T],
            temperature: float = 0.7,
            max_tokens: int = 4096
    ) -> T:
        """返回 JSON 格式的聊天接口"""
        json_instruction = f"""
请以JSON格式返回结果，格式要求：
{response_model.model_json_schema()}

只返回JSON，不要有其他内容。
"""
        full_system_prompt = f"{system_prompt}\n\n{json_instruction}"

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": full_system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        data = json.loads(content)
        return response_model.model_validate(data)

    async def analyze_image(
            self,
            image_path: str,
            prompt: str,
            max_tokens: int = 500
    ) -> str:
        """使用 Vision API 分析图片

        Args:
            image_path: 图片文件路径
            prompt: 分析提示词
            max_tokens: 最大返回token数

        Returns:
            图片分析结果文本
        """
        # 读取并编码图片
        image_data = Path(image_path).read_bytes()
        base64_image = base64.b64encode(image_data).decode('utf-8')

        # 确定图片类型
        suffix = Path(image_path).suffix.lower()
        mime_type = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp'
        }.get(suffix, 'image/jpeg')

        # 调用 Vision API
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=max_tokens
        )

        return response.choices[0].message.content

    async def _download_image(self, url: str) -> str:
        """下载图片到本地并返回本地URL

        Args:
            url: 远程图片URL

        Returns:
            本地图片URL路径
        """
        import logging
        logger = logging.getLogger(__name__)
        settings = get_settings()

        try:
            # 生成唯一文件名
            file_id = str(uuid.uuid4())

            # 从URL推断文件扩展名，默认使用.png
            import re
            ext_match = re.search(r'\.(jpg|jpeg|png|webp|gif)(?:\?|$)', url.lower())
            ext = ext_match.group(1) if ext_match else 'png'

            filename = f"{file_id}.{ext}"

            # 确保目录存在
            upload_dir = Path(settings.upload_dir) / "generated"
            upload_dir.mkdir(parents=True, exist_ok=True)

            file_path = upload_dir / filename

            # 下载图片
            logger.info(f"Downloading image from: {url}")
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as response:
                    if response.status == 200:
                        content = await response.read()

                        # 保存到本地
                        with open(file_path, 'wb') as f:
                            f.write(content)

                        # 返回本地URL路径
                        local_url = f"/uploads/generated/{filename}"
                        logger.info(f"Image saved successfully: {local_url} ({len(content)} bytes)")
                        return local_url
                    else:
                        logger.error(f"Failed to download image: HTTP {response.status}")
                        raise Exception(f"HTTP {response.status}")

        except Exception as e:
            logger.error(f"Error downloading image: {e}")
            # 下载失败时返回原URL
            return url

    async def generate_image(
            self,
            prompt: str,
            size: Optional[str] = None,
            quality: Optional[str] = None
    ) -> str:
        """生成图片（支持 Poe 或 OpenAI），并下载到本地

        Args:
            prompt: 图片生成提示词
            size: 图片尺寸（仅OpenAI使用）
            quality: 图片质量（仅OpenAI使用）

        Returns:
            本地图片URL路径
        """
        import logging
        logger = logging.getLogger(__name__)

        if self.image_provider == "poe":
            # 使用 Poe 的图片生成模型（通过 chat 接口）
            response = await self.image_client.chat.completions.create(
                model=self.image_model,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Poe 图片模型返回的内容中包含图片URL
            content = response.choices[0].message.content
            logger.info(f"Poe image response: {content[:200]}...")

            # 尝试从响应中提取URL
            import re

            # 尝试多种URL模式
            patterns = [
                r'!\[.*?\]\((https?://[^\s\)]+)\)',  # Markdown图片格式 ![](url)
                r'\[.*?\]\((https?://[^\s\)]+)\)',    # Markdown链接格式 [](url)
                r'https?://[^\s\)\]]+\.(?:jpg|jpeg|png|webp|gif)',  # 直接URL
                r'https?://[^\s\)\]]+',  # 任何http链接
            ]

            remote_url = None
            for pattern in patterns:
                url_match = re.search(pattern, content)
                if url_match:
                    remote_url = url_match.group(1) if url_match.groups() else url_match.group(0)
                    remote_url = remote_url.strip()
                    logger.info(f"Extracted remote image URL: {remote_url}")
                    break

            if not remote_url:
                logger.warning(f"No URL found in Poe response. Content: {content}")
                raise Exception("No image URL found in Poe response")

            # 下载图片到本地
            local_url = await self._download_image(remote_url)
            return local_url

        else:
            # 使用 OpenAI DALL-E
            response = await self.image_client.images.generate(
                model=self.image_model,
                prompt=prompt,
                size=size or "1024x1024",
                quality=quality or "standard",
                n=1
            )
            remote_url = response.data[0].url

            # 下载图片到本地
            local_url = await self._download_image(remote_url)
            return local_url


def get_ai_client() -> AIClient:
    """获取AI客户端实例"""
    return AIClient()