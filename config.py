"""应用配置"""
import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用设置"""

    # 应用基础配置
    app_name: str = "StoryGift API"
    app_version: str = "1.0.0"
    debug: bool = False

    # OpenAI 配置（用于文字生成）
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"

    # 图片生成配置（支持 DALL-E 或 Poe 图片模型）
    image_api_key: str = ""  # 如果为空则使用 openai_api_key
    image_base_url: str = "https://api.poe.com/v1"  # 图片生成端点
    image_model: str = "GPT-Image-1-Mini"  # 图片生成模型
    image_provider: str = "poe"  # 图片生成提供商: "poe" 或 "openai"

    # 文件上传配置
    upload_dir: str = "uploads"
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    allowed_image_types: list[str] = ["image/jpeg", "image/png", "image/webp"]

    # 数据库配置（预留）
    database_url: str = "sqlite:///./storygift.db"

    # Redis 配置（预留，用于缓存生成结果）
    redis_url: str = "redis://localhost:6379"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """获取缓存的设置实例"""
    return Settings()