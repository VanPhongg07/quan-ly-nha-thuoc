from datetime import date, timedelta
from fastapi import HTTPException
from dal.thong_ke_dal import lay_thong_ke_theo_khoang_ngay

MAX_RANGE_DAYS = 366


def get_thong_ke_doanh_thu_nhap_kho(tu_ngay: date | None, den_ngay: date | None):
    today = date.today()
    start_date = tu_ngay or today.replace(day=1)
    end_date = den_ngay or today

    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Từ ngày không được lớn hơn Đến ngày.",
        )

    if (end_date - start_date).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status_code=400,
            detail=f"Khoảng thời gian thống kê tối đa là {MAX_RANGE_DAYS} ngày.",
        )

    raw = lay_thong_ke_theo_khoang_ngay(start_date, end_date)
    tong_doanh_thu = raw["TongBan"]["TongDoanhThu"]
    tong_tien_nhap = raw["TongNhap"]["TongTienNhap"]

    return {
        "TuNgay": str(start_date),
        "DenNgay": str(end_date),
        "TongDoanhThu": tong_doanh_thu,
        "TongTienNhap": tong_tien_nhap,
        "ChenhLechDoanhThuVsNhap": round(tong_doanh_thu - tong_tien_nhap, 2),
        "TongBan": raw["TongBan"],
        "TongNhap": raw["TongNhap"],
        "ChiTietTheoNgay": raw["ChiTietTheoNgay"],
    }