from config.database import db_session


def lay_lo_kha_dung_fefo(cursor, ma_thuoc: int, lock_rows: bool = False):
    lock_hint = "WITH (UPDLOCK, ROWLOCK)" if lock_rows else ""
    query = f"""
        SELECT MaLo, SoLo, HanSuDung, SoLuongTon
        FROM LoThuoc {lock_hint}
        WHERE MaThuoc = ?
          AND TrangThai = N'ConHan'
          AND SoLuongTon > 0
          AND HanSuDung >= CAST(GETDATE() AS DATE)
        ORDER BY HanSuDung ASC, MaLo ASC
    """
    cursor.execute(query, (ma_thuoc,))
    return cursor.fetchall()


def lay_don_gia_ban_thuoc(cursor, ma_thuoc: int):
    cursor.execute(
        "SELECT TenThuoc, GiaBanLe, DonViBanLe, LaThuocKeDon FROM Thuoc WHERE MaThuoc = ? AND TrangThai = 1",
        (ma_thuoc,),
    )
    row = cursor.fetchone()
    if not row:
        raise ValueError(f"Không tìm thấy thuốc với mã {ma_thuoc}")
    return row[0], float(row[1]), row[2], bool(row[3])


def tao_hoa_don_fefo(ma_nd: int, items: list, ma_kh: int | None = None, thong_tin_don_bs: str | None = None):
    don_bs_clean = thong_tin_don_bs.strip() if isinstance(thong_tin_don_bs, str) and thong_tin_don_bs.strip() else None
    aggregated: dict[int, int] = {}
    for item in items:
        ma_thuoc = int(item.get("MaThuoc") or item.get("maThuoc"))
        so_luong_can = int(item.get("SoLuongBan") or item.get("SoLuong") or item.get("soLuongMua"))
        if ma_thuoc <= 0:
            raise ValueError("Mã thuốc phải lớn hơn 0.")
        if so_luong_can <= 0:
            raise ValueError(f"Số lượng bán cho thuốc #{ma_thuoc} phải lớn hơn 0.")
        aggregated[ma_thuoc] = aggregated.get(ma_thuoc, 0) + so_luong_can

    with db_session() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                UPDATE LoThuoc
                SET TrangThai = N'HetHan'
                WHERE TrangThai = N'ConHan' AND HanSuDung < CAST(GETDATE() AS DATE)
                """
            )
            tong_tien = 0.0
            phan_bo_chi_tiet = []

            for ma_thuoc, so_luong_can in aggregated.items():
                ten_thuoc, gia_ban, don_vi, la_thuoc_ke_don = lay_don_gia_ban_thuoc(cursor, ma_thuoc)
                if la_thuoc_ke_don and not don_bs_clean:
                    raise ValueError(
                        f"Thuốc kê đơn '{ten_thuoc}' bắt buộc nhập thông tin đơn bác sĩ."
                    )

                lo_rows = lay_lo_kha_dung_fefo(cursor, ma_thuoc, lock_rows=True)
                tong_kha_dung = sum(int(r[3]) for r in lo_rows)
                if tong_kha_dung < so_luong_can:
                    raise ValueError(
                        f"Thuốc '{ten_thuoc}' chỉ còn {tong_kha_dung} {don_vi} khả dụng (cần {so_luong_can})."
                    )

                con_lai = so_luong_can
                for ma_lo, so_lo, hsd, ton_lo in lo_rows:
                    if con_lai <= 0:
                        break
                    ton_hien_tai = int(ton_lo)
                    sl_xuat = min(ton_hien_tai, con_lai)
                    ton_moi = ton_hien_tai - sl_xuat
                    con_lai -= sl_xuat

                    cursor.execute(
                        "UPDATE LoThuoc SET SoLuongTon = ? WHERE MaLo = ?",
                        (ton_moi, ma_lo),
                    )
                    thanh_tien_dong = round(sl_xuat * gia_ban, 2)
                    tong_tien = round(tong_tien + thanh_tien_dong, 2)

                    phan_bo_chi_tiet.append(
                        {
                            "MaThuoc": ma_thuoc,
                            "TenThuoc": ten_thuoc,
                            "DonViBanLe": don_vi,
                            "MaLo": int(ma_lo),
                            "SoLo": so_lo,
                            "HanSuDung": str(hsd),
                            "SoLuongBan": sl_xuat,
                            "DonGiaBan": gia_ban,
                            "ThanhTien": thanh_tien_dong,
                        }
                    )

            cursor.execute(
                """
                INSERT INTO HoaDon (MaND, MaKH, ThongTinDonBacSi, NgayLap, TongTien)
                OUTPUT INSERTED.MaHD
                VALUES (?, ?, ?, GETDATE(), ?)
                """,
                (int(ma_nd), ma_kh, thong_tin_don_bs, tong_tien),
            )
            ma_hd = int(cursor.fetchone()[0])

            merged_by_lot: dict[int, dict] = {}
            for ct in phan_bo_chi_tiet:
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

            conn.commit()
            return {
                "MaHD": ma_hd,
                "TongTien": tong_tien,
                "chi_tiet": phan_bo_chi_tiet,
                "ChiTietXuatLo": phan_bo_chi_tiet,
            }
        except Exception:
            conn.rollback()
            raise