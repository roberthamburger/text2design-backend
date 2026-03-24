from fastapi import APIRouter

from .products import router as products_router
from .generation import router as generation_router
from .orders import router as orders_router
from .uploads import router as uploads_router
from .exports import router as exports_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(products_router)
api_router.include_router(generation_router)
api_router.include_router(orders_router)
api_router.include_router(uploads_router)
api_router.include_router(exports_router)

__all__ = ["api_router"]