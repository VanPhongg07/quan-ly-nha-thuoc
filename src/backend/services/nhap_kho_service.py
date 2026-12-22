from fastapi import HTTPException
from dal.nhap_kho_dal import lay_danh_sach_lo_thuoc, tao_phieu_nhap_kho

def get_tat_ca_lo_thuoc():
    return lay_danh_sach_lo_thuoc()

def xu_ly_nhap_kho(ma_ncc: int, ma_nd: int, chi_tiet: list):
    if not chi_tiet:
        raise HTTPException(status_code=400, detail="Phiếu nhập phải có ít nhất 1 lô thuốc!")
    for item in chi_tiet:
        if item["SoLuong"] <= 0 or item["GiaNhap"] < 0:
            raise HTTPException(status_code=400, detail="Số lượng nhập phải lớn hơn 0 và giá nhập không âm!")
    return tao_phieu_nhap_kho(ma_ncc, ma_nd, chi_tiet)