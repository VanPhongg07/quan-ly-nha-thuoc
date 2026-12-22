from config.database import db_session


def tim_nguoi_dung_theo_ten(ten_dang_nhap: str):
    with db_session() as conn:
        cursor = conn.cursor()
        query = """
            SELECT MaND, TenDangNhap, MatKhauHash, HoTen, VaiTro, TrangThai
            FROM NguoiDung
            WHERE TenDangNhap = ?
        """
        cursor.execute(query, (ten_dang_nhap,))
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "MaND": int(row[0]),
            "TenDangNhap": row[1],
            "MatKhauHash": row[2],
            "HoTen": row[3] or row[1],
            "VaiTro": row[4] or "DuocSi",
            "TrangThai": bool(row[5]) if row[5] is not None else True,
        }