"""FastAPI 应用入口"""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import get_settings
from api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    settings = get_settings()
    print(f"Starting {settings.app_name} v{settings.app_version}")

    # 确保上传目录存在
    upload_dir = Path(settings.upload_dir)
    (upload_dir / "stories").mkdir(parents=True, exist_ok=True)
    (upload_dir / "generated").mkdir(parents=True, exist_ok=True)
    print(f"Upload directories ready: {upload_dir.absolute()}")

    yield

    # 关闭时
    print("Shutting down...")


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI故事礼物创作平台API",
        lifespan=lifespan
    )

    # CORS 配置
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 生产环境应限制具体域名
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(api_router)

    # 挂载静态文件（上传的图片）
    upload_dir = Path(settings.upload_dir)
    if upload_dir.exists():
        app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")

    # 健康检查
    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "version": settings.app_version}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)