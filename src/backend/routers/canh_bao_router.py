from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from middlewares.auth_middleware import get_current_user
from services.canh_bao_service import (
    get_canh_bao_tong_hop,
    lay_bao_cao_ton_kho,
    lay_danh_sach_lo_ton_kho,
)

router = APIRouter(prefix="/api/canh-bao", tags=["Tồn kho & Cảnh báo hạn dùng"])


@router.get("/")
def xem_canh_bao(
    so_ngay: int = Query(default=30, ge=1, le=365),
    nguong_ton: Optional[int] = Query(default=None, ge=0, le=100000),
    user=Depends(get_current_user),
):
    data = get_canh_bao_tong_hop(so_ngay_het_han=so_ngay, nguong_ton_thap=nguong_ton)
    return {"success": True, "data": data}


@router.get("/ton-kho")
def xem_ton_kho_tong_hop(
    tu_khoa: Optional[str] = Query(default=None),
    chi_con_hang: bool = Query(default=False),
    chi_ton_thap: bool = Query(default=False),
    user=Depends(get_current_user),
):
    return {
        "success": True,
        "data": lay_bao_cao_ton_kho(
            tu_khoa=tu_khoa,
            chi_con_hang=chi_con_hang,
            chi_ton_thap=chi_ton_thap,
        ),
    }


@router.get("/ton-kho/lo")
def xem_ton_kho_theo_lo(
    ma_thuoc: Optional[int] = Query(default=None, gt=0),
    trang_thai: Optional[str] = Query(default=None),
    user=Depends(get_current_user),
):
    try:
        return {
            "success": True,
            "data": lay_danh_sach_lo_ton_kho(ma_thuoc=ma_thuoc, trang_thai=trang_thai),
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )