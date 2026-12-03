from decimal import Decimal
from config.db import get_db_connection

def get_all_thuoc(keyword: str = ""):
    conn = get_db_connection()
    cursor = conn.cursor()
    like_kw = f"%{keyword}%"
    cursor.execute("""
        SELECT MaThuoc, MaVach, TenThuoc, HoatChat, DonViNhap,
               DonViBanLe, TyLeQuyDoi, GiaBanLe, TonToiThieu, LaThuocKeDon
        FROM Thuoc
        WHERE TrangThai = 1
          AND (TenThuoc LIKE ? OR HoatChat LIKE ? OR MaVach LIKE ?)
        ORDER BY MaThuoc DESC
    """, (like_kw, like_kw, like_kw))
    columns = [col[0] for col in cursor.description]
    rows = []
    for row in cursor.fetchall():
        item = {}
        for col, val in zip(columns, row):
            if isinstance(val, Decimal):
                item[col] = float(val)
            elif col == "LaThuocKeDon":
                item[col] = bool(val)
            else:
                item[col] = val
        rows.append(item)
    cursor.close()
    conn.close()
    return rows

def create_thuoc(data: dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO Thuoc (MaVach, TenThuoc, HoatChat, DonViNhap, DonViBanLe,
                           TyLeQuyDoi, GiaBanLe, TonToiThieu, LaThuocKeDon, TrangThai)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
    """, (
        data["MaVach"], data["TenThuoc"], data["HoatChat"],
        data["DonViNhap"], data["DonViBanLe"], data["TyLeQuyDoi"],
        data["GiaBanLe"], data["TonToiThieu"], 1 if data["LaThuocKeDon"] else 0
    ))
    conn.commit()
    cursor.close()
    conn.close()

def update_thuoc(ma_thuoc: int, data: dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE Thuoc
        SET MaVach = ?, TenThuoc = ?, HoatChat = ?, DonViNhap = ?,
            DonViBanLe = ?, TyLeQuyDoi = ?, GiaBanLe = ?,
            TonToiThieu = ?, LaThuocKeDon = ?
        WHERE MaThuoc = ? AND TrangThai = 1
    """, (
        data["MaVach"], data["TenThuoc"], data["HoatChat"],
        data["DonViNhap"], data["DonViBanLe"], data["TyLeQuyDoi"],
        data["GiaBanLe"], data["TonToiThieu"],
        1 if data["LaThuocKeDon"] else 0, ma_thuoc
    ))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected > 0

def soft_delete_thuoc(ma_thuoc: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Thuoc SET TrangThai = 0 WHERE MaThuoc = ?", (ma_thuoc,))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    return affected > 0