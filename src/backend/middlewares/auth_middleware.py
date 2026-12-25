import os
from typing import Any, Dict, List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

security = HTTPBearer(auto_error=False)

SECRET_KEY = (
    os.getenv("JWT_SECRET")
    or os.getenv("JWT_SECRET_KEY")
    or os.getenv("SECRET_KEY")
    or "qlnhathuoc-change-this-secret-in-prod"
)
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


def _decode_token(token: str) -> Dict[str, Any]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if not isinstance(payload, dict):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Payload token không hợp lệ.",
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token xác thực không hợp lệ.",
        )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu Bearer token trong header Authorization.",
        )

    payload = _decode_token(credentials.credentials)

    raw_ma_nd = payload.get("MaND") or payload.get("user_id") or payload.get("id")
    if raw_ma_nd is None and str(payload.get("sub", "")).isdigit():
        raw_ma_nd = int(payload["sub"])

    try:
        ma_nd: Optional[int] = int(raw_ma_nd) if raw_ma_nd is not None else None
    except (TypeError, ValueError):
        ma_nd = None

    ten_dang_nhap = (
        payload.get("TenDangNhap")
        or payload.get("username")
        or (str(payload.get("sub")) if payload.get("sub") is not None else "")
    )
    vai_tro = payload.get("VaiTro") or payload.get("role") or "DuocSi"
    ho_ten = payload.get("HoTen") or payload.get("full_name") or ten_dang_nhap

    return {
        "MaND": ma_nd,
        "TenDangNhap": ten_dang_nhap,
        "HoTen": ho_ten,
        "VaiTro": vai_tro,
        "raw": payload,
    }


def require_roles(allowed_roles: List[str]):
    def _role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        role = current_user.get("VaiTro")
        if role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền thực hiện thao tác này.",
            )
        return current_user

    return _role_checker
