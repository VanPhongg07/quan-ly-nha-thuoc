from config.database import db_session


def lay_lo_sap_het_han(so_ngay: int = 30):
    with db_session() as conn:
        cursor = conn.cursor()
        query = """
            SELECT
                l.MaLo,
                t.TenThuoc,
                l.SoLo,
                l.HanSuDung,
                l.SoLuongTon,
                DATEDIFF(day, CAST(GETDATE() AS DATE), l.HanSuDung) AS SoNgayConLai
            FROM LoThuoc l
            JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
            WHERE l.SoLuongTon > 0
              AND l.HanSuDung <= DATEADD(day, ?, CAST(GETDATE() AS DATE))
            ORDER BY l.HanSuDung ASC
        """
        cursor.execute(query, (so_ngay,))
        rows = cursor.fetchall()
        return [
            {
                "MaLo": r[0],
                "TenThuoc": r[1],
                "SoLo": r[2],
                "HanSuDung": str(r[3]),
                "SoLuongTon": int(r[4]),
                "SoNgayConLai": int(r[5]),
            }
            for r in rows
        ]


def lay_thuoc_ton_thap(nguong_toi_thieu: int = 10):
    with db_session() as conn:
        cursor = conn.cursor()
        query = """
            SELECT
                t.MaThuoc,
                t.TenThuoc,
                t.DonViTinh,
                COALESCE(SUM(l.SoLuongTon), 0) AS TongTon
            FROM Thuoc t
            LEFT JOIN LoThuoc l ON t.MaThuoc = l.MaThuoc AND l.HanSuDung >= CAST(GETDATE() AS DATE)
            GROUP BY t.MaThuoc, t.TenThuoc, t.DonViTinh
            HAVING COALESCE(SUM(l.SoLuongTon), 0) <= ?
            ORDER BY TongTon ASC, t.TenThuoc ASC
        """
        cursor.execute(query, (nguong_toi_thieu,))
        rows = cursor.fetchall()
        return [
            {
                "MaThuoc": r[0],
                "TenThuoc": r[1],
                "DonViTinh": r[2],
                "TongTon": int(r[3]),
            }
            for r in rows
        ]