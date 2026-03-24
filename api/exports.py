"""PDF导出API

提供绘本PDF导出功能的API端点。
"""

import io
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse

from services.pdf import PDFService
from services import get_order_service

router = APIRouter(prefix="/generation", tags=["Export"])


@router.post("/{generation_id}/export-pdf")
async def export_pdf(generation_id: str):
    """导出绘本为PDF文件

    Args:
        generation_id: 生成结果ID

    Returns:
        PDF文件流
    """
    try:
        # 获取生成结果
        order_service = get_order_service()
        storybook_data = order_service.get_generation(generation_id)

        if not storybook_data:
            raise HTTPException(status_code=404, detail="Generation not found")

        # 初始化PDF服务
        pdf_service = PDFService()

        # 验证数据
        validation_errors = pdf_service.validate_storybook_data(storybook_data)
        if validation_errors:
            raise HTTPException(
                status_code=400,
                detail=f"Data validation failed: {', '.join(validation_errors)}"
            )

        # 生成PDF
        pdf_buffer = pdf_service.generate_storybook_pdf(storybook_data)

        # 生成文件名
        recipient_name = storybook_data.get("recipient_name", "storybook")
        filename = pdf_service.generate_filename(recipient_name)

        # 获取响应头
        headers = pdf_service.get_response_headers(filename)

        # 返回PDF流
        return StreamingResponse(
            io.BytesIO(pdf_buffer.getvalue()),
            media_type="application/pdf",
            headers=headers
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {str(e)}"
        )


@router.get("/{generation_id}/pdf-info")
async def get_pdf_info(generation_id: str):
    """获取PDF生成信息

    Args:
        generation_id: 生成结果ID

    Returns:
        PDF信息
    """
    try:
        # 获取生成结果
        order_service = get_order_service()
        storybook_data = order_service.get_generation(generation_id)

        if not storybook_data:
            raise HTTPException(status_code=404, detail="Generation not found")

        # 初始化PDF服务
        pdf_service = PDFService()

        # 获取PDF信息
        pdf_info = pdf_service.get_pdf_info(storybook_data)

        return {
            "success": True,
            "data": pdf_info
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取PDF信息失败: {str(e)}"
        )


@router.post("/test-pdf")
async def create_test_pdf():
    """创建测试PDF

    用于验证PDF生成功能是否正常工作。

    Returns:
        测试PDF文件流
    """
    try:
        # 简化的直接PDF生成测试
        from reportlab.platypus import SimpleDocTemplate, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.pagesizes import letter
        import io

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()

        story = []
        story.append(Paragraph("Test PDF Generation", styles['Title']))
        story.append(Paragraph("This is a simple test to verify PDF generation works.", styles['Normal']))

        doc.build(story)
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=simple_test.pdf"}
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Test PDF generation failed: {str(e)}"
        )


@router.get("/pdf-service/status")
async def get_pdf_service_status():
    """获取PDF服务状态

    Returns:
        服务状态信息
    """
    try:
        pdf_service = PDFService()

        # 获取服务状态信息
        status = {
            "service": "PDF Export Service",
            "status": "running",
            "font_manager": {
                "available_font": pdf_service.font_manager.get_available_font(),
                "registered_fonts": list(pdf_service.font_manager._registered_fonts.keys())
            },
            "pdf_specs": pdf_service.pdf_spec,
            "safe_area": pdf_service.safe_area
        }

        return {
            "success": True,
            "data": status
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }