"""订单相关API"""
from fastapi import APIRouter, HTTPException

from schemas.order import CreateOrderRequest, OrderResponse, PaymentRequest
from services import get_order_service

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderResponse)
async def create_order(request: CreateOrderRequest):
    """创建订单"""
    try:
        order_service = get_order_service()
        order = order_service.create_order(request)
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(order_id: str):
    """获取订单详情"""
    order_service = get_order_service()
    order = order_service.get_order(order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


@router.post("/payment")
async def create_payment(request: PaymentRequest):
    """创建支付"""
    try:
        order_service = get_order_service()
        result = order_service.create_payment(request)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/payment/callback")
async def payment_callback(order_id: str, status: str):
    """支付回调（模拟）"""
    from schemas.order import OrderStatus

    order_service = get_order_service()

    if status == "success":
        order = order_service.update_order_status(order_id, OrderStatus.PAID)
        if order:
            return {"success": True, "message": "支付成功", "order": order}

    return {"success": False, "message": "支付失败"}