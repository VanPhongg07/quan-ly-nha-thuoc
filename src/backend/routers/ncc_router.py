from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from middlewares.auth_middleware import get_current_user, require_roles
from services import ncc_service

router = APIRouter(prefix="/api/nha-cung-cap", tags=["Quản lý Nhà Cung Cấp"])

class NhaCungCapSchema(BaseModel):
    TenNCC: str
    SoDienThoai: str
    DiaChi: str

@router.get("", dependencies=[Depends(get_current_user)])
def get_ncc():
    return {"success": True, "data": ncc_service.list_ncc()}

@router.post("", dependencies=[Depends(require_roles(["QuanLy", "ThuKho"]))])
def post_ncc(body: NhaCungCapSchema):
    ncc_service.add_ncc(body.model_dump())
    return {"success": True, "message": "Thêm nhà cung cấp thành công"}

@router.put("/{ma_ncc}", dependencies=[Depends(require_roles(["QuanLy", "ThuKho"]))])
def put_ncc(ma_ncc: int, body: NhaCungCapSchema):
    if not ncc_service.edit_ncc(ma_ncc, body.model_dump()):
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà cung cấp")
    return {"success": True, "message": "Cập nhật thành công"}

@router.delete("/{ma_ncc}", dependencies=[Depends(require_roles(["QuanLy"]))])
def delete_ncc(ma_ncc: int):
    if not ncc_service.remove_ncc(ma_ncc):
        raise HTTPException(status_code=404, detail="Không tìm thấy nhà cung cấp")
    return {"success": True, "message": "Đã xóa nhà cung cấp"}