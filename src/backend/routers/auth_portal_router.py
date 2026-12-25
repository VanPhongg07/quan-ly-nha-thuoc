from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, model_validator

from deps.auth_deps import create_access_token, verify_password
from config.database import db_session

router = APIRouter(prefix="/api/auth", tags=["Auth Auto-Role"])


class AutoLoginReq(BaseModel):
    identifier: str | None = None
    password: str | None = None
    username: str | None = None
    TenDangNhap: str | None = None
    MatKhau: str | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_login_fields(cls, data):
        if isinstance(data, dict):
            normalized = dict(data)
            normalized.setdefault("identifier", normalized.get("username") or normalized.get("TenDangNhap"))
            normalized.setdefault("password", normalized.get("MatKhau"))
            return normalized
        return data


def _get_db():
    with db_session() as conn:
        yield conn


@router.post("/login")
def auto_login(req: AutoLoginReq, db: Any = Depends(_get_db)):
    ident = (req.identifier or "").strip()
    password = req.password or ""
    if not ident or not password:
        raise HTTPException(status_code=422, detail="Vui lòng nhập tên đăng nhập và mật khẩu.")

    # 1. Thử tài khoản nội bộ (Admin / Quản lý / Nhân viên)
    cursor = db.cursor()
    staff = cursor.execute(
        """
            SELECT MaND, TenDangNhap, MatKhauHash, HoTen, VaiTro, TrangThai
            FROM NguoiDung
            WHERE TenDangNhap = ?
        """,
        (ident,),
    ).fetchone()

    if staff:
        if not staff[5] or not verify_password(password, staff[2] or ""):
            raise HTTPException(status_code=401, detail="Sai tài khoản hoặc mật khẩu.")

        vai_tro = staff[4]
        is_admin = vai_tro in ("Admin", "QuanLy")
        redirect = "/frontend/pages/admin_dashboard.html" if is_admin else "/frontend/index.html"
        view_role = "admin" if is_admin else "nhan_vien"

        token = create_access_token({"sub_nd": staff[0], "role": vai_tro, "name": staff[3]})
        return {
            "access_token": token,
            "token_type": "bearer",
            "view_role": view_role,
            "user": {
                "MaND": staff[0],
                "TenDangNhap": staff[1],
                "HoTen": staff[3],
                "VaiTro": vai_tro,
            },
            "redirect": redirect,
        }

    # 2. Thử tài khoản khách hàng (theo SĐT)
    kh = cursor.execute(
        """
            SELECT MaKH, HoTen, SoDienThoai, MatKhauHash, DiemTichLuy
            FROM KhachHang
            WHERE SoDienThoai = ?
        """,
        (ident,),
    ).fetchone()

    if kh and verify_password(password, kh[3] or ""):
        token = create_access_token({"sub_kh": kh[0], "role": "KhachHang", "name": kh[1]})
        return {
            "access_token": token,
            "token_type": "bearer",
            "view_role": "khach_hang",
            "user": {
                "MaKH": kh[0],
                "HoTen": kh[1],
                "SoDienThoai": kh[2],
                "VaiTro": "KhachHang",
                "DiemTichLuy": kh[4],
            },
            "redirect": "/frontend/pages/khach_hang_diem.html",
        }

    raise HTTPException(status_code=401, detail="Sai tài khoản/số điện thoại hoặc mật khẩu.")