from config.db import get_db_connection

def get_user_by_username(ten_dang_nhap: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT MaND, TenDangNhap, MatKhauHash, HoTen, VaiTro, TrangThai
        FROM NguoiDung
        WHERE TenDangNhap = ? AND TrangThai = 1
    """, (ten_dang_nhap,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if not row:
        return None
    return {
        "MaND": row[0],
        "TenDangNhap": row[1],
        "MatKhauHash": row[2],
        "HoTen": row[3],
        "VaiTro": row[4],
        "TrangThai": row[5]
    }