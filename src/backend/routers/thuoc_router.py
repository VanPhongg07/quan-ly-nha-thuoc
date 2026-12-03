from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from middlewares.auth_middleware import get_current_user, require_roles
from services import thuoc_service

router = APIRouter(prefix="/api/thuoc", tags=["Quản lý Thuốc"])

class ThuocSchema(BaseModel):
    MaVach: str
    TenThuoc: str
    HoatChat: str
    DonViNhap: str
    DonViBanLe: str
    TyLeQuyDoi: int
    GiaBanLe: float
    TonToiThieu: int
    LaThuocKeDon: bool

@router.get("")
def get_thuoc(keyword: str = "", current_user: dict = Depends(get_current_user)):
    return {"success": True, "data": thuoc_service.list_thuoc(keyword)}

@router.post("", dependencies=[Depends(require_roles(["QuanLy"]))])
def post_thuoc(body: ThuocSchema):
    try:
        thuoc_service.add_thuoc(body.model_dump())
        return {"success": True, "message": "Thêm thuốc thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{ma_thuoc}", dependencies=[Depends(require_roles(["QuanLy"]))])
def put_thuoc(ma_thuoc: int, body: ThuocSchema):
    try:
        updated = thuoc_service.edit_thuoc(ma_thuoc, body.model_dump())
        if not updated:
            raise HTTPException(status_code=404, detail="Không tìm thấy thuốc")
        return {"success": True, "message": "Cập nhật thuốc thành công"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{ma_thuoc}", dependencies=[Depends(require_roles(["QuanLy"]))])
def delete_thuoc(ma_thuoc: int):
    deleted = thuoc_service.remove_thuoc(ma_thuoc)
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy thuốc")
    return {"success": True, "message": "Đã xóa thuốc"}