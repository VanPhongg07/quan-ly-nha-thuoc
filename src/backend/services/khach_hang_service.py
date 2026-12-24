from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
import re
from typing import Optional

from config.database import get_connection

_PHONE_PATTERN = re.compile(r"(\+?84|0)[0-9]{8,12}")
_ALLOWED_GENDERS = {
    "nam": "Nam",
    "nữ": "Nữ",
    "nu": "Nữ",
    "khác": "Khác",
    "khac": "Khác",
}
_CUSTOMER_COLUMNS = (
    "MaKH, HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao"
)


class CustomerNotFoundError(LookupError):
    """Ngoại lệ khi không tìm thấy khách hàng hoặc hóa đơn tương ứng."""


def _serialize_value(val):
    if isinstance(val, Decimal):
        return float(val)
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    return val


def _rows_to_dicts(cursor) -> list[dict]:
    columns = [col[0] for col in cursor.description]
    return [
        {col: _serialize_value(val) for col, val in zip(columns, row)}
        for row in cursor.fetchall()
    ]


def _row_to_dict(cursor, row) -> Optional[dict]:
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return {col: _serialize_value(val) for col, val in zip(columns, row)}


@contextmanager
def _db_cursor(*, transactional: bool = False):
    conn = get_connection()
    cursor = None
    try:
        if transactional:
            conn.autocommit = False
        cursor = conn.cursor()
        yield cursor
        if transactional:
            conn.commit()
    except Exception:
        if transactional:
            conn.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def _clean_optional_text(value: Optional[str], max_len: int, field_label: str) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_len:
        raise ValueError(f"{field_label} không được vượt quá {max_len} ký tự.")
    return cleaned


def _validate_ho_ten(ho_ten: str) -> str:
    cleaned = (ho_ten or "").strip()
    if not cleaned:
        raise ValueError("Họ tên khách hàng không được để trống.")
    if len(cleaned) > 100:
        raise ValueError("Họ tên khách hàng không được vượt quá 100 ký tự.")
    return cleaned


def _normalize_phone(so_dien_thoai: str, *, strict: bool = True) -> str:
    cleaned = re.sub(r"[\s.-]+", "", (so_dien_thoai or "").strip())
    if not cleaned:
        raise ValueError("Số điện thoại không được để trống.")
    if cleaned.startswith("+84") and len(cleaned) >= 11 and cleaned[3:].isdigit():
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) >= 10 and cleaned[2:].isdigit():
        cleaned = "0" + cleaned[2:]
    if strict and not _PHONE_PATTERN.fullmatch(cleaned):
        raise ValueError(
            "Số điện thoại không hợp lệ (ví dụ hợp lệ: 0905123456 hoặc +84905123456)."
        )
    return cleaned


def _validate_gioi_tinh(value: Optional[str]) -> Optional[str]:
    cleaned = _clean_optional_text(value, 10, "Giới tính")
    if cleaned is None:
        return None
    canonical = _ALLOWED_GENDERS.get(cleaned.casefold())
    if canonical is None:
        raise ValueError("Giới tính chỉ hỗ trợ: Nam, Nữ hoặc Khác.")
    return canonical


def _prepare_customer_payload(data: dict) -> dict:
    ho_ten = _validate_ho_ten(data.get("hoTen", ""))
    so_dien_thoai = _normalize_phone(data.get("soDienThoai", ""), strict=True)
    dia_chi = _clean_optional_text(data.get("diaChi"), 255, "Địa chỉ")
    raw_allergy = data.get("ghiChuDiUng")
    if raw_allergy is None:
        raw_allergy = data.get("ghiChuYTe")
    ghi_chu_di_ung = _clean_optional_text(raw_allergy, 255, "Ghi chú dị ứng")
    gioi_tinh = _validate_gioi_tinh(data.get("gioiTinh"))

    nam_sinh = data.get("namSinh")
    if nam_sinh is not None:
        nam_sinh = int(nam_sinh)
        current_year = date.today().year
        if nam_sinh < 1900 or nam_sinh > current_year:
            raise ValueError(f"Năm sinh phải nằm trong khoảng 1900 đến {current_year}.")

    return {
        "hoTen": ho_ten,
        "soDienThoai": so_dien_thoai,
        "diaChi": dia_chi,
        "namSinh": nam_sinh,
        "gioiTinh": gioi_tinh,
        "ghiChuDiUng": ghi_chu_di_ung,
    }


def _fetch_customer_by_id_or_raise(cursor, ma_kh: int) -> dict:
    cursor.execute(
        f"SELECT {_CUSTOMER_COLUMNS} FROM KhachHang WHERE MaKH = ?",
        (ma_kh,),
    )
    customer = _row_to_dict(cursor, cursor.fetchone())
    if customer is None:
        raise CustomerNotFoundError(f"Không tìm thấy khách hàng mã {ma_kh}.")
    return customer


def danh_sach_va_tim_kiem_khach_hang(tu_khoa: Optional[str] = None) -> list[dict]:
    """Lấy danh sách hoặc tìm kiếm khách hàng thân thiết theo tên, SĐT hoặc địa chỉ."""
    keyword = (tu_khoa or "").strip()
    with _db_cursor() as cursor:
        if keyword:
            pattern = f"%{keyword}%"
            cursor.execute(
                f"""
                SELECT {_CUSTOMER_COLUMNS}
                FROM KhachHang
                WHERE HoTen LIKE ?
                   OR SoDienThoai LIKE ?
                   OR COALESCE(DiaChi, N'') LIKE ?
                ORDER BY NgayTao DESC, MaKH DESC
                """,
                (pattern, pattern, pattern),
            )
        else:
            cursor.execute(
                f"""
                SELECT {_CUSTOMER_COLUMNS}
                FROM KhachHang
                ORDER BY NgayTao DESC, MaKH DESC
                """
            )
        return _rows_to_dicts(cursor)


def lay_khach_hang_theo_id(ma_kh: int) -> dict:
    """Lấy thông tin chi tiết một khách hàng theo MaKH."""
    with _db_cursor() as cursor:
        return _fetch_customer_by_id_or_raise(cursor, ma_kh)


def tim_khach_hang_theo_sdt(so_dien_thoai: str) -> dict:
    """Tra cứu nhanh khách hàng tại quầy POS theo số điện thoại."""
    sdt = _normalize_phone(so_dien_thoai, strict=False)
    with _db_cursor() as cursor:
        cursor.execute(
            f"SELECT {_CUSTOMER_COLUMNS} FROM KhachHang WHERE SoDienThoai = ?",
            (sdt,),
        )
        customer = _row_to_dict(cursor, cursor.fetchone())
        if customer is None:
            raise CustomerNotFoundError(
                f"Không tìm thấy khách hàng với số điện thoại '{sdt}'."
            )
        return customer


def tao_khach_hang(data: dict) -> dict:
    """Thêm mới khách hàng thân thiết và kiểm tra trùng số điện thoại."""
    payload = _prepare_customer_payload(data)
    with _db_cursor(transactional=True) as cursor:
        cursor.execute(
            "SELECT MaKH FROM KhachHang WHERE SoDienThoai = ?",
            (payload["soDienThoai"],),
        )
        if cursor.fetchone() is not None:
            raise ValueError(
                f"Số điện thoại '{payload['soDienThoai']}' đã được đăng ký cho khách hàng khác."
            )

        cursor.execute(
            f"""
            INSERT INTO KhachHang (
                HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao
            )
            OUTPUT INSERTED.MaKH, INSERTED.HoTen, INSERTED.SoDienThoai, INSERTED.DiaChi,
                   INSERTED.NamSinh, INSERTED.GioiTinh, INSERTED.GhiChuDiUng, INSERTED.NgayTao
            VALUES (?, ?, ?, ?, ?, ?, GETDATE())
            """,
            (
                payload["hoTen"],
                payload["soDienThoai"],
                payload["diaChi"],
                payload["namSinh"],
                payload["gioiTinh"],
                payload["ghiChuDiUng"],
            ),
        )
        return _row_to_dict(cursor, cursor.fetchone())


def cap_nhat_khach_hang(ma_kh: int, data: dict) -> dict:
    """Cập nhật thông tin khách hàng thân thiết và chống trùng số điện thoại."""
    payload = _prepare_customer_payload(data)
    with _db_cursor(transactional=True) as cursor:
        _fetch_customer_by_id_or_raise(cursor, ma_kh)

        cursor.execute(
            "SELECT MaKH FROM KhachHang WHERE SoDienThoai = ? AND MaKH <> ?",
            (payload["soDienThoai"], ma_kh),
        )
        if cursor.fetchone() is not None:
            raise ValueError(
                f"Số điện thoại '{payload['soDienThoai']}' đã được sử dụng bởi khách hàng khác."
            )

        cursor.execute(
            """
            UPDATE KhachHang
            SET HoTen = ?,
                SoDienThoai = ?,
                DiaChi = ?,
                NamSinh = ?,
                GioiTinh = ?,
                GhiChuDiUng = ?
            WHERE MaKH = ?
            """,
            (
                payload["hoTen"],
                payload["soDienThoai"],
                payload["diaChi"],
                payload["namSinh"],
                payload["gioiTinh"],
                payload["ghiChuDiUng"],
                ma_kh,
            ),
        )
        return _fetch_customer_by_id_or_raise(cursor, ma_kh)


def xoa_khach_hang(ma_kh: int) -> dict:
    """Xóa hồ sơ khách hàng nếu chưa phát sinh hóa đơn giao dịch."""
    with _db_cursor(transactional=True) as cursor:
        customer = _fetch_customer_by_id_or_raise(cursor, ma_kh)

        cursor.execute("SELECT TOP 1 MaHD FROM HoaDon WHERE MaKH = ?", (ma_kh,))
        if cursor.fetchone() is not None:
            raise ValueError(
                f"Không thể xóa khách hàng '{customer['HoTen']}' (mã {ma_kh}) vì đã có lịch sử hóa đơn."
            )

        cursor.execute("DELETE FROM KhachHang WHERE MaKH = ?", (ma_kh,))
        return {"maKH": ma_kh, "hoTen": customer["HoTen"]}


def _truy_xuat_lich_su_va_chi_tiet(
    cursor, ma_kh: int, ma_hd: Optional[int] = None
) -> tuple[dict, list[dict]]:
    customer = _fetch_customer_by_id_or_raise(cursor, ma_kh)
    hd_filter = "AND hd.MaHD = ?" if ma_hd is not None else ""
    params = (ma_kh, ma_hd) if ma_hd is not None else (ma_kh,)

    cursor.execute(
        f"""
        SELECT hd.MaHD, hd.NgayLap, hd.MaND, nd.HoTen AS NguoiLap,
               hd.MaKH, hd.ThongTinDonBacSi, hd.TongTien
        FROM HoaDon hd
        LEFT JOIN NguoiDung nd ON hd.MaND = nd.MaND
        WHERE hd.MaKH = ? {hd_filter}
        ORDER BY hd.NgayLap DESC, hd.MaHD DESC
        """,
        params,
    )
    hoa_don_list = _rows_to_dicts(cursor)

    if ma_hd is not None and not hoa_don_list:
        raise CustomerNotFoundError(
            f"Không tìm thấy hóa đơn mã {ma_hd} của khách hàng mã {ma_kh}."
        )
    if not hoa_don_list:
        return customer, []

    cursor.execute(
        f"""
        SELECT ct.MaHD, ct.MaLo, lo.SoLo, lo.HanSuDung,
               t.MaThuoc, t.TenThuoc, t.HoatChat, t.DonViBanLe, t.LaThuocKeDon,
               ct.SoLuongBan, ct.DonGiaBan, (ct.SoLuongBan * ct.DonGiaBan) AS ThanhTien
        FROM ChiTietHoaDon ct
        JOIN HoaDon hd ON ct.MaHD = hd.MaHD
        JOIN LoThuoc lo ON ct.MaLo = lo.MaLo
        JOIN Thuoc t ON lo.MaThuoc = t.MaThuoc
        WHERE hd.MaKH = ? {hd_filter}
        ORDER BY hd.NgayLap DESC, ct.MaHD DESC, t.TenThuoc ASC, ct.MaLo ASC
        """,
        params,
    )

    items_by_hd: dict[int, list[dict]] = {}
    for row in _rows_to_dicts(cursor):
        row["LaThuocKeDon"] = bool(row["LaThuocKeDon"])
        items_by_hd.setdefault(int(row["MaHD"]), []).append(row)

    for hd in hoa_don_list:
        hd["chiTietThuoc"] = items_by_hd.get(int(hd["MaHD"]), [])

    return customer, hoa_don_list


def lay_lich_su_mua_hang(ma_kh: int) -> dict:
    """Truy xuất lịch sử hóa đơn và danh sách thuốc đã mua theo mã khách hàng."""
    with _db_cursor() as cursor:
        customer, lich_su = _truy_xuat_lich_su_va_chi_tiet(cursor, ma_kh)
        tong_chi_tieu = sum(
            (Decimal(str(hd["TongTien"])) for hd in lich_su), Decimal("0.00")
        )
        return {
            "khachHang": customer,
            "tongSoHoaDon": len(lich_su),
            "tongChiTieu": float(tong_chi_tieu),
            "lichSuHoaDon": lich_su,
        }


def lay_chi_tiet_hoa_don_khach_hang(ma_kh: int, ma_hd: int) -> dict:
    """Truy xuất chi tiết một hóa đơn cũ cụ thể của khách hàng."""
    with _db_cursor() as cursor:
        customer, hoa_don_list = _truy_xuat_lich_su_va_chi_tiet(cursor, ma_kh, ma_hd)
        return {
            "khachHang": customer,
            "hoaDon": hoa_don_list[0],
        }


def thong_ke_khach_hang() -> dict:
    """Thống kê tổng số khách hàng thân thiết và số hồ sơ có cảnh báo dị ứng."""
    customers = danh_sach_va_tim_kiem_khach_hang()
    tong_kh = len(customers)
    co_di_ung = sum(1 for c in customers if (c.get("GhiChuDiUng") or "").strip())
    return {
        "tongKhachHang": tong_kh,
        "coGhiChuDiUng": co_di_ung,
        "khongGhiChuDiUng": tong_kh - co_di_ung,
    }
