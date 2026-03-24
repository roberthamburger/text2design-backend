"""PDF生成核心服务

协调字体管理、图像处理、布局引擎等组件，生成符合专业印刷标准的PDF文件。
"""

import os
import io
import tempfile
from datetime import datetime
from typing import Dict, List, Optional
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image, Spacer, PageBreak
from reportlab.platypus.flowables import BalancedColumns
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

from .font_manager import FontManager
from .image_processor import ImageProcessor
from .layout_engine import LayoutEngine, LayoutElement
from constants.pdf_config import (
    get_pdf_spec, PDF_METADATA, PDF_SETTINGS, EXPORT_CONFIG,
    calculate_safe_area
)


class PDFService:
    """PDF生成服务

    主要的PDF生成协调器，整合所有子服务来创建专业级PDF。
    """

    def __init__(self):
        self.font_manager = FontManager()
        self.image_processor = ImageProcessor()
        self.layout_engine = LayoutEngine()
        self.pdf_spec = get_pdf_spec()
        self.safe_area = calculate_safe_area()

    def generate_storybook_pdf(self, storybook_data: Dict) -> io.BytesIO:
        """生成绘本PDF

        Args:
            storybook_data: 绘本数据，包含pages列表等

        Returns:
            PDF文件的BytesIO对象
        """
        # 创建PDF缓冲区
        buffer = io.BytesIO()

        try:
            # 创建PDF文档
            doc = self._create_pdf_document(buffer, storybook_data)

            # 生成页面内容
            story_elements = self._build_story_elements(storybook_data)

            # 构建PDF
            doc.build(story_elements)

            # 重置缓冲区位置
            buffer.seek(0)
            return buffer

        except Exception as e:
            print(f"PDF生成失败: {str(e)}")
            buffer.close()
            raise

    def _create_pdf_document(self, buffer: io.BytesIO, storybook_data: Dict) -> SimpleDocTemplate:
        """创建PDF文档对象

        Args:
            buffer: 输出缓冲区
            storybook_data: 绘本数据

        Returns:
            SimpleDocTemplate对象
        """
        # 获取页面规格
        page_size = self.pdf_spec["page_size"]

        # 创建文档
        doc = SimpleDocTemplate(
            buffer,
            pagesize=page_size,
            rightMargin=self.pdf_spec["safe_margin"],
            leftMargin=self.pdf_spec["safe_margin"],
            topMargin=self.pdf_spec["safe_margin"],
            bottomMargin=self.pdf_spec["safe_margin"],
            title="Storybook",  # 使用英文标题避免编码问题
            author="StoryGift AI",
            subject="Custom Storybook",
            creator="Text2Design Platform",
            keywords="AI, storybook, personalized"
        )

        return doc

    def _build_story_elements(self, storybook_data: Dict) -> List:
        """构建故事元素

        Args:
            storybook_data: 绘本数据

        Returns:
            ReportLab元素列表
        """
        story_elements = []
        pages = storybook_data.get("pages", [])

        for i, page_data in enumerate(pages):
            # 为每个页面创建内容
            page_elements = self._create_page_content(page_data, i == 0)
            story_elements.extend(page_elements)

            # 除了最后一页，都添加分页符
            if i < len(pages) - 1:
                story_elements.append(PageBreak())

        return story_elements

    def _create_page_content(self, page_data: Dict, is_first_page: bool = False) -> List:
        """创建单个页面内容

        Args:
            page_data: 页面数据
            is_first_page: 是否为第一页

        Returns:
            页面元素列表
        """
        elements = []
        page_type = page_data.get("page_type", "content")

        # 获取页面布局
        layout_elements = self.layout_engine.create_page_layout(page_data, page_type)

        # 处理标题
        title = page_data.get("title", "")
        if title:
            title_style = self.font_manager.get_text_style("title")
            title_para = Paragraph(title, title_style)
            elements.append(title_para)
            elements.append(Spacer(1, 12))

        # 处理图像（如果有）
        illustration_url = page_data.get("illustration_url")
        if illustration_url:
            image_element = self._process_page_image(illustration_url, page_type)
            if image_element:
                elements.append(image_element)
                elements.append(Spacer(1, 12))

        # 处理正文内容
        content = page_data.get("content", "")
        if content:
            content_style = self.font_manager.get_text_style("content")
            # 暂时不使用文本换行，直接创建段落
            content_para = Paragraph(content, content_style)
            elements.append(content_para)

        return elements

    def _process_page_image(self, image_url: str, page_type: str) -> Optional[Image]:
        """处理页面图像

        Args:
            image_url: 图像URL
            page_type: 页面类型

        Returns:
            ReportLab Image对象，失败返回None
        """
        try:
            # 处理图像URL（去除前缀，转换为本地路径）
            if image_url.startswith('/uploads/'):
                # 本地文件路径
                local_path = os.path.join(
                    os.getcwd(),  # 当前工作目录
                    image_url.lstrip('/')  # 移除开头的斜杠
                )
            else:
                local_path = image_url

            # 使用图像处理器加载和处理图像
            image_reader = self.image_processor.process_storybook_image(local_path, page_type)
            if not image_reader:
                return None

            # 计算图像尺寸
            content_width = self.safe_area["width"]

            if page_type == "cover":
                img_width = content_width * 0.6
                img_height = content_width * 0.5
            elif page_type == "ending":
                img_width = content_width * 0.5
                img_height = content_width * 0.4
            else:  # content
                img_width = content_width * 0.4
                img_height = content_width * 0.35

            # 创建ReportLab Image对象
            return Image(image_reader, width=img_width, height=img_height)

        except Exception as e:
            print(f"处理图像失败 {image_url}: {str(e)}")
            return None

    def export_to_file(self, storybook_data: Dict, output_path: str) -> bool:
        """导出PDF到文件

        Args:
            storybook_data: 绘本数据
            output_path: 输出文件路径

        Returns:
            是否成功
        """
        try:
            pdf_buffer = self.generate_storybook_pdf(storybook_data)

            with open(output_path, 'wb') as f:
                f.write(pdf_buffer.getvalue())

            pdf_buffer.close()
            return True

        except Exception as e:
            print(f"导出PDF文件失败: {str(e)}")
            return False

    def generate_filename(self, recipient_name: str) -> str:
        """生成PDF文件名

        Args:
            recipient_name: 收礼人姓名

        Returns:
            文件名
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        template = EXPORT_CONFIG["filename_template"]

        filename = template.format(
            recipient_name=recipient_name,
            timestamp=timestamp
        )

        # 清理文件名中的特殊字符
        filename = "".join(c for c in filename if c.isalnum() or c in "._-")

        return filename

    def get_response_headers(self, filename: str) -> Dict[str, str]:
        """获取HTTP响应头

        Args:
            filename: 文件名

        Returns:
            响应头字典
        """
        headers = EXPORT_CONFIG["response_headers"].copy()
        headers["Content-Disposition"] = headers["Content-Disposition"].format(filename=filename)
        return headers

    def validate_storybook_data(self, storybook_data: Dict) -> List[str]:
        """验证绘本数据

        Args:
            storybook_data: 绘本数据

        Returns:
            验证错误列表，空列表表示验证通过
        """
        errors = []

        # 检查必需字段
        if not storybook_data.get("pages"):
            errors.append("缺少页面数据")

        if not storybook_data.get("recipient_name"):
            errors.append("缺少收礼人姓名")

        # 检查页面数据
        pages = storybook_data.get("pages", [])
        for i, page in enumerate(pages):
            if not page.get("title") and not page.get("content"):
                errors.append(f"第{i+1}页缺少标题和内容")

        return errors

    def get_pdf_info(self, storybook_data: Dict) -> Dict:
        """获取PDF信息

        Args:
            storybook_data: 绘本数据

        Returns:
            PDF信息字典
        """
        pages = storybook_data.get("pages", [])

        return {
            "total_pages": len(pages),
            "page_size": f"{self.pdf_spec['page_size'][0]/inch:.1f}\" x {self.pdf_spec['page_size'][1]/inch:.1f}\"",
            "dpi": self.pdf_spec["dpi"],
            "color_mode": self.pdf_spec["color_mode"],
            "safe_area": {
                "width": f"{self.safe_area['width']/inch:.1f}\"",
                "height": f"{self.safe_area['height']/inch:.1f}\"",
                "margin": f"{self.pdf_spec['safe_margin']/inch:.2f}\"",
            },
            "font_info": self.font_manager.get_font_info(),
            "estimated_file_size": f"{len(pages) * 0.5:.1f}MB",  # 粗略估计
        }

    def create_test_pdf(self) -> io.BytesIO:
        """创建测试PDF

        用于验证PDF生成功能是否正常工作。

        Returns:
            测试PDF的BytesIO对象
        """
        test_data = {
            "recipient_name": "Test User",
            "pages": [
                {
                    "page_number": 1,
                    "page_type": "cover",
                    "title": "My Story Book",
                    "content": "This is a test PDF to verify PDF generation functionality.",
                    "illustration_url": None
                },
                {
                    "page_number": 2,
                    "page_type": "content",
                    "title": "Chapter One",
                    "content": "Once upon a time, there was a mountain. On the mountain there was a temple.",
                    "illustration_url": None
                },
                {
                    "page_number": 3,
                    "page_type": "ending",
                    "title": "The End",
                    "content": "The story is finished. Hope you enjoyed this story. This is a test of PDF generation.",
                    "illustration_url": None
                }
            ]
        }

        return self.generate_storybook_pdf(test_data)