"""文件服务 - 处理图片上传、验证和存储"""
import os
import uuid
import aiofiles
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException
from PIL import Image
import io

from config import get_settings


class FileService:
    """文件服务"""

    def __init__(self):
        self.settings = get_settings()
        self.upload_dir = Path(self.settings.upload_dir)
        self._ensure_directories()

    def _ensure_directories(self):
        """确保上传目录存在"""
        (self.upload_dir / "stories").mkdir(parents=True, exist_ok=True)
        (self.upload_dir / "generated").mkdir(parents=True, exist_ok=True)

    async def validate_image(self, file: UploadFile) -> None:
        """验证上传的图片文件

        Args:
            file: 上传的文件对象
3
        Raises:
            HTTPException: 验证失败时抛出异常
        """
        # 检查文件类型
        if file.content_type not in self.settings.allowed_image_types:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型。允许的类型: {', '.join(self.settings.allowed_image_types)}"
            )

        # 读取文件内容
        content = await file.read()
        file_size = len(content)

        # 检查文件大小
        if file_size > self.settings.max_upload_size:
            raise HTTPException(
                status_code=400,
                detail=f"文件大小超过限制（最大 {self.settings.max_upload_size / 1024 / 1024}MB）"
            )

        # 验证是否为有效图片
        try:
            image = Image.open(io.BytesIO(content))
            image.verify()
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"无效的图片文件: {str(e)}"
            )

        # 重置文件指针
        await file.seek(0)

    async def save_upload(
        self,
        file: UploadFile,
        subfolder: str = "stories"
    ) -> tuple[str, str]:
        """保存上传的文件

        Args:
            file: 上传的文件对象
            subfolder: 子文件夹名称（stories 或 generated）

        Returns:
            (file_id, file_path) 元组
        """
        # 生成唯一文件ID
        file_id = str(uuid.uuid4())

        # 获取文件扩展名
        original_filename = file.filename or "image.jpg"
        extension = Path(original_filename).suffix or ".jpg"

        # 构建保存路径
        filename = f"{file_id}{extension}"
        file_path = self.upload_dir / subfolder / filename

        # 保存文件
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)

        return file_id, str(file_path)

    def get_file_url(self, file_id: str, subfolder: str = "stories") -> str:
        """生成文件的公共访问URL

        Args:
            file_id: 文件ID
            subfolder: 子文件夹名称

        Returns:
            文件的HTTP访问URL
        """
        # 查找文件（支持多种扩展名）
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            file_path = self.upload_dir / subfolder / f"{file_id}{ext}"
            if file_path.exists():
                return f"/uploads/{subfolder}/{file_id}{ext}"

        raise HTTPException(status_code=404, detail="文件不存在")

    def get_file_path(self, file_id: str, subfolder: str = "stories") -> Optional[str]:
        """获取文件的本地路径

        Args:
            file_id: 文件ID
            subfolder: 子文件夹名称

        Returns:
            文件的绝对路径，如果不存在则返回None
        """
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            file_path = self.upload_dir / subfolder / f"{file_id}{ext}"
            if file_path.exists():
                return str(file_path.absolute())
        return None

    async def delete_file(self, file_id: str, subfolder: str = "stories") -> bool:
        """删除文件

        Args:
            file_id: 文件ID
            subfolder: 子文件夹名称

        Returns:
            是否删除成功
        """
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            file_path = self.upload_dir / subfolder / f"{file_id}{ext}"
            if file_path.exists():
                try:
                    file_path.unlink()
                    return True
                except Exception:
                    return False
        return False


# 单例实例
_file_service: Optional[FileService] = None


def get_file_service() -> FileService:
    """获取文件服务实例"""
    global _file_service
    if _file_service is None:
        _file_service = FileService()
    return _file_service
