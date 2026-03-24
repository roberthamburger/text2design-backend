"""页面布局引擎

处理绘本页面的布局、文本定位、图像排版等功能。
"""

from typing import Dict, Tuple, List, Optional
from dataclasses import dataclass
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from constants.pdf_config import LAYOUT_CONFIG, calculate_safe_area, get_pdf_spec


@dataclass
class LayoutElement:
    """布局元素"""
    element_type: str  # 'text' 或 'image'
    x: float
    y: float
    width: float
    height: float
    content: any  # 文本内容或图像对象
    style: Optional[ParagraphStyle] = None


class LayoutEngine:
    """布局引擎

    负责计算和安排绘本页面上各个元素的位置。
    """

    def __init__(self):
        self.pdf_spec = get_pdf_spec()
        self.layout_config = LAYOUT_CONFIG
        self.safe_area = calculate_safe_area()

    def create_page_layout(self, page_data: Dict, page_type: str) -> List[LayoutElement]:
        """创建页面布局

        Args:
            page_data: 页面数据，包含title、content等
            page_type: 页面类型（cover、content、ending）

        Returns:
            布局元素列表
        """
        layout_elements = []

        if page_type == "cover":
            layout_elements = self._create_cover_layout(page_data)
        elif page_type == "content":
            layout_elements = self._create_content_layout(page_data)
        elif page_type == "ending":
            layout_elements = self._create_ending_layout(page_data)

        return layout_elements

    def _create_cover_layout(self, page_data: Dict) -> List[LayoutElement]:
        """创建封面布局

        Args:
            page_data: 页面数据

        Returns:
            布局元素列表
        """
        elements = []
        config = self.layout_config["page_types"]["cover"]

        # 计算页面尺寸
        page_width, page_height = self.pdf_spec["page_size"]
        content_width = self.safe_area["width"]
        content_height = self.safe_area["height"]

        # 标题位置（上方）
        title_y = self.safe_area["y"] + content_height * config["title_y_position"]
        title_element = LayoutElement(
            element_type="text",
            x=self.safe_area["x"],
            y=title_y,
            width=content_width,
            height=60,  # 标题高度
            content=page_data.get("title", ""),
        )
        elements.append(title_element)

        # 图像位置（中央）
        if page_data.get("illustration_url"):
            image_y = self.safe_area["y"] + content_height * config["image_y_position"]
            image_size = min(content_width, content_height) * config["image_scale"]

            image_element = LayoutElement(
                element_type="image",
                x=self.safe_area["x"] + (content_width - image_size) / 2,
                y=image_y,
                width=image_size,
                height=image_size,
                content=page_data["illustration_url"]
            )
            elements.append(image_element)

        return elements

    def _create_content_layout(self, page_data: Dict) -> List[LayoutElement]:
        """创建内容页面布局

        Args:
            page_data: 页面数据

        Returns:
            布局元素列表
        """
        elements = []
        config = self.layout_config["page_types"]["content"]

        content_width = self.safe_area["width"]
        content_height = self.safe_area["height"]

        # 标题位置（顶部）
        title_y = self.safe_area["y"] + content_height * config["title_y_position"]
        title_element = LayoutElement(
            element_type="text",
            x=self.safe_area["x"],
            y=title_y,
            width=content_width,
            height=40,
            content=page_data.get("title", ""),
        )
        elements.append(title_element)

        # 计算文本和图像的布局
        has_image = bool(page_data.get("illustration_url"))

        if has_image:
            # 有图像时，文本和图像分两列
            text_width = content_width * 0.55
            image_width = content_width * 0.40

            # 文本位置（左侧）
            text_y = self.safe_area["y"] + content_height * config["text_y_position"]
            text_element = LayoutElement(
                element_type="text",
                x=self.safe_area["x"],
                y=text_y - 120,  # 留出向下的空间
                width=text_width,
                height=120,
                content=page_data.get("content", ""),
            )
            elements.append(text_element)

            # 图像位置（右侧）
            image_y = self.safe_area["y"] + content_height * config["image_y_position"]
            image_element = LayoutElement(
                element_type="image",
                x=self.safe_area["x"] + content_width - image_width,
                y=image_y,
                width=image_width,
                height=image_width,  # 正方形图像
                content=page_data["illustration_url"]
            )
            elements.append(image_element)

        else:
            # 无图像时，文本占全宽
            text_y = self.safe_area["y"] + content_height * config["text_y_position"]
            text_element = LayoutElement(
                element_type="text",
                x=self.safe_area["x"],
                y=text_y - 200,
                width=content_width,
                height=200,
                content=page_data.get("content", ""),
            )
            elements.append(text_element)

        return elements

    def _create_ending_layout(self, page_data: Dict) -> List[LayoutElement]:
        """创建结尾页面布局

        Args:
            page_data: 页面数据

        Returns:
            布局元素列表
        """
        elements = []
        config = self.layout_config["page_types"]["ending"]

        content_width = self.safe_area["width"]
        content_height = self.safe_area["height"]

        # 标题位置
        title_y = self.safe_area["y"] + content_height * config["title_y_position"]
        title_element = LayoutElement(
            element_type="text",
            x=self.safe_area["x"],
            y=title_y,
            width=content_width,
            height=50,
            content=page_data.get("title", ""),
        )
        elements.append(title_element)

        # 正文位置
        text_y = self.safe_area["y"] + content_height * config["text_y_position"]
        text_element = LayoutElement(
            element_type="text",
            x=self.safe_area["x"],
            y=text_y - 100,
            width=content_width,
            height=100,
            content=page_data.get("content", ""),
        )
        elements.append(text_element)

        # 图像位置（底部居中）
        if page_data.get("illustration_url"):
            image_y = self.safe_area["y"] + content_height * config["image_y_position"]
            image_size = min(content_width, content_height) * config["image_scale"]

            image_element = LayoutElement(
                element_type="image",
                x=self.safe_area["x"] + (content_width - image_size) / 2,
                y=image_y,
                width=image_size,
                height=image_size,
                content=page_data["illustration_url"]
            )
            elements.append(image_element)

        return elements

    def calculate_text_position(self, text: str, style: ParagraphStyle,
                              available_width: float, available_height: float,
                              alignment: str = "center") -> Tuple[float, float]:
        """计算文本位置

        Args:
            text: 文本内容
            style: 文本样式
            available_width: 可用宽度
            available_height: 可用高度
            alignment: 对齐方式

        Returns:
            文本位置坐标 (x, y)
        """
        # 创建段落来计算实际尺寸
        para = Paragraph(text, style)
        text_width, text_height = para.wrap(available_width, available_height)

        # 根据对齐方式计算位置
        if alignment == "center":
            x = (available_width - text_width) / 2
            y = (available_height - text_height) / 2
        elif alignment == "left":
            x = 0
            y = (available_height - text_height) / 2
        elif alignment == "right":
            x = available_width - text_width
            y = (available_height - text_height) / 2
        else:
            x = y = 0

        return x, y

    def validate_layout(self, elements: List[LayoutElement]) -> List[str]:
        """验证布局

        Args:
            elements: 布局元素列表

        Returns:
            验证错误信息列表
        """
        errors = []

        for i, element in enumerate(elements):
            # 检查元素是否在安全区域内
            if not self._is_element_in_safe_area(element):
                errors.append(f"元素 {i+1} 超出安全区域")

            # 检查元素是否重叠
            for j, other_element in enumerate(elements[i+1:], i+1):
                if self._elements_overlap(element, other_element):
                    errors.append(f"元素 {i+1} 与元素 {j+1} 重叠")

        return errors

    def _is_element_in_safe_area(self, element: LayoutElement) -> bool:
        """检查元素是否在安全区域内

        Args:
            element: 布局元素

        Returns:
            是否在安全区域内
        """
        safe_left = self.safe_area["x"]
        safe_right = self.safe_area["x"] + self.safe_area["width"]
        safe_bottom = self.safe_area["y"]
        safe_top = self.safe_area["y"] + self.safe_area["height"]

        element_left = element.x
        element_right = element.x + element.width
        element_bottom = element.y
        element_top = element.y + element.height

        return (element_left >= safe_left and
                element_right <= safe_right and
                element_bottom >= safe_bottom and
                element_top <= safe_top)

    def _elements_overlap(self, element1: LayoutElement, element2: LayoutElement) -> bool:
        """检查两个元素是否重叠

        Args:
            element1: 第一个元素
            element2: 第二个元素

        Returns:
            是否重叠
        """
        # 计算元素边界
        left1, right1 = element1.x, element1.x + element1.width
        bottom1, top1 = element1.y, element1.y + element1.height

        left2, right2 = element2.x, element2.x + element2.width
        bottom2, top2 = element2.y, element2.y + element2.height

        # 检查是否重叠
        return not (right1 <= left2 or right2 <= left1 or top1 <= bottom2 or top2 <= bottom1)

    def get_page_info(self) -> Dict:
        """获取页面信息

        Returns:
            页面信息字典
        """
        return {
            "pdf_spec": self.pdf_spec,
            "safe_area": self.safe_area,
            "layout_config": self.layout_config,
            "page_size_inches": (
                self.pdf_spec["page_size"][0] / inch,
                self.pdf_spec["page_size"][1] / inch
            )
        }

    def optimize_layout_for_content(self, elements: List[LayoutElement],
                                  content_priority: str = "text") -> List[LayoutElement]:
        """根据内容优化布局

        Args:
            elements: 原始布局元素
            content_priority: 内容优先级 ("text" 或 "image")

        Returns:
            优化后的布局元素列表
        """
        optimized_elements = elements.copy()

        if content_priority == "text":
            # 文本优先，给文本更多空间
            for element in optimized_elements:
                if element.element_type == "text":
                    element.height = min(element.height * 1.2, self.safe_area["height"] * 0.4)
                elif element.element_type == "image":
                    element.width *= 0.9
                    element.height *= 0.9

        elif content_priority == "image":
            # 图像优先，给图像更多空间
            for element in optimized_elements:
                if element.element_type == "image":
                    element.width = min(element.width * 1.1, self.safe_area["width"] * 0.5)
                    element.height = min(element.height * 1.1, self.safe_area["height"] * 0.5)

        return optimized_elements