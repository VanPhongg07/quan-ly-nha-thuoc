import os
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import HTTPException, status

try:
    import bcrypt
except ImportError:
    bcrypt = None

from dal.auth_dal import tim_nguoi_dung_theo_ten

SECRET_KEY = os.getenv("JWT_SECRET_KEY") or os.getenv("JWT_SECRET") or os.getenv("SECRET_KEY") or "qlnhathuoc-change-this-secret-in-prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480


def _verify_password(plain_password: str, stored_hash: str) -> bool:
    if not stored_hash:
        return False
    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")) and bcrypt is not None:
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_hash.encode("utf-8"),
            )
        except ValueError:
            return False
    return plain_password == stored_hash


def _create_access_token(user_record: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_record["MaND"]),
        "MaND": int(user_record["MaND"]),
        "TenDangNhap": user_record["TenDangNhap"],
        "HoTen": user_record["HoTen"],
        "VaiTro": user_record["VaiTro"],
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def dang_nhap_nguoi_dung(ten_dang_nhap: str, mat_khau: str):
    username = (ten_dang_nhap or "").strip()
    user = tim_nguoi_dung_theo_ten(username)
    if (
        not user
        or not user.get("TrangThai", True)
        or not _verify_password(mat_khau, user.get("MatKhauHash", ""))
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tên đăng nhập hoặc mật khẩu.",
        )

    token = _create_access_token(user)
    safe_user = {
        "MaND": user["MaND"],
        "TenDangNhap": user["TenDangNhap"],
        "HoTen": user["HoTen"],
        "VaiTro": user["VaiTro"],
    }
    return {"access_token": token, "token": token, "user": safe_user}
