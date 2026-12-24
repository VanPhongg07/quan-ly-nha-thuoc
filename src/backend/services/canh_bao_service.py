from datetime import date, datetime
from typing import Any
from config.database import db_session


def _to_date(val: Any):
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return None


def get_canh_bao_tong_hop(sap_het_han_ngay: int = 30):
    """
    Tổng hợp cảnh báo thuốc sắp hết hạn, lô đã hết hạn và thuốc dưới tồn kho tối thiểu
    theo schema bảng Thuoc và LoThuoc của [QLNHATHUOC].
    """
    today = date.today()
    canh_bao_sap_het_han = []
    canh_bao_het_han = []
    canh_bao_ton_thap = []

    with db_session() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                lt.MaLo,
                lt.MaThuoc,
                t.TenThuoc,
                t.HoatChat,
                t.DonViBanLe,
                lt.SoLo,
                lt.HanSuDung,
                lt.SoLuongTon,
                lt.TrangThai
            FROM LoThuoc lt
            JOIN Thuoc t ON lt.MaThuoc = t.MaThuoc
            WHERE lt.SoLuongTon > 0
              AND lt.TrangThai IN (N'ConHan', N'HetHan')
            ORDER BY lt.HanSuDung ASC, lt.MaLo ASC
            """
        )
        for row in cursor.fetchall():
            ma_lo = int(row[0])
            ma_thuoc = int(row[1])
            ten_thuoc = row[2]
            hoat_chat = row[3] or ""
            don_vi_ban_le = row[4]
            so_lo = row[5]
            hsd_date = _to_date(row[6])
            ton_lo = int(row[7])
            trang_thai_lo = row[8]

            so_ngay_con_lai = (hsd_date - today).days if hsd_date else None
            item = {
                "MaLo": ma_lo,
                "MaThuoc": ma_thuoc,
                "TenThuoc": ten_thuoc,
                "HoatChat": hoat_chat,
                "DonViBanLe": don_vi_ban_le,
                "SoLo": so_lo,
                "HanSuDung": hsd_date.isoformat() if hsd_date else str(row[6]),
                "SoLuongTon": ton_lo,
                "TrangThaiLo": trang_thai_lo,
                "SoNgayConLai": so_ngay_con_lai,
            }

            if trang_thai_lo == "HetHan" or (so_ngay_con_lai is not None and so_ngay_con_lai < 0):
                canh_bao_het_han.append(item)
            elif so_ngay_con_lai is not None and so_ngay_con_lai <= int(sap_het_han_ngay):
                canh_bao_sap_het_han.append(item)

        cursor.execute(
            """
            SELECT
                t.MaThuoc,
                t.TenThuoc,
                t.HoatChat,
                t.DonViBanLe,
                t.TonToiThieu,
                COALESCE(SUM(
                    CASE
                        WHEN lt.TrangThai = N'ConHan' AND lt.HanSuDung >= CAST(GETDATE() AS DATE)
                        THEN lt.SoLuongTon
                        ELSE 0
                    END
                ), 0) AS TongTonKhaDung
            FROM Thuoc t
            LEFT JOIN LoThuoc lt ON t.MaThuoc = lt.MaThuoc
            WHERE t.TrangThai = 1
            GROUP BY
                t.MaThuoc,
                t.TenThuoc,
                t.HoatChat,
                t.DonViBanLe,
                t.TonToiThieu
            HAVING COALESCE(SUM(
                CASE
                    WHEN lt.TrangThai = N'ConHan' AND lt.HanSuDung >= CAST(GETDATE() AS DATE)
                    THEN lt.SoLuongTon
                    ELSE 0
                END
            ), 0) <= t.TonToiThieu
            ORDER BY TongTonKhaDung ASC, t.MaThuoc ASC
            """
        )
        for row in cursor.fetchall():
            canh_bao_ton_thap.append(
                {
                    "MaThuoc": int(row[0]),
                    "TenThuoc": row[1],
                    "HoatChat": row[2] or "",
                    "DonViBanLe": row[3],
                    "TonToiThieu": int(row[4]),
                    "TongTonKhaDung": int(row[5]),
                }
            )

    return {
        "sap_het_han": canh_bao_sap_het_han,
        "het_han": canh_bao_het_han,
        "ton_thap": canh_bao_ton_thap,
        "tong_canh_bao": (
            len(canh_bao_sap_het_han)
            + len(canh_bao_het_han)
            + len(canh_bao_ton_thap)
        ),
    }