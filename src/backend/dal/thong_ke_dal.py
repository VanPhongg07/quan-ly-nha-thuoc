from datetime import date
from config.database import db_session


def lay_thong_ke_theo_khoang_ngay(tu_ngay: date, den_ngay: date):
    with db_session() as conn:
        cursor = conn.cursor()

        # 1. Tổng hợp doanh thu bán hàng theo khoảng ngày
        cursor.execute(
            """
            SELECT
                COUNT(DISTINCT hd.MaHD) AS SoHoaDon,
                COALESCE(SUM(ct.SoLuongBan), 0) AS TongSoLuongBan,
                COALESCE(SUM(ct.SoLuongBan * ct.DonGiaBan), 0) AS TongDoanhThu
            FROM HoaDon hd
            LEFT JOIN ChiTietHoaDon ct ON hd.MaHD = ct.MaHD
            WHERE CAST(hd.NgayLap AS DATE) >= ?
              AND CAST(hd.NgayLap AS DATE) <= ?
            """,
            (tu_ngay, den_ngay),
        )
        row_ban = cursor.fetchone()
        tong_ban = {
            "SoHoaDon": int(row_ban[0] or 0),
            "TongSoLuongBan": int(row_ban[1] or 0),
            "TongDoanhThu": float(row_ban[2] or 0.0),
        }

        # 2. Tổng hợp nhập kho theo khoảng ngày
        cursor.execute(
            """
            SELECT
                COUNT(DISTINCT pn.MaPN) AS SoPhieuNhap,
                COALESCE(SUM(ct.SoLuongNhap), 0) AS TongSoLuongNhap,
                COALESCE(SUM(ct.SoLuongNhap * ct.DonGiaNhap), 0) AS TongTienNhap
            FROM PhieuNhap pn
            LEFT JOIN ChiTietPhieuNhap ct ON pn.MaPN = ct.MaPN
            WHERE CAST(pn.NgayNhap AS DATE) >= ?
              AND CAST(pn.NgayNhap AS DATE) <= ?
            """,
            (tu_ngay, den_ngay),
        )
        row_nhap = cursor.fetchone()
        tong_nhap = {
            "SoPhieuNhap": int(row_nhap[0] or 0),
            "TongSoLuongNhap": int(row_nhap[1] or 0),
            "TongTienNhap": float(row_nhap[2] or 0.0),
        }

        # 3. Chuỗi số liệu theo từng ngày có phát sinh bán hàng
        cursor.execute(
            """
            SELECT
                CAST(hd.NgayLap AS DATE) AS Ngay,
                COUNT(DISTINCT hd.MaHD) AS SoHoaDon,
                COALESCE(SUM(ct.SoLuongBan * ct.DonGiaBan), 0) AS DoanhThu
            FROM HoaDon hd
            LEFT JOIN ChiTietHoaDon ct ON hd.MaHD = ct.MaHD
            WHERE CAST(hd.NgayLap AS DATE) >= ?
              AND CAST(hd.NgayLap AS DATE) <= ?
            GROUP BY CAST(hd.NgayLap AS DATE)
            ORDER BY Ngay ASC
            """,
            (tu_ngay, den_ngay),
        )
        ban_theo_ngay = {
            str(r[0]): {
                "Ngay": str(r[0]),
                "SoHoaDon": int(r[1] or 0),
                "DoanhThu": float(r[2] or 0.0),
                "SoPhieuNhap": 0,
                "TienNhap": 0.0,
            }
            for r in cursor.fetchall()
        }

        # 4. Chuỗi số liệu theo từng ngày có phát sinh nhập kho
        cursor.execute(
            """
            SELECT
                CAST(pn.NgayNhap AS DATE) AS Ngay,
                COUNT(DISTINCT pn.MaPN) AS SoPhieuNhap,
                COALESCE(SUM(ct.SoLuongNhap * ct.DonGiaNhap), 0) AS TienNhap
            FROM PhieuNhap pn
            LEFT JOIN ChiTietPhieuNhap ct ON pn.MaPN = ct.MaPN
            WHERE CAST(pn.NgayNhap AS DATE) >= ?
              AND CAST(pn.NgayNhap AS DATE) <= ?
            GROUP BY CAST(pn.NgayNhap AS DATE)
            ORDER BY Ngay ASC
            """,
            (tu_ngay, den_ngay),
        )
        for r in cursor.fetchall():
            ngay_str = str(r[0])
            if ngay_str not in ban_theo_ngay:
                ban_theo_ngay[ngay_str] = {
                    "Ngay": ngay_str,
                    "SoHoaDon": 0,
                    "DoanhThu": 0.0,
                    "SoPhieuNhap": int(r[1] or 0),
                    "TienNhap": float(r[2] or 0.0),
                }
            else:
                ban_theo_ngay[ngay_str]["SoPhieuNhap"] = int(r[1] or 0)
                ban_theo_ngay[ngay_str]["TienNhap"] = float(r[2] or 0.0)

        chi_tiet_theo_ngay = [
            ban_theo_ngay[k] for k in sorted(ban_theo_ngay.keys())
        ]

        return {
            "TongBan": tong_ban,
            "TongNhap": tong_nhap,
            "ChiTietTheoNgay": chi_tiet_theo_ngay,
        }