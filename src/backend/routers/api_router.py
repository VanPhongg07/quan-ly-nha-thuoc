from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from services import canh_bao_service, ban_hang_service

router = APIRouter(prefix="/api")


class ChiTietBanModel(BaseModel):
    maThuoc: int
    soLuongMua: int
    donViBan: str
    heSoQuyDoi: int = 1
    donGia: float


class HoaDonRequestModel(BaseModel):
    maKH: int
    maND: int
    chiTietBan: list[ChiTietBanModel]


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


@router.post("/hoa-don")
def post_hoa_don(req: HoaDonRequestModel):
    try:
        items = [
            {
                "MaThuoc": item.maThuoc,
                "SoLuongBan": item.soLuongMua * max(1, item.heSoQuyDoi),
                "DonGiaBan": item.donGia,
            }
            for item in req.chiTietBan
        ]
        ket_qua = ban_hang_service.xu_ly_ban_hang_fefo(
            payload={"MaKH": req.maKH, "items": items},
            MaND=req.maND,
        )
        return {"success": True, "message": "Tạo hóa đơn thành công", "maHD": ket_qua["MaHD"], "data": ket_qua}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))