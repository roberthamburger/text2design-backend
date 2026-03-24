"""PDF生成配置常量

专业印刷标准规格配置，包括页面尺寸、分辨率、色彩模式、出血和安全区域设置。
"""

from typing import Dict, Any
from reportlab.lib.units import inch, mm

# 标准绘本规格配置
PDF_SPECS = {
    "STANDARD_8x8": {
        # 页面尺寸 - 8.5" x 8.5" 方形绘本
        "page_size": (8.5 * inch, 8.5 * inch),

        # 分辨率设置
        "dpi": 300,  # 专业印刷要求最低300DPI

        # 色彩模式
        "color_mode": "CMYK",  # 印刷标准色彩模式

        # 出血区域 - 标准0.125英寸(3mm)
        "bleed": 0.125 * inch,

        # 安全区域边距 - 0.5英寸边距避免裁切损失
        "safe_margin": 0.5 * inch,

        # 内容区域计算
        "content_width": 8.5 * inch - 2 * 0.5 * inch,  # 7.5 inch
        "content_height": 8.5 * inch - 2 * 0.5 * inch,  # 7.5 inch
    }
}

# 默认规格
DEFAULT_SPEC = "STANDARD_8x8"

# PDF文档属性
PDF_METADATA = {
    "title": "AI生成故事绘本",
    "author": "StoryGift AI",
    "subject": "个性化定制绘本",
    "creator": "Text2Design Platform",
    "keywords": "AI, 绘本, 故事, 个性化定制",
}

# PDF文件设置
PDF_SETTINGS = {
    # PDF版本和兼容性
    "pdf_version": (1, 4),  # PDF 1.4 for better compatibility

    # 图像设置
    "image_compression": "JPEG",
    "image_quality": 90,  # 高质量JPEG压缩 (0-100)

    # 字体嵌入
    "embed_fonts": True,  # 确保跨平台兼容性

    # 文件大小优化
    "compress_streams": True,
}

# 中文字体配置
FONT_CONFIG = {
    # 默认中文字体
    "default_chinese": "SimHei",  # 黑体 - 通常系统都有

    # 字体大小设置
    "font_sizes": {
        "title": 24,      # 标题字体大小
        "content": 16,    # 正文字体大小
        "page_number": 10 # 页码字体大小
    },

    # 行间距
    "line_spacing": 1.3,  # 1.3倍行距，便于阅读

    # 字体颜色 (CMYK values)
    "colors": {
        "text": (0, 0, 0, 1),      # 纯黑色文字
        "title": (0, 0.2, 0.8, 0), # 深蓝色标题
    }
}

# 布局配置
LAYOUT_CONFIG = {
    # 页面类型配置
    "page_types": {
        "cover": {
            "title_y_position": 0.7,    # 标题垂直位置(页面高度比例)
            "image_y_position": 0.3,    # 图片垂直位置
            "image_scale": 0.6,         # 图片缩放比例
        },
        "content": {
            "title_y_position": 0.85,   # 标题垂直位置
            "text_y_position": 0.75,    # 文本起始位置
            "image_y_position": 0.45,   # 图片垂直位置
            "image_scale": 0.4,         # 图片缩放比例
        },
        "ending": {
            "title_y_position": 0.8,    # 标题垂直位置
            "text_y_position": 0.6,     # 文本起始位置
            "image_y_position": 0.3,    # 图片垂直位置
            "image_scale": 0.5,         # 图片缩放比例
        }
    },

    # 文本换行设置
    "text_wrapping": {
        "max_chars_per_line": 20,   # 每行最大字符数
        "max_lines_per_page": 8,    # 每页最大行数
    }
}

# 导出文件设置
EXPORT_CONFIG = {
    # 文件名模板
    "filename_template": "storybook_{recipient_name}_{timestamp}.pdf",

    # HTTP响应设置
    "response_headers": {
        "Content-Type": "application/pdf",
        "Content-Disposition": "attachment; filename=\"{filename}\"",
        "Cache-Control": "no-cache",
    },

    # 临时文件设置
    "temp_dir": "/tmp/pdf_exports",
    "cleanup_after_hours": 24,  # 24小时后清理临时文件
}

def get_pdf_spec(spec_name: str = DEFAULT_SPEC) -> Dict[str, Any]:
    """获取PDF规格配置

    Args:
        spec_name: 规格名称，默认为标准8x8规格

    Returns:
        PDF规格配置字典

    Raises:
        ValueError: 如果规格名称不存在
    """
    if spec_name not in PDF_SPECS:
        raise ValueError(f"Unknown PDF spec: {spec_name}. Available specs: {list(PDF_SPECS.keys())}")

    return PDF_SPECS[spec_name]

def calculate_safe_area(spec_name: str = DEFAULT_SPEC) -> Dict[str, float]:
    """计算安全区域坐标

    Args:
        spec_name: 规格名称

    Returns:
        包含安全区域坐标的字典 (x, y, width, height)
    """
    spec = get_pdf_spec(spec_name)
    page_width, page_height = spec["page_size"]
    margin = spec["safe_margin"]

    return {
        "x": margin,
        "y": margin,
        "width": page_width - 2 * margin,
        "height": page_height - 2 * margin,
    }