from datetime import date, datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from deps.auth_deps import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    require_staff_or_admin,
    verify_password,
)
from config.database import db_session

router = APIRouter(tags=["RBAC, FEFO POS, Admin & Loyalty"])


def _get_db():
    with db_session() as conn:
        yield conn


def _xac_dinh_ca(dt: datetime) -> str:
    h = dt.hour
    if 6 <= h < 14:
        return "CaSang"
    if 14 <= h < 22:
        return "CaChieu"
    return "CaDem"


# --- Schemas ---
class ThuocCreateUpdate(BaseModel):
    MaVach: Optional[str] = None
    TenThuoc: str
    HoatChat: str
    DonViNhap: str = "Hộp"
    DonViBanLe: str = "Viên"
    TyLeQuyDoi: int = Field(1, ge=1)
    GiaBanLe: float = Field(..., gt=0)
    TonToiThieu: int = Field(50, ge=0)
    LaThuocKeDon: bool = False
    TrangThai: bool = True


class DongMuaFEFO(BaseModel):
    MaThuoc: int
    SoLuongBan: int = Field(..., gt=0)


class KhachHangMuaReq(BaseModel):
    HoTen: Optional[str] = None
    SoDienThoai: Optional[str] = None
    MatKhau: Optional[str] = None
    GhiChuYTe: Optional[str] = None
    TaoTaiKhoanMoi: bool = True
    DiemSuDung: int = Field(0, ge=0)  # 1 điểm = 1.000đ giảm trừ


class BanHangFEFOMoiReq(BaseModel):
    ThongTinDonBacSi: Optional[str] = None
    ChiTiet: List[DongMuaFEFO]
    KhachHang: Optional[KhachHangMuaReq] = None


class KhachHangAuthReq(BaseModel):
    SoDienThoai: str
    MatKhau: str
    HoTen: Optional[str] = None
    GhiChuYTe: Optional[str] = None


# --- 1. Admin: Thêm / Sửa / Ẩn-Xóa sản phẩm ---
@router.post("/api/admin/thuoc", dependencies=[Depends(require_admin)])
def admin_them_thuoc(payload: ThuocCreateUpdate, db: Any = Depends(_get_db)):
    row = db.execute(
        text("""
            INSERT INTO Thuoc (
                MaVach, TenThuoc, HoatChat, DonViNhap, DonViBanLe,
                TyLeQuyDoi, GiaBanLe, TonToiThieu, LaThuocKeDon, TrangThai
            )
            OUTPUT INSERTED.MaThuoc
            VALUES (
                :MaVach, :TenThuoc, :HoatChat, :DonViNhap, :DonViBanLe,
                :TyLeQuyDoi, :GiaBanLe, :TonToiThieu, :LaThuocKeDon, :TrangThai
            )
        """),
        payload.model_dump(),
    ).fetchone()
    db.commit()
    return {"MaThuoc": row[0], "message": "Đã thêm sản phẩm."}


@router.put("/api/admin/thuoc/{ma_thuoc}", dependencies=[Depends(require_admin)])
def admin_sua_thuoc(ma_thuoc: int, payload: ThuocCreateUpdate, db: Any = Depends(_get_db)):
    params = payload.model_dump()
    params["MaThuoc"] = ma_thuoc
    res = db.execute(
        text("""
            UPDATE Thuoc SET
                MaVach = :MaVach,
                TenThuoc = :TenThuoc,
                HoatChat = :HoatChat,
                DonViNhap = :DonViNhap,
                DonViBanLe = :DonViBanLe,
                TyLeQuyDoi = :TyLeQuyDoi,
                GiaBanLe = :GiaBanLe,
                TonToiThieu = :TonToiThieu,
                LaThuocKeDon = :LaThuocKeDon,
                TrangThai = :TrangThai
            WHERE MaThuoc = :MaThuoc
        """),
        params,
    )
    db.commit()
    if (res.rowcount or 0) == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    return {"message": "Đã cập nhật sản phẩm."}


@router.delete("/api/admin/thuoc/{ma_thuoc}", dependencies=[Depends(require_admin)])
def admin_xoa_thuoc(ma_thuoc: int, db: Any = Depends(_get_db)):
    res = db.execute(
        text("UPDATE Thuoc SET TrangThai = 0 WHERE MaThuoc = :MaThuoc"),
        {"MaThuoc": ma_thuoc},
    )
    db.commit()
    if (res.rowcount or 0) == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    return {"message": "Đã ẩn/gỡ sản phẩm khỏi danh mục."}


# --- 2. Admin: Đơn hàng đã bán & Doanh thu theo ngày / từng ca ---
@router.get("/api/admin/don-hang", dependencies=[Depends(require_admin)])
def admin_don_hang(
    ngay: Optional[date] = Query(default=None),
    ca: Optional[str] = Query(default=None),
    db: Any = Depends(_get_db),
):
    sql = """
        SELECT h.MaHD, h.NgayLap, h.CaLamViec, h.TongTien, h.DiemCong,
               nd.HoTen AS NhanVienBan,
               kh.HoTen AS TenKhachHang, kh.SoDienThoai, kh.DiemTichLuy
        FROM HoaDon h
        JOIN NguoiDung nd ON h.MaND = nd.MaND
        LEFT JOIN KhachHang kh ON h.MaKH = kh.MaKH
        WHERE 1=1
    """
    params: dict = {}
    if ngay:
        sql += " AND CAST(h.NgayLap AS DATE) = :ngay"
        params["ngay"] = ngay
    if ca:
        sql += " AND h.CaLamViec = :ca"
        params["ca"] = ca
    sql += " ORDER BY h.NgayLap DESC"
    rows = [dict(r._mapping) for r in db.execute(text(sql), params).fetchall()]
    return {"items": rows}


@router.get("/api/admin/doanh-thu-ca", dependencies=[Depends(require_admin)])
def admin_doanh_thu_ca(
    ngay: date = Query(default_factory=date.today),
    db: Any = Depends(_get_db),
):
    theo_ca = [
        dict(r._mapping)
        for r in db.execute(
            text("""
                SELECT
                    CaLamViec,
                    COUNT(MaHD) AS SoDonHang,
                    COALESCE(SUM(TongTien), 0) AS DoanhThu
                FROM HoaDon
                WHERE CAST(NgayLap AS DATE) = :ngay
                GROUP BY CaLamViec
                ORDER BY CaLamViec
            """),
            {"ngay": ngay},
        ).fetchall()
    ]
    return {
        "ngay": str(ngay),
        "tong_don_hang": sum(int(x["SoDonHang"] or 0) for x in theo_ca),
        "tong_doanh_thu_ngay": sum(float(x["DoanhThu"] or 0) for x in theo_ca),
        "theo_ca": theo_ca,
    }


# --- 3. POS FEFO + Tạo tài khoản KH + Tích/Đổi điểm ---
@router.post("/api/pos/ban-hang-fefo")
def ban_hang_fefo_tich_diem(
    req: BanHangFEFOMoiReq,
    user: dict[str, Any] = Depends(require_staff_or_admin),
    db: Any = Depends(_get_db),
):
    if not req.ChiTiet:
        raise HTTPException(status_code=400, detail="Giỏ hàng trống.")

    now = datetime.now()
    ca = _xac_dinh_ca(now)
    ma_nd = user.get("MaND")
    if not ma_nd:
        raise HTTPException(status_code=403, detail="Cần tài khoản nhân viên/quản lý để lập hóa đơn.")

    try:
        # 1. Tìm hoặc tạo tài khoản khách hàng (bcrypt)
        ma_kh: Optional[int] = None
        diem_hien_tai = 0
        if req.KhachHang and req.KhachHang.SoDienThoai:
            sdt = req.KhachHang.SoDienThoai.strip()
            kh_row = db.execute(
                text("SELECT MaKH, DiemTichLuy FROM KhachHang WHERE SoDienThoai = :sdt"),
                {"sdt": sdt},
            ).fetchone()
            if kh_row:
                ma_kh = kh_row[0]
                diem_hien_tai = int(kh_row[1] or 0)
            elif req.KhachHang.TaoTaiKhoanMoi:
                raw_pwd = (req.KhachHang.MatKhau or sdt).strip()
                pwd_hash = hash_password(raw_pwd)
                ins = db.execute(
                    text("""
                        INSERT INTO KhachHang (HoTen, SoDienThoai, GhiChuYTe, MatKhauHash, DiemTichLuy)
                        OUTPUT INSERTED.MaKH
                        VALUES (:HoTen, :SoDienThoai, :GhiChuYTe, :MatKhauHash, 0)
                    """),
                    {
                        "HoTen": (req.KhachHang.HoTen or f"Khách {sdt[-4:]}").strip(),
                        "SoDienThoai": sdt,
                        "GhiChuYTe": req.KhachHang.GhiChuYTe,
                        "MatKhauHash": pwd_hash,
                    },
                ).fetchone()
                ma_kh = ins[0]

        # 2. Tính tổng tiền & phân bổ lô theo FEFO (chỉ ConHan & chưa hết hạn)
        tong_goc = 0.0
        phan_bo_lo = []
        for dong in req.ChiTiet:
            thuoc = db.execute(
                text("""
                    SELECT MaThuoc, TenThuoc, GiaBanLe, LaThuocKeDon, TrangThai
                    FROM Thuoc WHERE MaThuoc = :id
                """),
                {"id": dong.MaThuoc},
            ).fetchone()
            if not thuoc or not thuoc[4]:
                raise HTTPException(status_code=404, detail=f"Thuốc {dong.MaThuoc} không khả dụng.")
            if thuoc[3] and not (req.ThongTinDonBacSi or "").strip():
                raise HTTPException(status_code=400, detail=f"{thuoc[1]} là thuốc kê đơn, cần thông tin đơn bác sĩ.")

            gia_ban = float(thuoc[2])
            tong_goc += dong.SoLuongBan * gia_ban

            can_lay = dong.SoLuongBan
            lots = db.execute(
                text("""
                    SELECT MaLo, SoLuongTon
                    FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                    WHERE MaThuoc = :MaThuoc
                      AND TrangThai = N'ConHan'
                      AND HanSuDung >= CAST(GETDATE() AS DATE)
                      AND SoLuongTon > 0
                    ORDER BY HanSuDung ASC, MaLo ASC
                """),
                {"MaThuoc": dong.MaThuoc},
            ).fetchall()

            for ma_lo, ton in lots:
                if can_lay <= 0:
                    break
                lay = min(can_lay, int(ton))
                phan_bo_lo.append((ma_lo, lay, gia_ban))
                can_lay -= lay

            if can_lay > 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"Không đủ lô ConHan FEFO cho thuốc {thuoc[1]} (thiếu {can_lay}).",
                )

        # 3. Đổi điểm nếu có (1 điểm = 1.000đ)
        diem_dung = 0
        giam_gia = 0.0
        if ma_kh and req.KhachHang and req.KhachHang.DiemSuDung > 0:
            diem_dung = min(req.KhachHang.DiemSuDung, diem_hien_tai)
            giam_gia = min(float(diem_dung * 1000), tong_goc)
            diem_dung = int(giam_gia // 1000)

        tong_thanh_toan = max(0.0, tong_goc - giam_gia)
        diem_cong = int(tong_thanh_toan // 10000) if ma_kh else 0

        # 4. Tạo HoaDon
        hd = db.execute(
            text("""
                INSERT INTO HoaDon (NgayLap, MaND, MaKH, ThongTinDonBacSi, TongTien, CaLamViec, DiemCong)
                OUTPUT INSERTED.MaHD
                VALUES (:NgayLap, :MaND, :MaKH, :DonBS, :TongTien, :CaLamViec, :DiemCong)
            """),
            {
                "NgayLap": now,
                "MaND": ma_nd,
                "MaKH": ma_kh,
                "DonBS": req.ThongTinDonBacSi,
                "TongTien": tong_thanh_toan,
                "CaLamViec": ca,
                "DiemCong": diem_cong,
            },
        ).fetchone()
        ma_hd = hd[0]

        # 5. Lưu ChiTietHoaDon & trừ tồn LoThuoc
        for ma_lo, sl_ban, don_gia in phan_bo_lo:
            db.execute(
                text("""
                    INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan)
                    VALUES (:MaHD, :MaLo, :SoLuongBan, :DonGiaBan)
                """),
                {"MaHD": ma_hd, "MaLo": ma_lo, "SoLuongBan": sl_ban, "DonGiaBan": don_gia},
            )
            db.execute(
                text("UPDATE LoThuoc SET SoLuongTon = SoLuongTon - :sl WHERE MaLo = :MaLo"),
                {"sl": sl_ban, "MaLo": ma_lo},
            )

        # 6. Cập nhật điểm & lịch sử
        diem_moi = None
        if ma_kh:
            delta_diem = diem_cong - diem_dung
            upd = db.execute(
                text("""
                    UPDATE KhachHang
                    SET DiemTichLuy = DiemTichLuy + :delta
                    OUTPUT INSERTED.DiemTichLuy
                    WHERE MaKH = :MaKH
                """),
                {"delta": delta_diem, "MaKH": ma_kh},
            ).fetchone()
            diem_moi = int(upd[0])

            if diem_dung > 0:
                db.execute(
                    text("""
                        INSERT INTO LichSuTichDiem (MaKH, MaHD, SoDiem, LoaiGiaoDich, GhiChu)
                        VALUES (:MaKH, :MaHD, :SoDiem, N'DoiDiem', N'Đổi điểm giảm trừ hóa đơn')
                    """),
                    {"MaKH": ma_kh, "MaHD": ma_hd, "SoDiem": -diem_dung},
                )
            if diem_cong > 0:
                db.execute(
                    text("""
                        INSERT INTO LichSuTichDiem (MaKH, MaHD, SoDiem, LoaiGiaoDich, GhiChu)
                        VALUES (:MaKH, :MaHD, :SoDiem, N'TichDiem', N'Tích điểm hóa đơn')
                    """),
                    {"MaKH": ma_kh, "MaHD": ma_hd, "SoDiem": diem_cong},
                )

        db.commit()
        return {
            "MaHD": ma_hd,
            "CaLamViec": ca,
            "TongGoc": tong_goc,
            "GiamGiaDoiDiem": giam_gia,
            "TongTien": tong_thanh_toan,
            "MaKH": ma_kh,
            "DiemDung": diem_dung,
            "DiemCong": diem_cong,
            "DiemTichLuyMoi": diem_moi,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as ex:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(ex))


# --- 4. Cổng Khách hàng: Đăng ký / Đăng nhập / Xem điểm & lịch sử ---
@router.post("/api/khach-hang/dang-ky")
def kh_dang_ky(req: KhachHangAuthReq, db: Any = Depends(_get_db)):
    sdt = req.SoDienThoai.strip()
    cursor = db.cursor()
    exists = cursor.execute(
        "SELECT MaKH FROM KhachHang WHERE SoDienThoai = ?",
        (sdt,),
    ).fetchone()
    if exists:
        raise HTTPException(status_code=400, detail="Số điện thoại đã có tài khoản.")

    row = cursor.execute(
        """
            INSERT INTO KhachHang (HoTen, SoDienThoai, GhiChuYTe, MatKhauHash, DiemTichLuy)
            OUTPUT INSERTED.MaKH
            VALUES (?, ?, NULL, ?, 0)
        """,
        ((req.HoTen or f"Khách {sdt[-4:]}").strip(), sdt, hash_password(req.MatKhau)),
    ).fetchone()
    db.commit()
    name = (req.HoTen or f"Khách {sdt[-4:]}").strip()
    token = create_access_token({"sub_kh": row[0], "role": "KhachHang", "name": name})
    return {
        "MaKH": row[0],
        "access_token": token,
        "token_type": "bearer",
        "user": {"MaKH": row[0], "HoTen": name, "SoDienThoai": sdt, "VaiTro": "KhachHang"},
    }


@router.post("/api/khach-hang/dang-nhap")
def kh_dang_nhap(req: KhachHangAuthReq, db: Any = Depends(_get_db)):
    cursor = db.cursor()
    row = cursor.execute(
        """
            SELECT MaKH, HoTen, SoDienThoai, MatKhauHash, DiemTichLuy
            FROM KhachHang WHERE SoDienThoai = ?
        """,
        (req.SoDienThoai.strip(),),
    ).fetchone()
    if not row or not verify_password(req.MatKhau, row[3] or ""):
        raise HTTPException(status_code=401, detail="Sai số điện thoại hoặc mật khẩu.")

    token = create_access_token({"sub_kh": row[0], "role": "KhachHang", "name": row[1]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "khach_hang": {"MaKH": row[0], "HoTen": row[1], "SoDienThoai": row[2], "DiemTichLuy": row[4]},
    }


@router.get("/api/khach-hang/diem-cua-toi")
def kh_diem_cua_toi(user: dict[str, Any] = Depends(get_current_user), db: Any = Depends(_get_db)):
    ma_kh = user.get("MaKH")
    if not ma_kh:
        raise HTTPException(status_code=403, detail="Chỉ tài khoản khách hàng mới xem được ví điểm.")
    kh = db.execute(
        text("SELECT MaKH, HoTen, SoDienThoai, DiemTichLuy FROM KhachHang WHERE MaKH = :id"),
        {"id": ma_kh},
    ).fetchone()
    lich_su = [
        dict(r._mapping)
        for r in db.execute(
            text("""
                SELECT MaLS, MaHD, SoDiem, LoaiGiaoDich, GhiChu, NgayTao
                FROM LichSuTichDiem WHERE MaKH = :id ORDER BY NgayTao DESC
            """),
            {"id": ma_kh},
        ).fetchall()
    ]
    return {"khach_hang": dict(kh._mapping) if kh else None, "lich_su": lich_su}