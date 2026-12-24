from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from middlewares.auth_middleware import get_current_user, require_roles
from services.ncc_service import cap_nhat_ncc, get_ds_ncc, tao_ncc_moi, xoa_ncc_theo_ma

router = APIRouter(prefix="/api/nha-cung-cap", tags=["Quản lý nhà cung cấp"])


class NCCPayload(BaseModel):
    TenNCC: str
    SoDienThoai: Optional[str] = None
    DiaChi: Optional[str] = None


@router.get("/")
def danh_sach_ncc(user=Depends(get_current_user)):
    return {"success": True, "data": get_ds_ncc()}


@router.post("/")
def them_moi_ncc(data: NCCPayload, user=Depends(require_roles(["QuanLy"]))):
    created = tao_ncc_moi(data.TenNCC, data.SoDienThoai, data.DiaChi)
    return {"success": True, "message": "Thêm nhà cung cấp thành công!", "data": created}


@router.put("/{ma_ncc}")
def cap_nhat_thong_tin_ncc(
    ma_ncc: int,
    data: NCCPayload,
    user=Depends(require_roles(["QuanLy"])),
):
    updated = cap_nhat_ncc(ma_ncc, data.TenNCC, data.SoDienThoai, data.DiaChi)
    return {"success": True, "message": "Cập nhật nhà cung cấp thành công!", "data": updated}


@router.delete("/{ma_ncc}")
def xoa_mot_ncc(ma_ncc: int, user=Depends(require_roles(["QuanLy"]))):
    deleted = xoa_ncc_theo_ma(ma_ncc)
    return {"success": True, "message": "Xóa nhà cung cấp thành công!", "data": deleted}
