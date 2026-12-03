from config.db import get_db_connection

def get_all_ncc():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT MaNCC, TenNCC, SoDienThoai, DiaChi
        FROM NhaCungCap
        WHERE TrangThai = 1
        ORDER BY MaNCC DESC
    """)
    columns = [col[0] for col in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return rows

def create_ncc(data: dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO NhaCungCap (TenNCC, SoDienThoai, DiaChi, TrangThai)
        VALUES (?, ?, ?, 1)
    """, (data["TenNCC"], data["SoDienThoai"], data["DiaChi"]))
    conn.commit()
    cursor.close()
    conn.close()

def update_ncc(ma_ncc: int, data: dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE NhaCungCap
        SET TenNCC = ?, SoDienThoai = ?, DiaChi = ?
        WHERE MaNCC = ? AND TrangThai = 1
    """, (data["TenNCC"], data["SoDienThoai"], data["DiaChi"], ma_ncc))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected > 0

def soft_delete_ncc(ma_ncc: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE NhaCungCap SET TrangThai = 0 WHERE MaNCC = ?", (ma_ncc,))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected > 0