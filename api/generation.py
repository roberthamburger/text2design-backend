"""内容生成API"""
from fastapi import APIRouter, HTTPException, BackgroundTasks

from constants.config import ProductType
from schemas.generation import GenerationRequest, GenerationResponse
from services import get_generator, get_order_service

router = APIRouter(prefix="/generation", tags=["Generation"])


@router.post("/create", response_model=GenerationResponse)
async def create_generation(request: GenerationRequest):
    """创建AI生成任务"""
    try:
        # 检查产品类型是否支持
        if request.product_type == ProductType.MEMORY_CARDS:
            raise HTTPException(
                status_code=400,
                detail="记忆扑克功能即将上线，敬请期待！"
            )

        # 获取对应的生成器
        generator = get_generator(request.product_type.value)

        # 执行生成
        result = await generator.generate(request)

        # 保存生成结果
        order_service = get_order_service()
        order_service.save_generation(result.id, result.model_dump())

        return GenerationResponse(
            success=True,
            message="生成成功",
            data=result
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.get("/{generation_id}")
async def get_generation(generation_id: str):
    """获取生成结果"""
    order_service = get_order_service()
    result = order_service.get_generation(generation_id)

    if not result:
        raise HTTPException(status_code=404, detail="Generation not found")

    return GenerationResponse(
        success=True,
        message="获取成功",
        data=result
    )