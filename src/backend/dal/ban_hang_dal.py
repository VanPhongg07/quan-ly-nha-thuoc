from config.database import db_session


def lay_lo_kha_dung_fefo(cursor, ma_thuoc: int):
    query = """
        SELECT MaLo, SoLo, HanSuDung, SoLuongTon
        FROM LoThuoc
        WHERE MaThuoc = ?
          AND SoLuongTon > 0
          AND HanSuDung >= CAST(GETDATE() AS DATE)
        ORDER BY HanSuDung ASC, MaLo ASC
    """
    cursor.execute(query, (ma_thuoc,))
    return cursor.fetchall()


def lay_don_gia_ban_thuoc(cursor, ma_thuoc: int):
    cursor.execute("SELECT TenThuoc, GiaBan FROM Thuoc WHERE MaThuoc = ?", (ma_thuoc,))
    row = cursor.fetchone()
    if not row:
        raise ValueError(f"Không tìm thấy thuốc với mã {ma_thuoc}")
    return row[0], float(row[1])


def tao_hoa_don_fefo(ma_nd: int, items: list):
    with db_session() as conn:
        cursor = conn.cursor()
        try:
            tong_tien = 0.0
            phan_bo_chi_tiet = []

            for item in items:
                ma_thuoc = item["MaThuoc"]
                so_luong_can = item["SoLuong"]
                ten_thuoc, gia_ban = lay_don_gia_ban_thuoc(cursor, ma_thuoc)

                lo_rows = lay_lo_kha_dung_fefo(cursor, ma_thuoc)
                tong_kha_dung = sum(int(r[3]) for r in lo_rows)
                if tong_kha_dung < so_luong_can:
                    raise ValueError(
                        f"Thuốc '{ten_thuoc}' chỉ còn {tong_kha_dung} sản phẩm khả dụng (cần {so_luong_can})."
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
                    thanh_tien_dong = sl_xuat * gia_ban
                    tong_tien += thanh_tien_dong

                    phan_bo_chi_tiet.append(
                        {
                            "MaThuoc": ma_thuoc,
                            "TenThuoc": ten_thuoc,
                            "MaLo": ma_lo,
                            "SoLo": so_lo,
                            "HanSuDung": str(hsd),
                            "SoLuong": sl_xuat,
                            "DonGiaBan": gia_ban,
                            "ThanhTien": thanh_tien_dong,
                        }
                    )

            cursor.execute(
                """
                INSERT INTO HoaDon (MaND, NgayLap, TongTien)
                OUTPUT INSERTED.MaHD
                VALUES (?, GETDATE(), ?)
                """,
                (ma_nd, tong_tien),
            )
            ma_hd = cursor.fetchone()[0]

            for ct in phan_bo_chi_tiet:
                cursor.execute(
                    """
                    INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuong, DonGiaBan, ThanhTien)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (ma_hd, ct["MaLo"], ct["SoLuong"], ct["DonGiaBan"], ct["ThanhTien"]),
                )

            conn.commit()
            return {
                "MaHD": ma_hd,
                "TongTien": tong_tien,
                "ChiTietXuatLo": phan_bo_chi_tiet,
            }
        except Exception:
            conn.rollback()
            raise