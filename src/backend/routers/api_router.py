from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from services import ban_hang_service, canh_bao_service, nhap_kho_service

router = APIRouter(prefix="/api")


class ChiTietNhapModel(BaseModel):
    maThuoc: int = Field(..., gt=0)
    soLo: str = Field(..., min_length=1, max_length=50)
    ngaySanXuat: date
    hanSuDung: date
    soLuongNhap: int = Field(..., gt=0)
    donViNhap: Optional[str] = Field(default=None, max_length=30)
    donGiaNhap: float = Field(..., ge=0)


class PhieuNhapRequestModel(BaseModel):
    maNCC: int = Field(..., gt=0)
    maND: int = Field(..., gt=0)
    ghiChu: Optional[str] = Field(default=None, max_length=255)
    chiTietNhap: list[ChiTietNhapModel] = Field(..., min_length=1)


class ChiTietBanModel(BaseModel):
    maThuoc: int = Field(..., gt=0)
    soLuongMua: int = Field(..., gt=0)
    donViBan: Optional[str] = Field(default=None, max_length=30)
    heSoQuyDoi: Optional[int] = Field(default=None, ge=1)
    donGia: Optional[float] = Field(default=None, ge=0)


class HoaDonRequestModel(BaseModel):
    maKH: Optional[int] = Field(default=None, gt=0)
    maND: int = Field(..., gt=0)
    thongTinDonBacSi: Optional[str] = Field(default=None, max_length=255)
    chiTietBan: list[ChiTietBanModel] = Field(..., min_length=1)


@router.get("/canh-bao/het-han")
def get_het_han(soNgay: int = Query(default=30, ge=1)):
    try:
        return {"success": True, "data": canh_bao_service.lay_thuoc_sap_het_han(soNgay)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/canh-bao/ton-thap")
def get_ton_thap():
    try:
        return {"success": True, "data": canh_bao_service.lay_thuoc_ton_kho_thap()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/phieu-nhap")
def post_phieu_nhap(req: PhieuNhapRequestModel):
    """Tạo phiếu nhập kho, quy đổi đơn vị nhỏ nhất và khởi tạo lô thuốc mới."""
    try:
        result = nhap_kho_service.tao_phieu_nhap(
            req.maNCC,
            req.maND,
            [item.model_dump() for item in req.chiTietNhap],
            req.ghiChu,
        )
        return {"success": True, "message": "Nhập kho thành công", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/hoa-don/du-kien-fefo")
def get_du_kien_fefo(
    maThuoc: int = Query(..., gt=0),
    soLuongMua: int = Query(..., gt=0),
    donViBan: Optional[str] = Query(default=None, max_length=30),
):
    """Xem trước phân bổ lô xuất kho theo nguyên tắc FEFO mà không trừ tồn kho."""
    try:
        data = ban_hang_service.xem_truoc_xuat_kho_fefo(maThuoc, soLuongMua, donViBan)
        return {"success": True, "data": data}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/hoa-don")
def post_hoa_don(req: HoaDonRequestModel):
    """Tạo hóa đơn bán hàng và xuất kho tự động theo nguyên tắc FEFO."""
    try:
        result = ban_hang_service.tao_hoa_don_fefo(
            req.maKH,
            req.maND,
            [item.model_dump() for item in req.chiTietBan],
            req.thongTinDonBacSi,
        )
        return {"success": True, "message": "Tạo hóa đơn thành công", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))