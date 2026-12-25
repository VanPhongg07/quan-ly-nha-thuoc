from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Optional

from fastapi import HTTPException, status

from config.database import db_session, get_connection, transaction_cursor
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


def xem_truoc_xuat_kho_fefo(
    ma_thuoc: int,
    so_luong_mua: int,
    don_vi_ban: Optional[str] = None,
) -> dict:
    """Xem trước phân bổ lô xuất kho theo nguyên tắc FEFO mà không cập nhật CSDL."""
    ma_thuoc_int = int(ma_thuoc)
    so_luong_mua_int = int(so_luong_mua)
    if ma_thuoc_int <= 0:
        raise ValueError("Mã thuốc phải lớn hơn 0.")
    if so_luong_mua_int <= 0:
        raise ValueError("Số lượng mua phải lớn hơn 0.")

    conn = get_connection()
    cursor = None
    try:
        cursor = conn.cursor()
        thuoc = lay_thong_tin_thuoc(cursor, ma_thuoc_int)
        he_so, don_vi_ap_dung = xac_dinh_he_so_quy_doi(
            thuoc, don_vi_ban, default_to_import=False
        )
        can_xuat = so_luong_mua_int * he_so
        don_gia_ban = thuoc["giaBanLe"].quantize(_TWO_DECIMALS, rounding=ROUND_HALF_UP)

        cursor.execute(
            """
            SELECT MaLo, SoLo, HanSuDung, SoLuongTon
            FROM LoThuoc
            WHERE MaThuoc = ?
              AND SoLuongTon > 0
              AND HanSuDung > CAST(GETDATE() AS DATE)
              AND TrangThai = N'ConHan'
            ORDER BY HanSuDung ASC, MaLo ASC
            """,
            (ma_thuoc_int,),
        )
        lo_kha_dung = cursor.fetchall()
        tong_kha_dung = sum(int(row[3]) for row in lo_kha_dung)

        con_lai = can_xuat
        du_kien_lo = []
        for ma_lo, so_lo, han_su_dung, ton_lo in lo_kha_dung:
            if con_lai == 0:
                break
            lay_tu_lo = min(int(ton_lo), con_lai)
            con_lai -= lay_tu_lo
            han_sd_str = (
                han_su_dung.isoformat() if hasattr(han_su_dung, "isoformat") else str(han_su_dung)
            )
            du_kien_lo.append(
                {
                    "maLo": int(ma_lo),
                    "soLo": so_lo,
                    "hanSuDung": han_sd_str,
                    "soLuongDuKien": lay_tu_lo,
                }
            )

        tam_tinh = (Decimal(min(can_xuat, tong_kha_dung)) * don_gia_ban).quantize(
            _TWO_DECIMALS, rounding=ROUND_HALF_UP
        )
        return {
            "maThuoc": thuoc["maThuoc"],
            "tenThuoc": thuoc["tenThuoc"],
            "laThuocKeDon": thuoc["laThuocKeDon"],
            "donViBan": don_vi_ap_dung,
            "donViCoBan": thuoc["donViBanLe"],
            "heSoQuyDoi": he_so,
            "soLuongCanXuat": can_xuat,
            "tongKhaDung": tong_kha_dung,
            "duTonKho": tong_kha_dung >= can_xuat,
            "soLuongThieu": max(0, can_xuat - tong_kha_dung),
            "donGiaBan": float(don_gia_ban),
            "tamTinh": float(tam_tinh),
            "duKienLoXuat": du_kien_lo,
        }
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def _normalize_items(payload: Any) -> tuple[list[dict[str, Any]], Optional[int], Optional[str], Optional[str]]:
    if hasattr(payload, "model_dump"):
        data = payload.model_dump()
    elif hasattr(payload, "dict"):
        data = payload.dict()
    elif isinstance(payload, dict):
        data = payload
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dữ liệu đơn hàng không hợp lệ.",
        )

    raw_items = (
        data.get("items")
        or data.get("chi_tiet")
        or data.get("ChiTiet")
        or data.get("san_pham")
        or []
    )
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Đơn hàng phải có ít nhất một mặt hàng.",
        )

    normalized: list[dict[str, Any]] = []
    for item in raw_items:
        row = item.model_dump() if hasattr(item, "model_dump") else (item.dict() if hasattr(item, "dict") else dict(item))
        ma_thuoc = row.get("MaThuoc") or row.get("ma_thuoc") or row.get("thuoc_id")
        so_luong = (
            row.get("SoLuongBan")
            or row.get("so_luong_ban")
            or row.get("SoLuong")
            or row.get("so_luong")
            or row.get("quantity")
        )
        don_gia = row.get("DonGiaBan") or row.get("don_gia_ban") or row.get("GiaBanLe") or row.get("gia_ban")
        ma_lo = row.get("MaLo") or row.get("ma_lo")

        try:
            ma_thuoc_int = int(ma_thuoc)
            so_luong_int = int(so_luong)
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mã thuốc hoặc số lượng bán không hợp lệ.",
            )

        if ma_thuoc_int <= 0 or so_luong_int <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mã thuốc và số lượng bán phải lớn hơn 0.",
            )

        normalized.append(
            {
                "MaThuoc": ma_thuoc_int,
                "SoLuongBan": so_luong_int,
                "DonGiaBan": float(don_gia) if don_gia is not None else None,
                "MaLo": int(ma_lo) if ma_lo is not None else None,
            }
        )

    ma_kh = data.get("MaKH") if data.get("MaKH") is not None else data.get("ma_kh")
    ma_kh_int = int(ma_kh) if ma_kh not in (None, "", 0, "0") else None

    don_bac_si = (
        data.get("ThongTinDonBacSi")
        if data.get("ThongTinDonBacSi") is not None
        else data.get("thong_tin_don_bac_si")
    )
    don_bac_si_str = str(don_bac_si).strip() if don_bac_si is not None else None
    if don_bac_si_str == "":
        don_bac_si_str = None

    ghi_chu = data.get("GhiChu") or data.get("ghi_chu")
    return normalized, ma_kh_int, don_bac_si_str, (str(ghi_chu).strip() if ghi_chu else None)


def _extract_user_id(current_user: Any, fallback_ma_nd: Optional[int] = None) -> int:
    if isinstance(current_user, dict):
        for key in ("MaND", "ma_nd", "user_id", "sub", "id"):
            if current_user.get(key) is not None:
                return int(current_user[key])
    elif current_user is not None:
        for attr in ("MaND", "ma_nd", "user_id", "id"):
            if hasattr(current_user, attr) and getattr(current_user, attr) is not None:
                return int(getattr(current_user, attr))
    if fallback_ma_nd is not None:
        return int(fallback_ma_nd)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Không xác định được người dùng lập hóa đơn.",
    )


def xu_ly_ban_hang_fefo(payload: Any = None, current_user: Any = None, **kwargs):
    if payload is None and "data" in kwargs:
        payload = kwargs["data"]
    if current_user is None:
        current_user = kwargs.get("current_user") or kwargs.get("user")

    items, ma_kh, thong_tin_don_bs, _ = _normalize_items(payload)
    ma_nd = _extract_user_id(current_user, kwargs.get("MaND") or kwargs.get("ma_nd"))
    today = date.today()

    aggregated_qty: dict[int, int] = {}
    custom_prices: dict[int, float] = {}
    preferred_lots: dict[int, Optional[int]] = {}
    for it in items:
        mt = it["MaThuoc"]
        aggregated_qty[mt] = aggregated_qty.get(mt, 0) + it["SoLuongBan"]
        if it["DonGiaBan"] is not None:
            custom_prices[mt] = it["DonGiaBan"]
        if it["MaLo"] is not None:
            preferred_lots[mt] = it["MaLo"]

    warnings: list[str] = []
    chi_tiet_ket_qua: list[dict[str, Any]] = []
    tong_tien = 0.0

    with db_session() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE LoThuoc
            SET TrangThai = N'HetHan'
            WHERE TrangThai = N'ConHan' AND HanSuDung < CAST(GETDATE() AS DATE)
            """
        )

        khach_hang_info = None
        if ma_kh is not None:
            cursor.execute(
                """
                SELECT MaKH, HoTen, SoDienThoai, GhiChuYTe
                FROM KhachHang
                WHERE MaKH = ?
                """,
                (ma_kh,),
            )
            kh_row = cursor.fetchone()
            if not kh_row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Không tìm thấy khách hàng có mã {ma_kh}.",
                )
            khach_hang_info = {
                "MaKH": int(kh_row[0]),
                "HoTen": kh_row[1],
                "SoDienThoai": kh_row[2],
                "GhiChuYTe": kh_row[3] or "",
            }

        for ma_thuoc, can_xuat in aggregated_qty.items():
            cursor.execute(
                """
                SELECT MaThuoc, TenThuoc, HoatChat, DonViBanLe, GiaBanLe, LaThuocKeDon, TrangThai
                FROM Thuoc
                WHERE MaThuoc = ?
                """,
                (ma_thuoc,),
            )
            thuoc_row = cursor.fetchone()
            if not thuoc_row or not bool(thuoc_row[6]):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Thuốc có mã {ma_thuoc} không tồn tại hoặc đã ngừng kinh doanh.",
                )

            ten_thuoc = thuoc_row[1]
            hoat_chat = thuoc_row[2] or ""
            don_vi_ban_le = thuoc_row[3]
            gia_ban = custom_prices.get(ma_thuoc, float(thuoc_row[4]))
            la_thuoc_ke_don = bool(thuoc_row[5])

            if la_thuoc_ke_don and not thong_tin_don_bs:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Thuốc kê đơn '{ten_thuoc}' bắt buộc nhập thông tin đơn bác sĩ.",
                )

            if khach_hang_info and khach_hang_info["GhiChuYTe"]:
                ghi_chu_lower = khach_hang_info["GhiChuYTe"].lower()
                if (hoat_chat and hoat_chat.lower() in ghi_chu_lower) or (
                    ten_thuoc and ten_thuoc.lower() in ghi_chu_lower
                ):
                    warnings.append(
                        f"Cảnh báo dị ứng cho khách hàng {khach_hang_info['HoTen']}: '{ten_thuoc}' ({hoat_chat}) trùng ghi chú y tế '{khach_hang_info['GhiChuYTe']}'."
                    )

            cursor.execute(
                """
                SELECT MaLo, SoLo, HanSuDung, SoLuongTon, GiaNhapCoBan
                FROM LoThuoc
                WHERE MaThuoc = ?
                  AND TrangThai = N'ConHan'
                  AND SoLuongTon > 0
                  AND HanSuDung >= CAST(GETDATE() AS DATE)
                ORDER BY
                  CASE WHEN ? IS NOT NULL AND MaLo = ? THEN 0 ELSE 1 END,
                  HanSuDung ASC,
                  MaLo ASC
                """,
                (ma_thuoc, preferred_lots.get(ma_thuoc), preferred_lots.get(ma_thuoc)),
            )
            lots = cursor.fetchall()
            tong_kha_dung = sum(int(l[3]) for l in lots)
            if tong_kha_dung < can_xuat:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Không đủ tồn kho khả dụng cho '{ten_thuoc}' (cần {can_xuat} {don_vi_ban_le}, còn {tong_kha_dung} {don_vi_ban_le}).",
                )

            con_lai = can_xuat
            for lo in lots:
                if con_lai <= 0:
                    break
                ma_lo = int(lo[0])
                so_lo = lo[1]
                han_su_dung = lo[2]
                ton_lo = int(lo[3])

                so_luong_lay = min(ton_lo, con_lai)
                ton_moi = ton_lo - so_luong_lay
                con_lai -= so_luong_lay

                cursor.execute(
                    """
                    UPDATE LoThuoc
                    SET SoLuongTon = ?
                    WHERE MaLo = ?
                    """,
                    (ton_moi, ma_lo),
                )

                if isinstance(han_su_dung, datetime):
                    hsd_date = han_su_dung.date()
                elif isinstance(han_su_dung, date):
                    hsd_date = han_su_dung
                else:
                    hsd_date = None

                if hsd_date and (hsd_date - today).days <= 30:
                    warnings.append(
                        f"Lô '{so_lo}' của '{ten_thuoc}' sắp hết hạn ({hsd_date.isoformat()})."
                    )

                thanh_tien = round(so_luong_lay * gia_ban, 2)
                tong_tien = round(tong_tien + thanh_tien, 2)
                chi_tiet_ket_qua.append(
                    {
                        "MaThuoc": ma_thuoc,
                        "TenThuoc": ten_thuoc,
                        "DonViBanLe": don_vi_ban_le,
                        "MaLo": ma_lo,
                        "SoLo": so_lo,
                        "HanSuDung": hsd_date.isoformat() if hsd_date else str(han_su_dung),
                        "SoLuongBan": so_luong_lay,
                        "DonGiaBan": gia_ban,
                        "ThanhTien": thanh_tien,
                    }
                )

        cursor.execute(
            """
            INSERT INTO HoaDon (NgayLap, MaND, MaKH, ThongTinDonBacSi, TongTien)
            OUTPUT INSERTED.MaHD, INSERTED.NgayLap
            VALUES (GETDATE(), ?, ?, ?, ?)
            """,
            (ma_nd, ma_kh, thong_tin_don_bs, tong_tien),
        )
        hd_row = cursor.fetchone()
        ma_hd = int(hd_row[0])
        ngay_lap = hd_row[1].isoformat() if hasattr(hd_row[1], "isoformat") else str(hd_row[1])

        merged_by_lot: dict[int, dict[str, Any]] = {}
        for ct in chi_tiet_ket_qua:
            ml = ct["MaLo"]
            if ml not in merged_by_lot:
                merged_by_lot[ml] = dict(ct)
            else:
                merged_by_lot[ml]["SoLuongBan"] += ct["SoLuongBan"]
                merged_by_lot[ml]["ThanhTien"] = round(
                    merged_by_lot[ml]["ThanhTien"] + ct["ThanhTien"], 2
                )

        for ml, ct in merged_by_lot.items():
            cursor.execute(
                """
                INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan)
                VALUES (?, ?, ?, ?)
                """,
                (ma_hd, ml, ct["SoLuongBan"], ct["DonGiaBan"]),
            )

    return {
        "message": "Thanh toán và xuất kho FEFO thành công.",
        "MaHD": ma_hd,
        "NgayLap": ngay_lap,
        "MaND": ma_nd,
        "MaKH": ma_kh,
        "ThongTinDonBacSi": thong_tin_don_bs,
        "TongTien": tong_tien,
        "chi_tiet": chi_tiet_ket_qua,
        "warnings": warnings,
    }


def lay_danh_sach_hoa_don(limit: int = 50):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT TOP (?)
                hd.MaHD,
                hd.NgayLap,
                hd.MaND,
                nd.HoTen AS TenNguoiLap,
                hd.MaKH,
                kh.HoTen AS TenKhachHang,
                hd.ThongTinDonBacSi,
                hd.TongTien
            FROM HoaDon hd
            LEFT JOIN NguoiDung nd ON hd.MaND = nd.MaND
            LEFT JOIN KhachHang kh ON hd.MaKH = kh.MaKH
            ORDER BY hd.NgayLap DESC, hd.MaHD DESC
            """,
            (int(limit),),
        )
        rows = cursor.fetchall()
        return [
            {
                "MaHD": int(r[0]),
                "NgayLap": r[1].isoformat() if hasattr(r[1], "isoformat") else str(r[1]),
                "MaND": int(r[2]),
                "TenNguoiLap": r[3] or "",
                "MaKH": int(r[4]) if r[4] is not None else None,
                "TenKhachHang": r[5] or "Khách vãng lai",
                "ThongTinDonBacSi": r[6],
                "TongTien": float(r[7]),
            }
            for r in rows
        ]


def lay_chi_tiet_hoa_don(ma_hd: int):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                hd.MaHD,
                hd.NgayLap,
                hd.MaND,
                nd.HoTen AS TenNguoiLap,
                hd.MaKH,
                kh.HoTen AS TenKhachHang,
                kh.SoDienThoai,
                hd.ThongTinDonBacSi,
                hd.TongTien
            FROM HoaDon hd
            LEFT JOIN NguoiDung nd ON hd.MaND = nd.MaND
            LEFT JOIN KhachHang kh ON hd.MaKH = kh.MaKH
            WHERE hd.MaHD = ?
            """,
            (int(ma_hd),),
        )
        hd = cursor.fetchone()
        if not hd:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy hóa đơn #{ma_hd}.",
            )

        cursor.execute(
            """
            SELECT
                ct.MaLo,
                lt.SoLo,
                lt.HanSuDung,
                t.MaThuoc,
                t.TenThuoc,
                t.DonViBanLe,
                ct.SoLuongBan,
                ct.DonGiaBan
            FROM ChiTietHoaDon ct
            JOIN LoThuoc lt ON ct.MaLo = lt.MaLo
            JOIN Thuoc t ON lt.MaThuoc = t.MaThuoc
            WHERE ct.MaHD = ?
            """,
            (int(ma_hd),),
        )
        items = [
            {
                "MaLo": int(r[0]),
                "SoLo": r[1],
                "HanSuDung": r[2].isoformat() if hasattr(r[2], "isoformat") else str(r[2]),
                "MaThuoc": int(r[3]),
                "TenThuoc": r[4],
                "DonViBanLe": r[5],
                "SoLuongBan": int(r[6]),
                "DonGiaBan": float(r[7]),
                "ThanhTien": round(int(r[6]) * float(r[7]), 2),
            }
            for r in cursor.fetchall()
        ]

        return {
            "MaHD": int(hd[0]),
            "NgayLap": hd[1].isoformat() if hasattr(hd[1], "isoformat") else str(hd[1]),
            "MaND": int(hd[2]),
            "TenNguoiLap": hd[3] or "",
            "MaKH": int(hd[4]) if hd[4] is not None else None,
            "TenKhachHang": hd[5] or "Khách vãng lai",
            "SoDienThoai": hd[6],
            "ThongTinDonBacSi": hd[7],
            "TongTien": float(hd[8]),
            "chi_tiet": items,
        }


def tra_cuu_khach_hang(so_dien_thoai: str):
    sdt = (so_dien_thoai or "").strip()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT MaKH, HoTen, SoDienThoai, NamSinh, GioiTinh, GhiChuYTe
            FROM KhachHang
            WHERE SoDienThoai LIKE ?
            """,
            (f"%{sdt}%",),
        )
        rows = cursor.fetchall()
        return [
            {
                "MaKH": int(r[0]),
                "HoTen": r[1],
                "SoDienThoai": r[2],
                "NamSinh": r[3],
                "GioiTinh": r[4],
                "GhiChuYTe": r[5] or "",
            }
            for r in rows
        ]
