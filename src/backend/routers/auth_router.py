from fastapi import APIRouter
from pydantic import BaseModel
from services.auth_service import dang_nhap_nguoi_dung

router = APIRouter(prefix="/api/auth", tags=["Xác thực người dùng"])


class LoginRequest(BaseModel):
    TenDangNhap: str
    MatKhau: str


@router.post("/login")
def login(data: LoginRequest):
    result = dang_nhap_nguoi_dung(data.TenDangNhap.strip(), data.MatKhau)
    return {
        "success": True,
        "message": "Đăng nhập thành công!",
        "access_token": result["access_token"],
        "token": result["token"],
        "user": result["user"],
    }
