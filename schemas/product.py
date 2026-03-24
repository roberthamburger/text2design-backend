"""产品相关的 Schema"""
from pydantic import BaseModel
from typing import List, Optional
from constants.config import ProductType, StyleType


class ProductSchema(BaseModel):
    """产品信息"""
    id: ProductType
    title: str
    subtitle: str
    description: str
    features: List[str]
    pages: str
    price: int
    enabled: bool


class StyleSchema(BaseModel):
    """风格信息"""
    id: StyleType
    name: str
    color: str


class ConfigResponse(BaseModel):
    """配置响应"""
    products: List[ProductSchema]
    relationships: List[str]
    occasions: List[str]
    styles: List[StyleSchema]