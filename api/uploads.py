"""文件上传API端点"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from services.file_service import get_file_service


router = APIRouter(prefix="/uploads", tags=["uploads"])


class UploadResponse(BaseModel):
    """上传响应模型"""
    file_id: str
    file_url: str
    message: str


class DeleteResponse(BaseModel):
    """删除响应模型"""
    success: bool
    message: str


@router.post("/image", response_model=UploadResponse)
async def upload_image(file: UploadFile = File(...)):
    """上传图片

    Args:
        file: 上传的图片文件

    Returns:
        包含 file_id 和 file_url 的响应

    Raises:
        HTTPException: 文件验证失败或保存失败时
    """
    file_service = get_file_service()

    # 验证文件
    await file_service.validate_image(file)

    # 保存文件
    try:
        file_id, file_path = await file_service.save_upload(file, subfolder="stories")
        file_url = file_service.get_file_url(file_id, subfolder="stories")

        return UploadResponse(
            file_id=file_id,
            file_url=file_url,
            message="图片上传成功"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"文件保存失败: {str(e)}"
        )


@router.delete("/{file_id}", response_model=DeleteResponse)
async def delete_image(file_id: str):
    """删除已上传的图片

    Args:
        file_id: 文件ID

    Returns:
        删除结果
    """
    file_service = get_file_service()

    success = await file_service.delete_file(file_id, subfolder="stories")

    if success:
        return DeleteResponse(
            success=True,
            message="图片删除成功"
        )
    else:
        return DeleteResponse(
            success=False,
            message="图片不存在或删除失败"
        )
