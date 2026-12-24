from fastapi import APIRouter, Depends, Query
from middlewares.auth_middleware import get_current_user
from services.canh_bao_service import get_canh_bao_tong_hop

router = APIRouter(prefix="/api/canh-bao", tags=["Cảnh báo tồn kho & hạn dùng"])


@router.get("/")
def xem_canh_bao(
    so_ngay: int = Query(default=30, ge=1, le=365),
    nguong_ton: int = Query(default=10, ge=0, le=100000),
    user=Depends(get_current_user),
):
    data = get_canh_bao_tong_hop(so_ngay_het_han=so_ngay, nguong_ton_thap=nguong_ton)
    return {"success": True, "data": data}