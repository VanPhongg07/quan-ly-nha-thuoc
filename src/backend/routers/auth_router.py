from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from services.auth_service import authenticate_user

router = APIRouter(prefix="/api/auth", tags=["Xác thực & Phân quyền"])

class LoginRequest(BaseModel):
    TenDangNhap: str
    MatKhau: str

@router.post("/login")
def login(data: LoginRequest):
    result = authenticate_user(data.TenDangNhap, data.MatKhau)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tên đăng nhập hoặc mật khẩu"
        )
    return {"success": True, **result}