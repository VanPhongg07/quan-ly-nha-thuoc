from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from config.database import get_connection, transaction_cursor
from services.common import (
    kiem_tra_ban_ghi_ton_tai,
    lay_thong_tin_thuoc,
    xac_dinh_he_so_quy_doi,
)

_TWO_DECIMALS = Decimal("0.01")


def _tong_hop_yeu_cau_ban(
    cursor, chi_tiet_ban: list[dict], don_bac_si_clean: Optional[str]
) -> list[dict]:
    """Xác thực từng dòng bán, kiểm tra thuốc kê đơn và gộp số lượng theo MaThuoc."""
    theo_thuoc: dict[int, dict] = {}

    for item in chi_tiet_ban:
        ma_thuoc = int(item["maThuoc"])
        so_luong_mua = int(item["soLuongMua"])
        if so_luong_mua <= 0:
            raise ValueError(f"Số lượng mua phải lớn hơn 0 (MaThuoc={ma_thuoc}).")

        thuoc = lay_thong_tin_thuoc(cursor, ma_thuoc)
        if thuoc["laThuocKeDon"] and not don_bac_si_clean:
            raise ValueError(
                f"Thuốc '{thuoc['tenThuoc']}' (mã {ma_thuoc}) là thuốc kê đơn, "
                "bắt buộc nhập thông tin đơn bác sĩ."
            )

        he_so, _ = xac_dinh_he_so_quy_doi(
            thuoc, item.get("donViBan"), default_to_import=False
        )
        so_luong_co_ban = so_luong_mua * he_so

        if ma_thuoc not in theo_thuoc:
            theo_thuoc[ma_thuoc] = {
                "thuoc": thuoc,
                "soLuongCanXuat": so_luong_co_ban,
            }
        else:
            theo_thuoc[ma_thuoc]["soLuongCanXuat"] += so_luong_co_ban

    return list(theo_thuoc.values())


def _xuat_kho_fefo_cho_thuoc(
    cursor, ma_hd: int, yeu_cau: dict
) -> tuple[Decimal, list[dict]]:
    """Truy vấn các lô còn tồn và chưa hết hạn theo HanSuDung ASC rồi trừ tồn kho FEFO."""
    thuoc = yeu_cau["thuoc"]
    ma_thuoc = thuoc["maThuoc"]
    can_xuat = yeu_cau["soLuongCanXuat"]
    can_tru = can_xuat
    don_gia_ban = thuoc["giaBanLe"].quantize(_TWO_DECIMALS, rounding=ROUND_HALF_UP)

    cursor.execute(
        """
        SELECT MaLo, SoLo, HanSuDung, SoLuongTon
        FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
        WHERE MaThuoc = ?
          AND SoLuongTon > 0
          AND HanSuDung > CAST(GETDATE() AS DATE)
          AND TrangThai = N'ConHan'
        ORDER BY HanSuDung ASC, MaLo ASC
        """,
        (ma_thuoc,),
    )
    lo_kha_dung = cursor.fetchall()

    tong_kha_dung = sum(int(row[3]) for row in lo_kha_dung)
    if tong_kha_dung < can_xuat:
        thieu = can_xuat - tong_kha_dung
        raise ValueError(
            f"Không đủ tồn kho khả dụng cho thuốc '{thuoc['tenThuoc']}' (mã {ma_thuoc}): "
            f"cần {can_xuat} {thuoc['donViBanLe']}, khả dụng {tong_kha_dung} {thuoc['donViBanLe']}, "
            f"còn thiếu {thieu} {thuoc['donViBanLe']}."
        )

    tong_tien_thuoc = Decimal("0.00")
    chi_tiet_lo = []

    for ma_lo, so_lo, han_su_dung, ton_lo in lo_kha_dung:
        if can_tru == 0:
            break

        lay_tu_lo = min(int(ton_lo), can_tru)
        ma_lo_int = int(ma_lo)

        cursor.execute(
            """
            UPDATE LoThuoc
            SET SoLuongTon = SoLuongTon - ?
            WHERE MaLo = ?
            """,
            (lay_tu_lo, ma_lo_int),
        )

        cursor.execute(
            """
            INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan)
            VALUES (?, ?, ?, ?)
            """,
            (ma_hd, ma_lo_int, lay_tu_lo, don_gia_ban),
        )

        tong_tien_thuoc += Decimal(lay_tu_lo) * don_gia_ban
        can_tru -= lay_tu_lo

        han_sd_str = (
            han_su_dung.isoformat() if hasattr(han_su_dung, "isoformat") else str(han_su_dung)
        )
        chi_tiet_lo.append(
            {
                "maThuoc": ma_thuoc,
                "tenThuoc": thuoc["tenThuoc"],
                "maLo": ma_lo_int,
                "soLo": so_lo,
                "hanSuDung": han_sd_str,
                "soLuongBan": lay_tu_lo,
                "donViCoBan": thuoc["donViBanLe"],
                "donGiaBan": float(don_gia_ban),
            }
        )

    return tong_tien_thuoc, chi_tiet_lo


def tao_hoa_don_fefo(
    ma_kh: Optional[int],
    ma_nd: int,
    chi_tiet_ban: list[dict],
    thong_tin_don_bac_si: Optional[str] = None,
) -> dict:
    """Tạo hóa đơn bán hàng và xuất kho theo nguyên tắc FEFO trong một transaction."""
    if not chi_tiet_ban:
        raise ValueError("Hóa đơn phải có ít nhất một mặt hàng.")

    don_bac_si_clean = (
        thong_tin_don_bac_si.strip()
        if thong_tin_don_bac_si and thong_tin_don_bac_si.strip()
        else None
    )

    with transaction_cursor(get_connection) as cursor:
        kiem_tra_ban_ghi_ton_tai(cursor, "NguoiDung", ma_nd)
        if ma_kh is not None:
            kiem_tra_ban_ghi_ton_tai(cursor, "KhachHang", ma_kh)

        danh_sach_yeu_cau = _tong_hop_yeu_cau_ban(cursor, chi_tiet_ban, don_bac_si_clean)

        cursor.execute(
            """
            INSERT INTO HoaDon (MaND, MaKH, ThongTinDonBacSi, NgayLap, TongTien)
            OUTPUT INSERTED.MaHD
            VALUES (?, ?, ?, GETDATE(), 0)
            """,
            (ma_nd, ma_kh, don_bac_si_clean),
        )
        ma_hd = int(cursor.fetchone()[0])

        tong_tien = Decimal("0.00")
        chi_tiet_lo_da_xuat = []
        for yeu_cau in danh_sach_yeu_cau:
            tien_thuoc, lo_da_xuat = _xuat_kho_fefo_cho_thuoc(cursor, ma_hd, yeu_cau)
            tong_tien += tien_thuoc
            chi_tiet_lo_da_xuat.extend(lo_da_xuat)

        tong_tien = tong_tien.quantize(_TWO_DECIMALS, rounding=ROUND_HALF_UP)
        cursor.execute(
            """
            UPDATE HoaDon
            SET TongTien = ?
            WHERE MaHD = ?
            """,
            (tong_tien, ma_hd),
        )

        return {
            "maHD": ma_hd,
            "tongTien": float(tong_tien),
            "chiTietLoDaXuat": chi_tiet_lo_da_xuat,
        }