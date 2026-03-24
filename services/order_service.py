"""订单服务"""
import uuid
from datetime import datetime
from typing import Optional, Dict

from constants.config import PRODUCTS, ProductType
from schemas.order import (
    CreateOrderRequest,
    OrderResponse,
    OrderStatus,
    PaymentRequest
)

# 内存存储（生产环境应使用数据库）
_orders_store: Dict[str, OrderResponse] = {}
_generations_store: Dict[str, dict] = {}


class OrderService:
    """订单服务"""

    def save_generation(self, generation_id: str, data: dict) -> None:
        """保存生成结果"""
        _generations_store[generation_id] = data

    def get_generation(self, generation_id: str) -> Optional[dict]:
        """获取生成结果"""
        return _generations_store.get(generation_id)

    def create_order(self, request: CreateOrderRequest) -> OrderResponse:
        """创建订单"""
        # 获取产品信息
        product = next(
            (p for p in PRODUCTS if p["id"] == request.product_type),
            None
        )
        if not product:
            raise ValueError(f"Product not found: {request.product_type}")

        # 计算价格
        original_price = product["price"]
        discount = 20  # 新用户优惠
        final_price = original_price - discount

        # 创建订单
        order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        order = OrderResponse(
            order_id=order_id,
            status=OrderStatus.PENDING,
            product_type=request.product_type,
            product_title=product["title"],
            original_price=original_price,
            discount=discount,
            final_price=final_price,
            shipping_info=request.shipping_info,
            created_at=datetime.now().isoformat(),
            payment_url=None
        )

        _orders_store[order_id] = order
        return order

    def get_order(self, order_id: str) -> Optional[OrderResponse]:
        """获取订单"""
        return _orders_store.get(order_id)

    def create_payment(self, request: PaymentRequest) -> dict:
        """创建支付（模拟）"""
        order = self.get_order(request.order_id)
        if not order:
            raise ValueError(f"Order not found: {request.order_id}")

        # 模拟支付URL
        payment_url = f"https://pay.example.com/{request.payment_method}/{request.order_id}"

        return {
            "order_id": request.order_id,
            "payment_method": request.payment_method,
            "amount": order.final_price,
            "payment_url": payment_url,
            "expire_at": datetime.now().isoformat()
        }

    def update_order_status(self, order_id: str, status: OrderStatus) -> Optional[OrderResponse]:
        """更新订单状态"""
        order = _orders_store.get(order_id)
        if order:
            order.status = status
            _orders_store[order_id] = order
        return order


def get_order_service() -> OrderService:
    """获取订单服务实例"""
    return OrderService()