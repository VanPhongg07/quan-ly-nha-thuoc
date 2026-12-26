from datetime import date, datetime
from typing import Any, Optional
from fastapi import HTTPException, status

from config.database import db_session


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
        or data.get("Items")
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
        don_gia = row.get("DonGiaBan") if row.get("DonGiaBan") is not None else (
            row.get("don_gia_ban") if row.get("don_gia_ban") is not None else (
                row.get("GiaBanLe") if row.get("GiaBanLe") is not None else row.get("gia_ban")
            )
        )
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

        don_gia_val = None
        if don_gia is not None:
            try:
                don_gia_val = float(don_gia)
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Đơn giá bán không hợp lệ.",
                )
            if don_gia_val < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Đơn giá bán không được âm.",
                )

        normalized.append(
            {
                "MaThuoc": ma_thuoc_int,
                "SoLuongBan": so_luong_int,
                "DonGiaBan": don_gia_val,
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


def _check_allergy_warning(
    khach_hang_info: Optional[dict[str, Any]],
    ten_thuoc: str,
    hoat_chat: str,
) -> Optional[str]:
    if not khach_hang_info or not khach_hang_info.get("GhiChuYTe"):
        return None
    ghi_chu = str(khach_hang_info["GhiChuYTe"])
    ghi_chu_lower = ghi_chu.lower()
    if (hoat_chat and hoat_chat.lower() in ghi_chu_lower) or (
        ten_thuoc and ten_thuoc.lower() in ghi_chu_lower
    ):
        return (
            f"Cảnh báo dị ứng cho khách hàng {khach_hang_info['HoTen']}: "
            f"'{ten_thuoc}' ({hoat_chat}) trùng ghi chú y tế '{ghi_chu}'."
        )
    return None


def _validate_date_range(
    tu_ngay: Optional[str],
    den_ngay: Optional[str],
) -> tuple[Optional[str], Optional[str]]:
    tu_date: Optional[date] = None
    den_date: Optional[date] = None
    if tu_ngay and tu_ngay.strip():
        try:
            tu_date = date.fromisoformat(tu_ngay.strip()[:10])
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ngày bắt đầu (tu_ngay) không đúng định dạng YYYY-MM-DD.",
            )
    if den_ngay and den_ngay.strip():
        try:
            den_date = date.fromisoformat(den_ngay.strip()[:10])
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ngày kết thúc (den_ngay) không đúng định dạng YYYY-MM-DD.",
            )
    if tu_date and den_date and tu_date > den_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Khoảng ngày không hợp lệ: tu_ngay không được lớn hơn den_ngay.",
        )
    return (
        tu_date.isoformat() if tu_date else None,
        den_date.isoformat() if den_date else None,
    )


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

            allergy_msg = _check_allergy_warning(khach_hang_info, ten_thuoc, hoat_chat)
            if allergy_msg:
                warnings.append(allergy_msg)

            cursor.execute(
                """
                SELECT MaLo, SoLo, HanSuDung, SoLuongTon, GiaNhapCoBan
                FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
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
        "ChiTietXuatLo": chi_tiet_ket_qua,
        "warnings": warnings,
    }


def xem_truoc_phan_bo_fefo(payload: Any):
    """Mô phỏng phân bổ lô FEFO cho giỏ hàng trước khi lập hóa đơn (không trừ tồn kho)."""
    items, ma_kh, thong_tin_don_bs, _ = _normalize_items(payload)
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

    chi_tiet_du_kien: list[dict[str, Any]] = []
    warnings: list[str] = []
    tong_tien = 0.0
    can_don_bac_si = False

    with db_session() as conn:
        cursor = conn.cursor()

        khach_hang_info = None
        if ma_kh is not None:
            cursor.execute(
                "SELECT MaKH, HoTen, SoDienThoai, GhiChuYTe FROM KhachHang WHERE MaKH = ?",
                (ma_kh,),
            )
            kh_row = cursor.fetchone()
            if kh_row:
                khach_hang_info = {
                    "MaKH": int(kh_row[0]),
                    "HoTen": kh_row[1],
                    "SoDienThoai": kh_row[2],
                    "GhiChuYTe": kh_row[3] or "",
                }
            else:
                warnings.append(f"Không tìm thấy khách hàng có mã #{ma_kh}; sẽ coi như khách vãng lai nếu tiếp tục.")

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
            if bool(thuoc_row[5]):
                can_don_bac_si = True
                if not thong_tin_don_bs:
                    warnings.append(f"'{ten_thuoc}' là thuốc kê đơn (Rx), cần nhập thông tin đơn bác sĩ.")

            allergy_msg = _check_allergy_warning(khach_hang_info, ten_thuoc, hoat_chat)
            if allergy_msg:
                warnings.append(allergy_msg)

            cursor.execute(
                """
                SELECT MaLo, SoLo, HanSuDung, SoLuongTon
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
                warnings.append(
                    f"Không đủ tồn khả dụng cho '{ten_thuoc}' (cần {can_xuat} {don_vi_ban_le}, còn {tong_kha_dung} {don_vi_ban_le})."
                )

            con_lai = can_xuat
            for lo in lots:
                if con_lai <= 0:
                    break
                ma_lo = int(lo[0])
                so_lo = lo[1]
                hsd = lo[2]
                ton_lo = int(lo[3])
                so_luong_lay = min(ton_lo, con_lai)
                con_lai -= so_luong_lay

                hsd_date = hsd.date() if isinstance(hsd, datetime) else (hsd if isinstance(hsd, date) else None)
                if hsd_date and (hsd_date - today).days <= 30:
                    warnings.append(f"Lô '{so_lo}' của '{ten_thuoc}' sắp hết hạn ({hsd_date.isoformat()}).")

                thanh_tien = round(so_luong_lay * gia_ban, 2)
                tong_tien = round(tong_tien + thanh_tien, 2)
                chi_tiet_du_kien.append(
                    {
                        "MaThuoc": ma_thuoc,
                        "TenThuoc": ten_thuoc,
                        "DonViBanLe": don_vi_ban_le,
                        "MaLo": ma_lo,
                        "SoLo": so_lo,
                        "HanSuDung": hsd_date.isoformat() if hsd_date else str(hsd),
                        "SoLuongBan": so_luong_lay,
                        "TonLoHienTai": ton_lo,
                        "DonGiaBan": gia_ban,
                        "ThanhTien": thanh_tien,
                    }
                )

    return {
        "TongTien": tong_tien,
        "CanDonBacSi": can_don_bac_si,
        "chi_tiet": chi_tiet_du_kien,
        "warnings": warnings,
    }


def lay_danh_sach_hoa_don(
    limit: int = 50,
    tu_ngay: Optional[str] = None,
    den_ngay: Optional[str] = None,
    tu_khoa: Optional[str] = None,
):
    tu_iso, den_iso = _validate_date_range(tu_ngay, den_ngay)
    where_clauses = []
    params: list[Any] = [int(limit)]

    if tu_iso:
        where_clauses.append("CAST(hd.NgayLap AS DATE) >= ?")
        params.append(tu_iso)
    if den_iso:
        where_clauses.append("CAST(hd.NgayLap AS DATE) <= ?")
        params.append(den_iso)
    if tu_khoa and tu_khoa.strip():
        kw = f"%{tu_khoa.strip()}%"
        where_clauses.append(
            "(CAST(hd.MaHD AS VARCHAR(20)) LIKE ? OR kh.HoTen LIKE ? OR kh.SoDienThoai LIKE ? OR hd.ThongTinDonBacSi LIKE ?)"
        )
        params.extend([kw, kw, kw, kw])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"""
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
            {where_sql}
            ORDER BY hd.NgayLap DESC, hd.MaHD DESC
            """,
            tuple(params),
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