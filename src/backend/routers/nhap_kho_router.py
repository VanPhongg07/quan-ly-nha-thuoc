from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from services.nhap_kho_service import get_tat_ca_lo_thuoc, xu_ly_nhap_kho

router = APIRouter(prefix="/api/nhap-kho", tags=["Quản lý Nhập kho & Lô thuốc"])

class ChiTietNhapItem(BaseModel):
    MaThuoc: int
    SoLo: str
    NgaySanXuat: Optional[str] = None
    HanSuDung: str
    SoLuong: int
    GiaNhap: float

class PhieuNhapRequest(BaseModel):
    MaNCC: int
    ChiTiet: List[ChiTietNhapItem]

@router.get("/lo-thuoc")
def danh_sach_lo():
    return {"success": True, "data": get_tat_ca_lo_thuoc()}

@router.post("/")
def tao_phieu_nhap(data: PhieuNhapRequest):
    ma_nd = 1
    chi_tiet_dict = [item.model_dump() for item in data.ChiTiet]
    ket_qua = xu_ly_nhap_kho(data.MaNCC, ma_nd, chi_tiet_dict)
    return {"success": True, "message": "Nhập kho thành công!", "data": ket_qua}