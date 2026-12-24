from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from middlewares.auth_middleware import require_roles
from services.thong_ke_service import get_thong_ke_doanh_thu_nhap_kho

router = APIRouter(
    prefix="/api/thong-ke",
    tags=["Thống kê Doanh thu & Nhập kho"],
    dependencies=[Depends(require_roles(["QuanLy"]))],
)


@router.get("/tong-quan")
def thong_ke_tong_quan(
    tu_ngay: Optional[date] = Query(default=None, description="Ngày bắt đầu (YYYY-MM-DD)"),
    den_ngay: Optional[date] = Query(default=None, description="Ngày kết thúc (YYYY-MM-DD)"),
):
    data = get_thong_ke_doanh_thu_nhap_kho(tu_ngay, den_ngay)
    return {"success": True, "data": data}