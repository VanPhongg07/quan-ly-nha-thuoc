import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

try:
    import bcrypt  # type: ignore
except Exception:
    bcrypt = None

try:
    import jwt  # PyJWT
except Exception:
    jwt = None

SECRET_KEY = os.getenv("JWT_SECRET_KEY") or os.getenv("JWT_SECRET") or os.getenv("SECRET_KEY") or "qlnhathuoc-change-this-secret-in-prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 12

bearer_scheme = HTTPBearer(auto_error=False)

try:
    from services.auth_service import verify_access_token as _verify_token  # type: ignore
except Exception:
    _verify_token = None


def hash_password(plain_password: str) -> str:
    if bcrypt is None:
        raise RuntimeError("Thiếu thư viện bcrypt. Hãy cài: pip install bcrypt")
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    if not hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        return plain_password == hashed_password
    if bcrypt is None:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(payload: Dict[str, Any], expires_hours: int = ACCESS_TOKEN_EXPIRE_HOURS) -> str:
    if jwt is None:
        raise RuntimeError("Thiếu thư viện PyJWT. Hãy cài: pip install PyJWT")
    exp = datetime.now(timezone.utc) + timedelta(hours=expires_hours)
    data = {**payload, "exp": exp}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    x_dev_bypass: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """Xác thực JWT thật. Không còn đọc X-Role / X-User-Id từ header để tránh giả mạo."""
    if not creds or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu Bearer token. Vui lòng đăng nhập.",
        )

    token = creds.credentials.strip()

    if callable(_verify_token):
        user = _verify_token(token)
        if not user:
            raise HTTPException(status_code=401, detail="Token không hợp lệ hoặc đã hết hạn.")
        return {
            "MaND": user.get("MaND") or user.get("id"),
            "MaKH": user.get("MaKH"),
            "VaiTro": user.get("VaiTro") or user.get("role"),
            "HoTen": user.get("HoTen") or "",
        }

    if jwt is None:
        raise HTTPException(status_code=500, detail="Máy chủ thiếu PyJWT để xác thực token.")

    try:
        claims = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except Exception:
        raise HTTPException(status_code=401, detail="Token không hợp lệ hoặc đã hết hạn.")

    return {
        "MaND": claims.get("sub_nd") or claims.get("MaND"),
        "MaKH": claims.get("sub_kh") or claims.get("MaKH"),
        "VaiTro": claims.get("role") or claims.get("VaiTro"),
        "HoTen": claims.get("name") or "",
    }


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("VaiTro") not in ("Admin", "QuanLy"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Admin/Quản lý mới có quyền quản lý danh mục, đơn hàng và doanh thu ca.",
        )
    return user


def require_staff_or_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if user.get("VaiTro") not in ("Admin", "QuanLy", "DuocSi", "ThuKho", "NhanVien"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản không có quyền truy cập quầy bán hàng.",
        )
    return user