from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from middlewares.auth_middleware import get_current_user, require_roles
from services.thuoc_service import cap_nhat_thuoc, get_ds_thuoc, tao_thuoc_moi, xoa_thuoc_theo_ma

router = APIRouter(prefix="/api/thuoc", tags=["Quản lý danh mục thuốc"])


class ThuocPayload(BaseModel):
    TenThuoc: str
    DonViTinh: str
    GiaBan: float
    HoatChat: Optional[str] = None


@router.get("/")
def danh_sach_thuoc(user=Depends(get_current_user)):
    return {"success": True, "data": get_ds_thuoc()}


@router.post("/")
def them_moi_thuoc(data: ThuocPayload, user=Depends(require_roles(["QuanLy"]))):
    created = tao_thuoc_moi(data.TenThuoc, data.DonViTinh, data.GiaBan, data.HoatChat)
    return {"success": True, "message": "Thêm thuốc thành công!", "data": created}


@router.put("/{ma_thuoc}")
def cap_nhat_thong_tin_thuoc(
    ma_thuoc: int,
    data: ThuocPayload,
    user=Depends(require_roles(["QuanLy"])),
):
    updated = cap_nhat_thuoc(ma_thuoc, data.TenThuoc, data.DonViTinh, data.GiaBan, data.HoatChat)
    return {"success": True, "message": "Cập nhật thuốc thành công!", "data": updated}


@router.delete("/{ma_thuoc}")
def xoa_mot_thuoc(ma_thuoc: int, user=Depends(require_roles(["QuanLy"]))):
    deleted = xoa_thuoc_theo_ma(ma_thuoc)
    return {"success": True, "message": "Xóa thuốc thành công!", "data": deleted}
