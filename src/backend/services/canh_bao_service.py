from datetime import date, datetime
from typing import Any, Optional

from config.database import db_session
from dal.canh_bao_dal import (
    lay_chi_tiet_ton_theo_lo,
    lay_lo_sap_het_han,
    lay_thuoc_ton_thap,
    lay_tong_quan_ton_kho,
)


def _to_date(val: Any):
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return None


def lay_thuoc_sap_het_han(so_ngay: int = 30):
    return lay_lo_sap_het_han(so_ngay=so_ngay)


def lay_thuoc_ton_kho_thap(nguong_toi_thieu: Optional[int] = None):
    return lay_thuoc_ton_thap(nguong_toi_thieu=nguong_toi_thieu)


def get_canh_bao_tong_hop(
    so_ngay_het_han: int = 30,
    nguong_ton_thap: Optional[int] = None,
):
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
            elif so_ngay_con_lai is not None and so_ngay_con_lai <= int(so_ngay_het_han):
                canh_bao_sap_het_han.append(item)

        if nguong_ton_thap is None:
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
        else:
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
                ), 0) <= ?
                ORDER BY TongTonKhaDung ASC, t.MaThuoc ASC
                """,
                (int(nguong_ton_thap),),
            )

        for row in cursor.fetchall():
            ton_kha_dung = int(row[5])
            canh_bao_ton_thap.append(
                {
                    "MaThuoc": int(row[0]),
                    "TenThuoc": row[1],
                    "HoatChat": row[2] or "",
                    "DonViBanLe": row[3],
                    "DonViTinh": row[3],
                    "TonToiThieu": int(row[4]),
                    "TongTonKhaDung": ton_kha_dung,
                    "TongTon": ton_kha_dung,
                }
            )

    return {
        "sap_het_han": canh_bao_sap_het_han,
        "het_han": canh_bao_het_han,
        "ton_thap": canh_bao_ton_thap,
        "ton_kho_thap": canh_bao_ton_thap,
        "tong_canh_bao": (
            len(canh_bao_sap_het_han)
            + len(canh_bao_het_han)
            + len(canh_bao_ton_thap)
        ),
    }


VALID_LOT_STATUSES = ("ConHan", "HetHan", "DaHuy")


def classify_stock_level(ton_kha_dung: int, ton_toi_thieu: int) -> str:
    if int(ton_kha_dung) <= 0:
        return "het_hang"
    if int(ton_kha_dung) <= int(ton_toi_thieu):
        return "ton_thap"
    return "on_dinh"


def lay_bao_cao_ton_kho(
    tu_khoa: Optional[str] = None,
    chi_con_hang: bool = False,
    chi_ton_thap: bool = False,
):
    items = lay_tong_quan_ton_kho(
        tu_khoa=tu_khoa,
        chi_con_hang=chi_con_hang,
        chi_ton_thap=chi_ton_thap,
    )
    for it in items:
        if "MucDo" not in it:
            it["MucDo"] = classify_stock_level(it["TonKhaDung"], it["TonToiThieu"])
    return {
        "items": items,
        "summary": {
            "tong_mat_hang": len(items),
            "tong_ton_kha_dung": sum(it["TonKhaDung"] for it in items),
            "tong_ton_het_han": sum(it["TonHetHan"] for it in items),
            "so_mat_hang_ton_thap": sum(1 for it in items if it["CanhBaoTonThap"]),
            "so_mat_hang_het_hang": sum(1 for it in items if it["TonKhaDung"] == 0),
            "so_mat_hang_on_dinh": sum(1 for it in items if it["MucDo"] == "on_dinh"),
        },
    }


def lay_danh_sach_lo_ton_kho(ma_thuoc: Optional[int] = None, trang_thai: Optional[str] = None):
    normalized_status = None
    if trang_thai is not None and trang_thai.strip() != "":
        normalized_status = trang_thai.strip()
        if normalized_status not in VALID_LOT_STATUSES:
            raise ValueError(
                f"Trạng thái lô '{normalized_status}' không hợp lệ. Chỉ chấp nhận: {', '.join(VALID_LOT_STATUSES)}."
            )
    return lay_chi_tiet_ton_theo_lo(ma_thuoc=ma_thuoc, trang_thai=normalized_status)