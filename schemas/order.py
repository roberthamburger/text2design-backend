"""订单相关的 Schema"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"           # 待支付
    PAID = "paid"                 # 已支付
    PROCESSING = "processing"     # 制作中
    SHIPPED = "shipped"           # 已发货
    COMPLETED = "completed"       # 已完成
    CANCELLED = "cancelled"       # 已取消


class ShippingInfo(BaseModel):
    """收货信息"""
    recipient_name: str = Field(..., description="收货人姓名")
    phone: str = Field(..., description="手机号码")
    address: str = Field(..., description="详细地址")


class CreateOrderRequest(BaseModel):
    """创建订单请求"""
    generation_id: str = Field(..., description="生成结果ID")
    product_type: str = Field(..., description="产品类型")
    shipping_info: ShippingInfo
    coupon_code: Optional[str] = Field(None, description="优惠券代码")


class OrderResponse(BaseModel):
    """订单响应"""
    order_id: str
    status: OrderStatus
    product_type: str
    product_title: str
    original_price: int
    discount: int
    final_price: int
    shipping_info: ShippingInfo
    created_at: str
    payment_url: Optional[str] = None


class PaymentRequest(BaseModel):
    """支付请求"""
    order_id: str
    payment_method: str = Field(default="wechat", description="支付方式: wechat/alipay")