from typing import Optional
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
                DATEDIFF(day, CAST(GETDATE() AS DATE), l.HanSuDung) AS SoNgayConLai,
                t.DonViBanLe,
                l.TrangThai
            FROM LoThuoc l
            JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
            WHERE l.SoLuongTon > 0
              AND l.TrangThai IN (N'ConHan', N'HetHan')
              AND l.HanSuDung <= DATEADD(day, ?, CAST(GETDATE() AS DATE))
            ORDER BY l.HanSuDung ASC, l.MaLo ASC
        """
        cursor.execute(query, (int(so_ngay),))
        rows = cursor.fetchall()
        return [
            {
                "MaLo": int(r[0]),
                "TenThuoc": r[1],
                "SoLo": r[2],
                "HanSuDung": str(r[3]),
                "SoLuongTon": int(r[4]),
                "SoNgayConLai": int(r[5]),
                "DonViBanLe": r[6],
                "TrangThai": r[7],
            }
            for r in rows
        ]


def lay_thuoc_ton_thap(nguong_toi_thieu: Optional[int] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        if nguong_toi_thieu is None:
            query = """
                SELECT
                    t.MaThuoc,
                    t.TenThuoc,
                    t.DonViBanLe,
                    t.TonToiThieu,
                    COALESCE(SUM(
                        CASE
                            WHEN l.TrangThai = N'ConHan' AND l.HanSuDung >= CAST(GETDATE() AS DATE)
                            THEN l.SoLuongTon
                            ELSE 0
                        END
                    ), 0) AS TongTonKhaDung
                FROM Thuoc t
                LEFT JOIN LoThuoc l ON t.MaThuoc = l.MaThuoc
                WHERE t.TrangThai = 1
                GROUP BY t.MaThuoc, t.TenThuoc, t.DonViBanLe, t.TonToiThieu
                HAVING COALESCE(SUM(
                    CASE
                        WHEN l.TrangThai = N'ConHan' AND l.HanSuDung >= CAST(GETDATE() AS DATE)
                        THEN l.SoLuongTon
                        ELSE 0
                    END
                ), 0) <= t.TonToiThieu
                ORDER BY TongTonKhaDung ASC, t.TenThuoc ASC
            """
            cursor.execute(query)
        else:
            query = """
                SELECT
                    t.MaThuoc,
                    t.TenThuoc,
                    t.DonViBanLe,
                    t.TonToiThieu,
                    COALESCE(SUM(
                        CASE
                            WHEN l.TrangThai = N'ConHan' AND l.HanSuDung >= CAST(GETDATE() AS DATE)
                            THEN l.SoLuongTon
                            ELSE 0
                        END
                    ), 0) AS TongTonKhaDung
                FROM Thuoc t
                LEFT JOIN LoThuoc l ON t.MaThuoc = l.MaThuoc
                WHERE t.TrangThai = 1
                GROUP BY t.MaThuoc, t.TenThuoc, t.DonViBanLe, t.TonToiThieu
                HAVING COALESCE(SUM(
                    CASE
                        WHEN l.TrangThai = N'ConHan' AND l.HanSuDung >= CAST(GETDATE() AS DATE)
                        THEN l.SoLuongTon
                        ELSE 0
                    END
                ), 0) <= ?
                ORDER BY TongTonKhaDung ASC, t.TenThuoc ASC
            """
            cursor.execute(query, (int(nguong_toi_thieu),))

        rows = cursor.fetchall()
        return [
            {
                "MaThuoc": int(r[0]),
                "TenThuoc": r[1],
                "DonViBanLe": r[2],
                "DonViTinh": r[2],
                "TonToiThieu": int(r[3]),
                "TongTonKhaDung": int(r[4]),
                "TongTon": int(r[4]),
            }
            for r in rows
        ]


def lay_tong_quan_ton_kho(
    tu_khoa: Optional[str] = None,
    chi_con_hang: bool = False,
    chi_ton_thap: bool = False,
):
    with db_session() as conn:
        cursor = conn.cursor()
        params = []
        where_clauses = ["t.TrangThai = 1"]
        if tu_khoa and tu_khoa.strip():
            kw = f"%{tu_khoa.strip()}%"
            where_clauses.append("(t.TenThuoc LIKE ? OR t.HoatChat LIKE ? OR t.MaVach LIKE ?)")
            params.extend([kw, kw, kw])

        ton_expr = """COALESCE(SUM(
                    CASE
                        WHEN l.TrangThai = N'ConHan' AND l.HanSuDung >= CAST(GETDATE() AS DATE)
                        THEN l.SoLuongTon
                        ELSE 0
                    END
                ), 0)"""
        having_parts = []
        if chi_con_hang:
            having_parts.append(f"{ton_expr} > 0")
        if chi_ton_thap:
            having_parts.append(f"{ton_expr} <= t.TonToiThieu")
        having_clause = f"HAVING {' AND '.join(having_parts)}" if having_parts else ""

        query = f"""
            SELECT
                t.MaThuoc,
                t.MaVach,
                t.TenThuoc,
                t.HoatChat,
                t.DonViBanLe,
                t.GiaBanLe,
                t.TonToiThieu,
                t.LaThuocKeDon,
                {ton_expr} AS TonKhaDung,
                COALESCE(SUM(
                    CASE
                        WHEN l.TrangThai = N'HetHan' OR (l.TrangThai = N'ConHan' AND l.HanSuDung < CAST(GETDATE() AS DATE))
                        THEN l.SoLuongTon
                        ELSE 0
                    END
                ), 0) AS TonHetHan,
                COUNT(DISTINCT CASE WHEN l.SoLuongTon > 0 AND l.TrangThai <> N'DaHuy' THEN l.MaLo END) AS SoLoDangTon
            FROM Thuoc t
            LEFT JOIN LoThuoc l ON t.MaThuoc = l.MaThuoc
            WHERE {' AND '.join(where_clauses)}
            GROUP BY
                t.MaThuoc,
                t.MaVach,
                t.TenThuoc,
                t.HoatChat,
                t.DonViBanLe,
                t.GiaBanLe,
                t.TonToiThieu,
                t.LaThuocKeDon
            {having_clause}
            ORDER BY TonKhaDung ASC, t.TenThuoc ASC
        """
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        result = []
        for r in rows:
            ton_kha_dung = int(r[8])
            ton_het_han = int(r[9])
            ton_toi_thieu = int(r[6])
            muc_do = (
                "het_hang"
                if ton_kha_dung == 0
                else ("ton_thap" if ton_kha_dung <= ton_toi_thieu else "on_dinh")
            )
            result.append(
                {
                    "MaThuoc": int(r[0]),
                    "MaVach": r[1] or "",
                    "TenThuoc": r[2],
                    "HoatChat": r[3] or "",
                    "DonViBanLe": r[4],
                    "DonViTinh": r[4],
                    "GiaBanLe": float(r[5]),
                    "GiaBan": float(r[5]),
                    "TonToiThieu": ton_toi_thieu,
                    "LaThuocKeDon": bool(r[7]),
                    "TonKhaDung": ton_kha_dung,
                    "TonHetHan": ton_het_han,
                    "TongTon": ton_kha_dung + ton_het_han,
                    "SoLoDangTon": int(r[10]),
                    "CanhBaoTonThap": ton_kha_dung <= ton_toi_thieu,
                    "MucDo": muc_do,
                }
            )
        return result


def lay_chi_tiet_ton_theo_lo(ma_thuoc: Optional[int] = None, trang_thai: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        params = []
        where_clauses = ["l.SoLuongTon > 0"]
        if ma_thuoc is not None:
            where_clauses.append("l.MaThuoc = ?")
            params.append(int(ma_thuoc))
        if trang_thai and trang_thai.strip():
            where_clauses.append("l.TrangThai = ?")
            params.append(trang_thai.strip())

        query = f"""
            SELECT
                l.MaLo,
                l.MaThuoc,
                t.TenThuoc,
                t.DonViBanLe,
                l.SoLo,
                l.NgaySanXuat,
                l.HanSuDung,
                l.GiaNhapCoBan,
                l.SoLuongTon,
                l.TrangThai,
                DATEDIFF(day, CAST(GETDATE() AS DATE), l.HanSuDung) AS SoNgayConLai
            FROM LoThuoc l
            JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
            WHERE {' AND '.join(where_clauses)}
            ORDER BY l.HanSuDung ASC, l.MaLo ASC
        """
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [
            {
                "MaLo": int(r[0]),
                "MaThuoc": int(r[1]),
                "TenThuoc": r[2],
                "DonViBanLe": r[3],
                "SoLo": r[4],
                "NgaySanXuat": str(r[5]),
                "HanSuDung": str(r[6]),
                "GiaNhapCoBan": float(r[7]),
                "SoLuongTon": int(r[8]),
                "TrangThai": r[9],
                "SoNgayConLai": int(r[10]),
            }
            for r in rows
        ]