import os
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from dotenv import load_dotenv
from dal.nguoi_dung_dal import get_user_by_username

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET", "qlnhathuoc_secret_key_2026")
JWT_ALGORITHM = "HS256"

def authenticate_user(ten_dang_nhap: str, mat_khau: str):
    user = get_user_by_username(ten_dang_nhap)
    if not user:
        return None

    is_valid = bcrypt.checkpw(
        mat_khau.encode("utf-8"),
        user["MatKhauHash"].encode("utf-8")
    )
    if not is_valid:
        return None

    payload = {
        "MaND": user["MaND"],
        "HoTen": user["HoTen"],
        "VaiTro": user["VaiTro"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=8)
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "MaND": user["MaND"],
            "HoTen": user["HoTen"],
            "VaiTro": user["VaiTro"]
        }
    }