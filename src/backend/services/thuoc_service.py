from dal import thuoc_dal

def list_thuoc(keyword: str = ""):
    return thuoc_dal.get_all_thuoc(keyword)

def add_thuoc(data: dict):
    if data["TyLeQuyDoi"] <= 0 or data["GiaBanLe"] < 0:
        raise ValueError("Tỷ lệ quy đổi phải > 0 và giá bán lẻ không được âm")
    thuoc_dal.create_thuoc(data)

def edit_thuoc(ma_thuoc: int, data: dict):
    if data["TyLeQuyDoi"] <= 0 or data["GiaBanLe"] < 0:
        raise ValueError("Tỷ lệ quy đổi phải > 0 và giá bán lẻ không được âm")
    return thuoc_dal.update_thuoc(ma_thuoc, data)

def remove_thuoc(ma_thuoc: int):
    return thuoc_dal.soft_delete_thuoc(ma_thuoc)