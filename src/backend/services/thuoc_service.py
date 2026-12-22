from fastapi import HTTPException
from dal.thuoc_dal import lay_danh_sach_thuoc, sua_thuoc, them_thuoc, xoa_thuoc


def get_ds_thuoc():
    return lay_danh_sach_thuoc()


def tao_thuoc_moi(ten_thuoc: str, don_vi_tinh: str, gia_ban: float, hoat_chat: str | None):
    if not ten_thuoc.strip() or not don_vi_tinh.strip():
        raise HTTPException(status_code=400, detail="Tên thuốc và đơn vị tính không được để trống.")
    if gia_ban < 0:
        raise HTTPException(status_code=400, detail="Giá bán không được âm.")
    return them_thuoc(ten_thuoc.strip(), don_vi_tinh.strip(), gia_ban, hoat_chat)


def cap_nhat_thuoc(ma_thuoc: int, ten_thuoc: str, don_vi_tinh: str, gia_ban: float, hoat_chat: str | None):
    if not ten_thuoc.strip() or not don_vi_tinh.strip():
        raise HTTPException(status_code=400, detail="Tên thuốc và đơn vị tính không được để trống.")
    if gia_ban < 0:
        raise HTTPException(status_code=400, detail="Giá bán không được âm.")
    ok = sua_thuoc(ma_thuoc, ten_thuoc.strip(), don_vi_tinh.strip(), gia_ban, hoat_chat)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy thuốc #{ma_thuoc}.")
    return {"MaThuoc": ma_thuoc}


def xoa_thuoc_theo_ma(ma_thuoc: int):
    try:
        ok = xoa_thuoc(ma_thuoc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Không thể xóa thuốc (có thể đã phát sinh lô/hóa đơn): {exc}")
    if not ok:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy thuốc #{ma_thuoc}.")
    return {"MaThuoc": ma_thuoc}
