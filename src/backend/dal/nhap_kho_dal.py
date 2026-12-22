from config.database import get_connection

def lay_danh_sach_lo_thuoc():
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        SELECT l.MaLo, t.TenThuoc, t.DonViTinh, l.SoLo, l.NgaySanXuat, l.HanSuDung, l.GiaNhap, l.SoLuongTon
        FROM LoThuoc l
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        ORDER BY l.HanSuDung ASC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "MaLo": r[0],
            "TenThuoc": r[1],
            "DonViTinh": r[2],
            "SoLo": r[3],
            "NgaySanXuat": str(r[4]) if r[4] else None,
            "HanSuDung": str(r[5]),
            "GiaNhap": float(r[6]),
            "SoLuongTon": r[7]
        }
        for r in rows
    ]

def tao_phieu_nhap_kho(ma_ncc: int, ma_nd: int, chi_tiet: list):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        tong_tien = sum(item["SoLuong"] * item["GiaNhap"] for item in chi_tiet)
        cursor.execute(
            "INSERT INTO PhieuNhap (MaNCC, MaND, NgayNhap, TongTien) OUTPUT INSERTED.MaPN VALUES (?, ?, GETDATE(), ?)",
            (ma_ncc, ma_nd, tong_tien)
        )
        ma_pn = cursor.fetchone()[0]

        for item in chi_tiet:
            cursor.execute(
                """
                INSERT INTO LoThuoc (MaThuoc, SoLo, NgaySanXuat, HanSuDung, GiaNhap, SoLuongTon)
                OUTPUT INSERTED.MaLo
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (item["MaThuoc"], item["SoLo"], item["NgaySanXuat"], item["HanSuDung"], item["GiaNhap"], item["SoLuong"])
            )
            ma_lo = cursor.fetchone()[0]

            cursor.execute(
                "INSERT INTO ChiTietPhieuNhap (MaPN, MaLo, SoLuong, DonGiaNhap) VALUES (?, ?, ?, ?)",
                (ma_pn, ma_lo, item["SoLuong"], item["GiaNhap"])
            )

        conn.commit()
        return {"MaPN": ma_pn, "TongTien": tong_tien}
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()