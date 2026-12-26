from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from middlewares.auth_middleware import get_current_user
from services.ban_hang_service import (
    lay_chi_tiet_hoa_don,
    lay_danh_sach_hoa_don,
    tra_cuu_khach_hang,
    xem_truoc_phan_bo_fefo,
    xu_ly_ban_hang_fefo,
)

router = APIRouter(
    prefix="/api/ban-hang",
    tags=["Bán hàng & Hóa đơn (FEFO)"],
)


class ChiTietBanHangItem(BaseModel):
    MaThuoc: Optional[int] = Field(default=None)
    ma_thuoc: Optional[int] = Field(default=None)
    SoLuongBan: Optional[int] = Field(default=None)
    so_luong_ban: Optional[int] = Field(default=None)
    SoLuong: Optional[int] = Field(default=None)
    so_luong: Optional[int] = Field(default=None)
    DonGiaBan: Optional[float] = Field(default=None)
    don_gia_ban: Optional[float] = Field(default=None)
    MaLo: Optional[int] = Field(default=None)
    ma_lo: Optional[int] = Field(default=None)


class TaoHoaDonRequest(BaseModel):
    MaKH: Optional[int] = Field(default=None)
    ma_kh: Optional[int] = Field(default=None)
    ThongTinDonBacSi: Optional[str] = Field(default=None)
    thong_tin_don_bac_si: Optional[str] = Field(default=None)
    GhiChu: Optional[str] = Field(default=None)
    ghi_chu: Optional[str] = Field(default=None)
    items: Optional[list[ChiTietBanHangItem]] = Field(default=None)
    Items: Optional[list[ChiTietBanHangItem]] = Field(default=None)
    chi_tiet: Optional[list[ChiTietBanHangItem]] = Field(default=None)


def _normalize_request_payload(payload: TaoHoaDonRequest) -> dict:
    raw_items = payload.items or payload.Items or payload.chi_tiet
    if not raw_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vui lòng chọn ít nhất một thuốc để thanh toán.",
        )

    normalized_items = []
    for item in raw_items:
        ma_thuoc = item.MaThuoc if item.MaThuoc is not None else item.ma_thuoc
        so_luong = (
            item.SoLuongBan
            if item.SoLuongBan is not None
            else (
                item.so_luong_ban
                if item.so_luong_ban is not None
                else (item.SoLuong if item.SoLuong is not None else item.so_luong)
            )
        )
        don_gia = item.DonGiaBan if item.DonGiaBan is not None else item.don_gia_ban
        ma_lo = item.MaLo if item.MaLo is not None else item.ma_lo

        if ma_thuoc is None or so_luong is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mỗi dòng thuốc cần có mã thuốc (MaThuoc) và số lượng bán (SoLuongBan).",
            )

        normalized_items.append(
            {
                "MaThuoc": ma_thuoc,
                "SoLuongBan": so_luong,
                "DonGiaBan": don_gia,
                "MaLo": ma_lo,
            }
        )

    ma_kh = payload.MaKH if payload.MaKH is not None else payload.ma_kh
    don_bac_si = (
        payload.ThongTinDonBacSi
        if payload.ThongTinDonBacSi is not None
        else payload.thong_tin_don_bac_si
    )
    ghi_chu = payload.GhiChu if payload.GhiChu is not None else payload.ghi_chu

    return {
        "MaKH": ma_kh,
        "ThongTinDonBacSi": don_bac_si,
        "GhiChu": ghi_chu,
        "items": normalized_items,
    }


@router.post("/xem-truoc-fefo")
def preview_phan_bo_fefo(
    payload: TaoHoaDonRequest,
    current_user=Depends(get_current_user),
):
    service_payload = _normalize_request_payload(payload)
    return xem_truoc_phan_bo_fefo(payload=service_payload)


@router.post("/tao-hoa-don", status_code=status.HTTP_201_CREATED)
@router.post("/hoa-don", status_code=status.HTTP_201_CREATED)
@router.post("/checkout", status_code=status.HTTP_201_CREATED)
@router.post("/", status_code=status.HTTP_201_CREATED)
def tao_hoa_don_ban_hang(
    payload: TaoHoaDonRequest,
    current_user=Depends(get_current_user),
):
    service_payload = _normalize_request_payload(payload)
    return xu_ly_ban_hang_fefo(payload=service_payload, current_user=current_user)


@router.get("/hoa-don")
@router.get("/")
def danh_sach_hoa_don(
    limit: int = Query(default=50, ge=1, le=500),
    tu_ngay: Optional[str] = Query(default=None),
    den_ngay: Optional[str] = Query(default=None),
    tu_khoa: Optional[str] = Query(default=None),
    current_user=Depends(get_current_user),
):
    return lay_danh_sach_hoa_don(
        limit=limit,
        tu_ngay=tu_ngay,
        den_ngay=den_ngay,
        tu_khoa=tu_khoa,
    )


@router.get("/hoa-don/{ma_hd}")
@router.get("/{ma_hd}")
def chi_tiet_hoa_don(
    ma_hd: int,
    current_user=Depends(get_current_user),
):
    return lay_chi_tiet_hoa_don(ma_hd=ma_hd)


@router.get("/khach-hang/tra-cuu")
def tim_khach_hang(
    so_dien_thoai: str = Query(default=""),
    current_user=Depends(get_current_user),
):
    return tra_cuu_khach_hang(so_dien_thoai=so_dien_thoai)