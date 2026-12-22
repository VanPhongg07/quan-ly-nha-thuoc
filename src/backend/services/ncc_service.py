from fastapi import HTTPException
from dal.ncc_dal import lay_danh_sach_ncc, sua_ncc, them_ncc, xoa_ncc


def get_ds_ncc():
    return lay_danh_sach_ncc()


def tao_ncc_moi(ten_ncc: str, so_dien_thoai: str | None, dia_chi: str | None):
    if not ten_ncc.strip():
        raise HTTPException(status_code=400, detail="Tên nhà cung cấp không được để trống.")
    return them_ncc(ten_ncc.strip(), so_dien_thoai, dia_chi)


def cap_nhat_ncc(ma_ncc: int, ten_ncc: str, so_dien_thoai: str | None, dia_chi: str | None):
    if not ten_ncc.strip():
        raise HTTPException(status_code=400, detail="Tên nhà cung cấp không được để trống.")
    ok = sua_ncc(ma_ncc, ten_ncc.strip(), so_dien_thoai, dia_chi)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy nhà cung cấp #{ma_ncc}.")
    return {"MaNCC": ma_ncc}


def xoa_ncc_theo_ma(ma_ncc: int):
    try:
        ok = xoa_ncc(ma_ncc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Không thể xóa nhà cung cấp (có thể đã có phiếu nhập): {exc}")
    if not ok:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy nhà cung cấp #{ma_ncc}.")
    return {"MaNCC": ma_ncc}
