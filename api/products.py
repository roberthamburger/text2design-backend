"""产品相关API"""
from fastapi import APIRouter

from constants.config import PRODUCTS, RELATIONSHIPS, OCCASIONS, STYLES
from schemas.product import ConfigResponse, ProductSchema, StyleSchema

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/config", response_model=ConfigResponse)
async def get_config():
    """获取产品配置信息"""
    return ConfigResponse(
        products=[ProductSchema(**p) for p in PRODUCTS],
        relationships=RELATIONSHIPS,
        occasions=OCCASIONS,
        styles=[StyleSchema(**s) for s in STYLES]
    )


@router.get("/", response_model=list[ProductSchema])
async def list_products():
    """获取产品列表"""
    return [ProductSchema(**p) for p in PRODUCTS]


@router.get("/{product_id}", response_model=ProductSchema)
async def get_product(product_id: str):
    """获取单个产品详情"""
    product = next((p for p in PRODUCTS if p["id"] == product_id), None)
    if not product:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductSchema(**product)