from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from services import khach_hang_service
from services.khach_hang_service import CustomerNotFoundError

router = APIRouter(prefix="/api/khach-hang", tags=["Khách hàng"])


class KhachHangPayloadModel(BaseModel):
    hoTen: str = Field(..., min_length=1, max_length=100)
    soDienThoai: str = Field(..., min_length=8, max_length=20)
    diaChi: Optional[str] = Field(default=None, max_length=255)
    namSinh: Optional[int] = Field(default=None, ge=1900, le=2100)
    gioiTinh: Optional[str] = Field(default=None, max_length=10)
    ghiChuDiUng: Optional[str] = Field(default=None, max_length=255)
    ghiChuYTe: Optional[str] = Field(default=None, max_length=255)


def _handle_service(fn, *args):
    try:
        return fn(*args)
    except CustomerNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("")
def list_khach_hang(q: Optional[str] = Query(default=None, description="Tìm theo tên, SĐT hoặc địa chỉ")):
    """Danh sách và tìm kiếm khách hàng thân thiết."""
    data = _handle_service(khach_hang_service.danh_sach_va_tim_kiem_khach_hang, q)
    return {"success": True, "data": data}


@router.get("/search")
def search_khach_hang(q: str = Query(default="", description="Từ khóa tìm kiếm")):
    """Tìm kiếm khách hàng theo họ tên, số điện thoại hoặc địa chỉ."""
    data = _handle_service(khach_hang_service.danh_sach_va_tim_kiem_khach_hang, q)
    return {"success": True, "data": data}


@router.get("/phone/{so_dien_thoai}")
def get_khach_hang_by_phone(so_dien_thoai: str):
    """Tra cứu nhanh khách hàng tại quầy POS theo số điện thoại."""
    data = _handle_service(khach_hang_service.tim_khach_hang_theo_sdt, so_dien_thoai)
    return {"success": True, "data": data}


@router.get("/{ma_kh}/lich-su")
def get_lich_su_khach_hang(ma_kh: int):
    """Truy xuất lịch sử hóa đơn và chi tiết danh sách thuốc đã mua theo MaKH."""
    data = _handle_service(khach_hang_service.lay_lich_su_mua_hang, ma_kh)
    return {"success": True, "data": data}


@router.get("/{ma_kh}/hoa-don/{ma_hd}")
def get_chi_tiet_hoa_don_khach_hang(ma_kh: int, ma_hd: int):
    """Xem chi tiết đơn thuốc cũ cụ thể của một khách hàng."""
    data = _handle_service(
        khach_hang_service.lay_chi_tiet_hoa_don_khach_hang, ma_kh, ma_hd
    )
    return {"success": True, "data": data}


@router.get("/thong-ke")
def get_thong_ke_khach_hang():
    """Thống kê tổng số khách hàng thân thiết và số hồ sơ có cảnh báo dị ứng."""
    data = _handle_service(khach_hang_service.thong_ke_khach_hang)
    return {"success": True, "data": data}


@router.get("/{ma_kh}")
def get_khach_hang(ma_kh: int):
    """Lấy chi tiết khách hàng theo mã."""
    data = _handle_service(khach_hang_service.lay_khach_hang_theo_id, ma_kh)
    return {"success": True, "data": data}


@router.post("", status_code=201)
def create_khach_hang(payload: KhachHangPayloadModel):
    """Thêm mới khách hàng thân thiết (kiểm tra trùng số điện thoại)."""
    data = _handle_service(khach_hang_service.tao_khach_hang, payload.model_dump())
    return {"success": True, "message": "Thêm khách hàng thành công", "data": data}


@router.put("/{ma_kh}")
def update_khach_hang(ma_kh: int, payload: KhachHangPayloadModel):
    """Cập nhật thông tin khách hàng thân thiết."""
    data = _handle_service(
        khach_hang_service.cap_nhat_khach_hang, ma_kh, payload.model_dump()
    )
    return {"success": True, "message": "Cập nhật khách hàng thành công", "data": data}


@router.delete("/{ma_kh}")
def delete_khach_hang(ma_kh: int):
    """Xóa hồ sơ khách hàng nếu chưa phát sinh hóa đơn."""
    data = _handle_service(khach_hang_service.xoa_khach_hang, ma_kh)
    return {"success": True, "message": "Xóa khách hàng thành công", "data": data}
