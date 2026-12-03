from dal import ncc_dal

def list_ncc():
    return ncc_dal.get_all_ncc()

def add_ncc(data: dict):
    ncc_dal.create_ncc(data)

def edit_ncc(ma_ncc: int, data: dict):
    return ncc_dal.update_ncc(ma_ncc, data)

def remove_ncc(ma_ncc: int):
    return ncc_dal.soft_delete_ncc(ma_ncc)