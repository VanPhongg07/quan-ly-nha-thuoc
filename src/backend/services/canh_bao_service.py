from config.database import get_connection


def _rows_to_dicts(cursor):
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def lay_thuoc_sap_het_han(so_ngay: int = 30):
    sql = """
        SELECT
            l.MaLo,
            t.MaThuoc,
            t.TenThuoc,
            l.SoLo,
            l.HanSuDung,
            l.SoLuongTon,
            DATEDIFF(day, GETDATE(), l.HanSuDung) AS SoNgayConLai
        FROM LoThuoc l
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE l.SoLuongTon > 0
          AND DATEDIFF(day, GETDATE(), l.HanSuDung) <= ?
        ORDER BY l.HanSuDung ASC
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, (so_ngay,))
        return _rows_to_dicts(cursor)


def lay_thuoc_ton_kho_thap():
    sql = """
        SELECT
            t.MaThuoc,
            t.TenThuoc,
            t.TonToiThieu,
            COALESCE(SUM(l.SoLuongTon), 0) AS TongTonKhaDung
        FROM Thuoc t
        LEFT JOIN LoThuoc l
            ON t.MaThuoc = l.MaThuoc
           AND l.HanSuDung > GETDATE()
        GROUP BY t.MaThuoc, t.TenThuoc, t.TonToiThieu
        HAVING COALESCE(SUM(l.SoLuongTon), 0) <= t.TonToiThieu
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        return _rows_to_dicts(cursor)