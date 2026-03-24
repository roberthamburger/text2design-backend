"""图像处理服务

处理图像缩放、色彩转换、质量优化等功能，确保符合专业印刷要求。
"""

import os
import io
from typing import Tuple, Optional, Union
from urllib.parse import urlparse
from PIL import Image, ImageEnhance, ImageFilter
import requests
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import inch
from constants.pdf_config import PDF_SETTINGS, get_pdf_spec


class ImageProcessor:
    """图像处理器

    负责图像的加载、处理、优化和格式转换。
    """

    def __init__(self):
        self.target_dpi = get_pdf_spec()["dpi"]
        self.settings = PDF_SETTINGS

    def load_image(self, image_source: Union[str, io.BytesIO]) -> Optional[Image.Image]:
        """加载图像

        Args:
            image_source: 图像来源（URL或文件路径或BytesIO对象）

        Returns:
            PIL Image对象，加载失败返回None
        """
        try:
            if isinstance(image_source, io.BytesIO):
                # 直接从BytesIO加载
                return Image.open(image_source)
            elif isinstance(image_source, str):
                if image_source.startswith(('http://', 'https://')):
                    # 从URL加载
                    return self._load_from_url(image_source)
                else:
                    # 从本地文件加载
                    return self._load_from_file(image_source)
        except Exception as e:
            print(f"Failed to load image from {image_source}: {str(e)}")
            return None

    def _load_from_url(self, url: str, timeout: int = 10) -> Optional[Image.Image]:
        """从URL加载图像

        Args:
            url: 图像URL
            timeout: 超时时间（秒）

        Returns:
            PIL Image对象，加载失败返回None
        """
        try:
            response = requests.get(url, timeout=timeout)
            response.raise_for_status()
            return Image.open(io.BytesIO(response.content))
        except Exception as e:
            print(f"Failed to load image from URL {url}: {str(e)}")
            return None

    def _load_from_file(self, file_path: str) -> Optional[Image.Image]:
        """从本地文件加载图像

        Args:
            file_path: 文件路径

        Returns:
            PIL Image对象，加载失败返回None
        """
        try:
            if os.path.exists(file_path):
                return Image.open(file_path)
            else:
                print(f"Image file not found: {file_path}")
                return None
        except Exception as e:
            print(f"Failed to load image from file {file_path}: {str(e)}")
            return None

    def process_for_pdf(self, image: Image.Image, target_size: Tuple[int, int] = None) -> Image.Image:
        """处理图像以适配PDF

        Args:
            image: 原始图像
            target_size: 目标尺寸（宽度，高度），像素为单位

        Returns:
            处理后的图像
        """
        # 转换为RGB模式（PDF需要）
        if image.mode in ('RGBA', 'LA'):
            # 创建白色背景
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'RGBA':
                background.paste(image, mask=image.split()[-1])  # 使用alpha通道作为mask
            else:
                background.paste(image)
            image = background
        elif image.mode != 'RGB':
            image = image.convert('RGB')

        # 确保图像分辨率符合印刷要求
        image = self._ensure_print_quality(image)

        # 调整尺寸
        if target_size:
            image = self._resize_with_aspect_ratio(image, target_size)

        # 优化图像质量
        image = self._enhance_image(image)

        return image

    def _ensure_print_quality(self, image: Image.Image) -> Image.Image:
        """确保图像符合印刷质量要求

        Args:
            image: 原始图像

        Returns:
            质量优化后的图像
        """
        # 获取图像DPI信息
        dpi = image.info.get('dpi', (72, 72))
        current_dpi = min(dpi) if isinstance(dpi, tuple) else dpi

        # 如果分辨率低于目标DPI，进行放大
        if current_dpi < self.target_dpi:
            scale_factor = self.target_dpi / current_dpi
            new_size = (
                int(image.width * scale_factor),
                int(image.height * scale_factor)
            )
            image = image.resize(new_size, Image.Resampling.LANCZOS)

        return image

    def _resize_with_aspect_ratio(self, image: Image.Image, target_size: Tuple[int, int]) -> Image.Image:
        """保持宽高比缩放图像

        Args:
            image: 原始图像
            target_size: 目标尺寸

        Returns:
            缩放后的图像
        """
        target_width, target_height = target_size

        # 计算缩放比例，保持宽高比
        width_ratio = target_width / image.width
        height_ratio = target_height / image.height
        scale_ratio = min(width_ratio, height_ratio)

        # 计算新尺寸
        new_width = int(image.width * scale_ratio)
        new_height = int(image.height * scale_ratio)

        # 缩放图像
        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

    def _enhance_image(self, image: Image.Image) -> Image.Image:
        """增强图像质量

        Args:
            image: 原始图像

        Returns:
            增强后的图像
        """
        # 轻微锐化
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(1.1)

        # 微调对比度
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.05)

        # 微调色彩饱和度
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(1.05)

        return image

    def create_placeholder_image(self, size: Tuple[int, int], text: str = "图像加载中...") -> Image.Image:
        """创建占位符图像

        Args:
            size: 图像尺寸
            text: 占位符文本

        Returns:
            占位符图像
        """
        # 创建灰色背景
        image = Image.new('RGB', size, (240, 240, 240))

        # 这里可以添加文本渲染，但需要额外的字体文件
        # 简化版本只返回灰色背景
        return image

    def image_to_reportlab(self, image: Image.Image) -> ImageReader:
        """将PIL图像转换为ReportLab可用格式

        Args:
            image: PIL图像

        Returns:
            ReportLab ImageReader对象
        """
        # 将图像保存到BytesIO
        img_buffer = io.BytesIO()
        image.save(img_buffer, format='JPEG', quality=self.settings["image_quality"])
        img_buffer.seek(0)

        return ImageReader(img_buffer)

    def calculate_image_size_on_page(self, image: Image.Image,
                                   available_width: float,
                                   available_height: float,
                                   scale_factor: float = 1.0) -> Tuple[float, float]:
        """计算图像在页面上的显示尺寸

        Args:
            image: PIL图像
            available_width: 可用宽度（点）
            available_height: 可用高度（点）
            scale_factor: 缩放因子

        Returns:
            图像在页面上的宽度和高度（点）
        """
        # 获取图像的原始尺寸比例
        aspect_ratio = image.width / image.height

        # 根据可用空间计算合适的尺寸
        if aspect_ratio > available_width / available_height:
            # 图像较宽，以宽度为准
            width = available_width * scale_factor
            height = width / aspect_ratio
        else:
            # 图像较高，以高度为准
            height = available_height * scale_factor
            width = height * aspect_ratio

        return width, height

    def get_image_info(self, image: Image.Image) -> dict:
        """获取图像信息

        Args:
            image: PIL图像

        Returns:
            图像信息字典
        """
        return {
            "format": image.format,
            "mode": image.mode,
            "size": image.size,
            "dpi": image.info.get('dpi', 'Unknown'),
            "has_transparency": image.mode in ('RGBA', 'LA', 'P')
        }

    def process_storybook_image(self, image_url: str, page_type: str) -> Optional[ImageReader]:
        """处理绘本页面图像

        Args:
            image_url: 图像URL
            page_type: 页面类型（cover, content, ending）

        Returns:
            处理后的ReportLab ImageReader对象，失败返回None
        """
        # 加载图像
        image = self.load_image(image_url)
        if not image:
            return None

        # 根据页面类型设置目标尺寸
        spec = get_pdf_spec()
        content_width = spec["content_width"]

        if page_type == "cover":
            target_pixel_size = (int(content_width * 0.8), int(content_width * 0.6))
        elif page_type == "ending":
            target_pixel_size = (int(content_width * 0.7), int(content_width * 0.5))
        else:  # content
            target_pixel_size = (int(content_width * 0.6), int(content_width * 0.4))

        # 处理图像
        processed_image = self.process_for_pdf(image, target_pixel_size)

        # 转换为ReportLab格式
        return self.image_to_reportlab(processed_image)