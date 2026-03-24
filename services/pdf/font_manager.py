"""字体管理服务

处理中文字体加载、嵌入和文本渲染相关功能。
"""

import os
import platform
from typing import Dict, Tuple, Optional
from reportlab.lib.colors import black, blue
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from constants.pdf_config import FONT_CONFIG, LAYOUT_CONFIG


class FontManager:
    """字体管理器

    负责字体加载、注册、文本样式配置和安全区域检查。
    """

    def __init__(self):
        self._registered_fonts: Dict[str, bool] = {}
        self._initialize_fonts()

    def _initialize_fonts(self):
        """初始化字体系统"""
        # 尝试注册系统中文字体
        self._register_chinese_fonts()

    def _register_chinese_fonts(self):
        """注册中文字体

        尝试按优先级顺序加载系统中文字体。
        """
        # macOS 字体路径
        macos_fonts = [
            ("/System/Library/Fonts/PingFang.ttc", "PingFang"),
            ("/System/Library/Fonts/STHeiti Medium.ttc", "STHeiti"),
            ("/System/Library/Fonts/Helvetica.ttc", "Helvetica"),
        ]

        # Windows 字体路径
        windows_fonts = [
            (r"C:\Windows\Fonts\msyh.ttc", "Microsoft YaHei"),
            (r"C:\Windows\Fonts\simhei.ttf", "SimHei"),
            (r"C:\Windows\Fonts\simsun.ttc", "SimSun"),
        ]

        # Linux 字体路径
        linux_fonts = [
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans"),
            ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "LiberationSans"),
        ]

        # 根据操作系统选择字体路径
        system = platform.system()
        if system == "Darwin":
            font_candidates = macos_fonts
        elif system == "Windows":
            font_candidates = windows_fonts
        else:
            font_candidates = linux_fonts

        # 尝试注册字体
        for font_path, font_name in font_candidates:
            if self._try_register_font(font_path, font_name):
                break
        else:
            # 如果都失败了，使用默认字体
            print("Warning: 无法加载中文字体，将使用默认字体")

    def _try_register_font(self, font_path: str, font_name: str) -> bool:
        """尝试注册单个字体

        Args:
            font_path: 字体文件路径
            font_name: 字体名称

        Returns:
            是否注册成功
        """
        try:
            if os.path.exists(font_path):
                # 对于.ttc文件，需要指定字体索引
                if font_path.endswith('.ttc'):
                    # 尝试索引0的字体
                    font = TTFont(font_name, font_path, subfontIndex=0)
                else:
                    font = TTFont(font_name, font_path)

                pdfmetrics.registerFont(font)
                self._registered_fonts[font_name] = True
                print(f"Successfully registered font: {font_name}")
                return True
        except Exception as e:
            print(f"Failed to register font {font_name}: {str(e)}")

        return False

    def get_available_font(self) -> str:
        """获取可用的中文字体

        Returns:
            字体名称，如果没有中文字体则返回默认字体
        """
        # 暂时强制使用Helvetica来调试编码问题
        return "Helvetica"

        # 优先返回已注册的中文字体
        for font_name in self._registered_fonts:
            if self._registered_fonts[font_name]:
                return font_name

        # 如果没有注册的字体，返回系统默认字体
        return "Helvetica"

    def get_text_style(self, font_type: str = "content") -> ParagraphStyle:
        """获取文本样式

        Args:
            font_type: 字体类型 (title, content, page_number)

        Returns:
            ReportLab 段落样式对象
        """
        font_config = FONT_CONFIG
        font_name = self.get_available_font()

        # 获取字体大小
        font_size = font_config["font_sizes"].get(font_type, 16)

        # 获取字体颜色
        if font_type == "title":
            color = colors.Color(0, 0.2, 0.8, 1)  # 深蓝色
        else:
            color = colors.Color(0, 0, 0, 1)  # 黑色

        return ParagraphStyle(
            name=f"{font_type}_style",
            fontName=font_name,
            fontSize=font_size,
            textColor=color,
            leading=font_size * font_config["line_spacing"],
            alignment=1,  # 居中对齐
            spaceAfter=6,
        )

    def get_text_dimensions(self, text: str, style: ParagraphStyle) -> Tuple[float, float]:
        """计算文本渲染尺寸

        Args:
            text: 文本内容
            style: 文本样式

        Returns:
            文本宽度和高度的元组
        """
        # 创建段落对象来计算尺寸
        para = Paragraph(text, style)

        # 设置一个很大的可用宽度来计算实际需要的尺寸
        available_width = 1000
        width, height = para.wrap(available_width, 1000)

        return width, height

    def wrap_text(self, text: str, max_width: float, style: ParagraphStyle) -> str:
        """文本自动换行

        Args:
            text: 原始文本
            max_width: 最大宽度（点）
            style: 文本样式

        Returns:
            处理换行后的文本
        """
        # 简单的字符数量换行策略
        config = LAYOUT_CONFIG["text_wrapping"]
        max_chars = config["max_chars_per_line"]

        words = list(text)  # 中文按字符分割
        lines = []
        current_line = ""

        for char in words:
            test_line = current_line + char
            if len(test_line) <= max_chars:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = char

        if current_line:
            lines.append(current_line)

        # 限制最大行数
        max_lines = config["max_lines_per_page"]
        if len(lines) > max_lines:
            lines = lines[:max_lines-1]
            lines.append(lines[-1] + "...")

        return "\n".join(lines)

    def is_text_in_safe_area(self, x: float, y: float, width: float, height: float,
                           safe_area: Dict[str, float]) -> bool:
        """检查文本是否在安全区域内

        Args:
            x: 文本左下角X坐标
            y: 文本左下角Y坐标
            width: 文本宽度
            height: 文本高度
            safe_area: 安全区域字典

        Returns:
            是否在安全区域内
        """
        # 检查文本边界是否在安全区域内
        text_left = x
        text_right = x + width
        text_bottom = y
        text_top = y + height

        safe_left = safe_area["x"]
        safe_right = safe_area["x"] + safe_area["width"]
        safe_bottom = safe_area["y"]
        safe_top = safe_area["y"] + safe_area["height"]

        return (text_left >= safe_left and
                text_right <= safe_right and
                text_bottom >= safe_bottom and
                text_top <= safe_top)

    def get_font_info(self) -> Dict[str, any]:
        """获取字体信息

        Returns:
            字体信息字典
        """
        return {
            "available_font": self.get_available_font(),
            "registered_fonts": list(self._registered_fonts.keys()),
            "font_config": FONT_CONFIG,
            "system": platform.system()
        }