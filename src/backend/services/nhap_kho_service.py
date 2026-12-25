from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException

from config.database import get_connection, transaction_cursor
from dal.nhap_kho_dal import lay_danh_sach_lo_thuoc, tao_phieu_nhap_kho
from services.common import (
    kiem_tra_ban_ghi_ton_tai,
    lay_thong_tin_thuoc,
    xac_dinh_he_so_quy_doi,
)

_TWO_DECIMALS = Decimal("0.01")


def get_tat_ca_lo_thuoc():
    return lay_danh_sach_lo_thuoc()


def xu_ly_nhap_kho(ma_ncc: int, ma_nd: int, chi_tiet: list):
    if not chi_tiet:
        raise HTTPException(status_code=400, detail="Phiếu nhập phải có ít nhất 1 lô thuốc!")
    for item in chi_tiet:
        if item["SoLuong"] <= 0 or item["GiaNhap"] < 0:
            raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0 và giá nhập không âm!")
    return tao_phieu_nhap_kho(ma_ncc, ma_nd, chi_tiet)


def _parse_date(value, field_name: str, ma_thuoc: int) -> date:
    """Chuyển đổi giá trị ngày sang datetime.date hợp lệ."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError as exc:
            raise ValueError(
                f"Định dạng {field_name} không hợp lệ (MaThuoc={ma_thuoc}, yêu cầu YYYY-MM-DD)."
            ) from exc
    raise ValueError(f"Thiếu hoặc sai kiểu dữ liệu {field_name} (MaThuoc={ma_thuoc}).")


def _chuan_bi_chi_tiet_nhap(cursor, item: dict, seen_lots: set[tuple[int, str]]) -> dict:
    """Xác thực, kiểm tra trùng lô và quy đổi số lượng/đơn giá về đơn vị nhỏ nhất."""
    ma_thuoc = int(item["maThuoc"])
    so_lo = (item.get("soLo") or "").strip()
    if not so_lo:
        raise ValueError(f"Số lô không được để trống (MaThuoc={ma_thuoc}).")

    so_luong_nhap = int(item["soLuongNhap"])
    if so_luong_nhap <= 0:
        raise ValueError(f"Số lượng nhập phải lớn hơn 0 (MaThuoc={ma_thuoc}, SoLo={so_lo}).")

    don_gia_nhap = Decimal(str(item["donGiaNhap"]))
    if don_gia_nhap < 0:
        raise ValueError(f"Đơn giá nhập không được âm (MaThuoc={ma_thuoc}, SoLo={so_lo}).")

    ngay_sx = _parse_date(item.get("ngaySanXuat"), "ngaySanXuat", ma_thuoc)
    han_sd = _parse_date(item.get("hanSuDung"), "hanSuDung", ma_thuoc)
    if ngay_sx > date.today():
        raise ValueError(
            f"Ngày sản xuất không thể ở tương lai (MaThuoc={ma_thuoc}, SoLo={so_lo})."
        )
    if han_sd <= ngay_sx:
        raise ValueError(
            f"Hạn sử dụng phải sau ngày sản xuất (MaThuoc={ma_thuoc}, SoLo={so_lo})."
        )
    if han_sd <= date.today():
        raise ValueError(
            f"Không thể nhập lô thuốc đã hết hạn sử dụng (MaThuoc={ma_thuoc}, SoLo={so_lo})."
        )

    lot_key = (ma_thuoc, so_lo.casefold())
    if lot_key in seen_lots:
        raise ValueError(f"Trùng số lô '{so_lo}' cho thuốc mã {ma_thuoc} trong cùng phiếu nhập.")
    seen_lots.add(lot_key)

    thuoc = lay_thong_tin_thuoc(cursor, ma_thuoc)
    cursor.execute("SELECT MaLo FROM LoThuoc WHERE MaThuoc = ? AND SoLo = ?", (ma_thuoc, so_lo))
    if cursor.fetchone() is not None:
        raise ValueError(
            f"Lô '{so_lo}' của thuốc '{thuoc['tenThuoc']}' (mã {ma_thuoc}) đã tồn tại trong CSDL."
        )

    he_so, don_vi_ap_dung = xac_dinh_he_so_quy_doi(
        thuoc, item.get("donViNhap"), default_to_import=True
    )
    so_luong_quy_doi = so_luong_nhap * he_so
    gia_nhap_co_ban = (don_gia_nhap / Decimal(he_so)).quantize(
        _TWO_DECIMALS, rounding=ROUND_HALF_UP
    )
    thanh_tien = (Decimal(so_luong_nhap) * don_gia_nhap).quantize(
        _TWO_DECIMALS, rounding=ROUND_HALF_UP
    )

    return {
        "maThuoc": ma_thuoc,
        "tenThuoc": thuoc["tenThuoc"],
        "soLo": so_lo,
        "ngaySanXuat": ngay_sx,
        "hanSuDung": han_sd,
        "donViNhap": don_vi_ap_dung,
        "donViCoBan": thuoc["donViBanLe"],
        "heSoQuyDoi": he_so,
        "soLuongQuyDoi": so_luong_quy_doi,
        "giaNhapCoBan": gia_nhap_co_ban,
        "thanhTien": thanh_tien,
    }


def tao_phieu_nhap(
    ma_ncc: int,
    ma_nd: int,
    chi_tiet_nhap: list[dict],
    ghi_chu: Optional[str] = None,
) -> dict:
    """Tạo phiếu nhập kho, quy đổi đơn vị nhỏ nhất và sinh lô mới trong một transaction."""
    if not chi_tiet_nhap:
        raise ValueError("Phiếu nhập phải có ít nhất một mặt hàng.")

    ghi_chu_clean = ghi_chu.strip() if ghi_chu and ghi_chu.strip() else None

    with transaction_cursor(get_connection) as cursor:
        kiem_tra_ban_ghi_ton_tai(cursor, "NhaCungCap", ma_ncc)
        kiem_tra_ban_ghi_ton_tai(cursor, "NguoiDung", ma_nd)

        seen_lots: set[tuple[int, str]] = set()
        danh_sach_chuan_bi = [
            _chuan_bi_chi_tiet_nhap(cursor, item, seen_lots) for item in chi_tiet_nhap
        ]
        tong_tien_nhap = sum((item["thanhTien"] for item in danh_sach_chuan_bi), Decimal("0.00"))

        cursor.execute(
            """
            INSERT INTO PhieuNhap (MaNCC, MaND, NgayNhap, TongTienNhap, GhiChu)
            OUTPUT INSERTED.MaPN
            VALUES (?, ?, GETDATE(), ?, ?)
            """,
            (ma_ncc, ma_nd, tong_tien_nhap, ghi_chu_clean),
        )
        ma_pn = int(cursor.fetchone()[0])

        chi_tiet_lo = []
        for item in danh_sach_chuan_bi:
            cursor.execute(
                """
                INSERT INTO LoThuoc (
                    MaThuoc, SoLo, NgaySanXuat, HanSuDung, GiaNhapCoBan, SoLuongTon, TrangThai
                )
                OUTPUT INSERTED.MaLo
                VALUES (?, ?, ?, ?, ?, ?, N'ConHan')
                """,
                (
                    item["maThuoc"],
                    item["soLo"],
                    item["ngaySanXuat"],
                    item["hanSuDung"],
                    item["giaNhapCoBan"],
                    item["soLuongQuyDoi"],
                ),
            )
            ma_lo = int(cursor.fetchone()[0])

            cursor.execute(
                """
                INSERT INTO ChiTietPhieuNhap (MaPN, MaLo, SoLuongNhap, DonGiaNhap)
                VALUES (?, ?, ?, ?)
                """,
                (ma_pn, ma_lo, item["soLuongQuyDoi"], item["giaNhapCoBan"]),
            )

            chi_tiet_lo.append(
                {
                    "maLo": ma_lo,
                    "maThuoc": item["maThuoc"],
                    "tenThuoc": item["tenThuoc"],
                    "soLo": item["soLo"],
                    "ngaySanXuat": item["ngaySanXuat"].isoformat(),
                    "hanSuDung": item["hanSuDung"].isoformat(),
                    "soLuongQuyDoi": item["soLuongQuyDoi"],
                    "donViCoBan": item["donViCoBan"],
                    "giaNhapCoBan": float(item["giaNhapCoBan"]),
                }
            )

        return {
            "maPN": ma_pn,
            "tongTienNhap": float(tong_tien_nhap),
            "chiTietLo": chi_tiet_lo,
        }
