from decimal import Decimal
from typing import Optional

_MASTER_TABLE_SPECS = {
    "NguoiDung": ("SELECT TrangThai FROM NguoiDung WHERE MaND = ?", "Người dùng", True),
    "NhaCungCap": ("SELECT TrangThai FROM NhaCungCap WHERE MaNCC = ?", "Nhà cung cấp", True),
    "KhachHang": ("SELECT 1 FROM KhachHang WHERE MaKH = ?", "Khách hàng", False),
}


def kiem_tra_ban_ghi_ton_tai(cursor, table_name: str, record_id: int) -> None:
    """Kiểm tra bản ghi danh mục có tồn tại và đang hoạt động (nếu có TrangThai)."""
    if table_name not in _MASTER_TABLE_SPECS:
        raise ValueError(f"Bảng danh mục không được hỗ trợ: {table_name}")

    sql, label, check_active = _MASTER_TABLE_SPECS[table_name]
    cursor.execute(sql, (record_id,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Không tìm thấy {label.lower()} mã {record_id}.")
    if check_active and not bool(row[0]):
        raise ValueError(f"{label} mã {record_id} đang bị khóa hoặc ngừng hoạt động.")


def lay_thong_tin_thuoc(cursor, ma_thuoc: int) -> dict:
    """Truy vấn thông tin thuốc từ CSDL và xác thực trạng thái kinh doanh."""
    cursor.execute(
        """
        SELECT MaThuoc, TenThuoc, DonViNhap, DonViBanLe, TyLeQuyDoi, GiaBanLe, LaThuocKeDon, TrangThai
        FROM Thuoc
        WHERE MaThuoc = ?
        """,
        (ma_thuoc,),
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Không tìm thấy thuốc mã {ma_thuoc}.")

    _, ten_thuoc, don_vi_nhap, don_vi_ban_le, ty_le_quy_doi, gia_ban_le, la_ke_don, trang_thai = row
    if not bool(trang_thai):
        raise ValueError(f"Thuốc '{ten_thuoc}' (mã {ma_thuoc}) đã ngừng kinh doanh.")

    ty_le = int(ty_le_quy_doi)
    if ty_le < 1:
        raise ValueError(f"Tỷ lệ quy đổi của thuốc '{ten_thuoc}' (mã {ma_thuoc}) không hợp lệ.")

    return {
        "maThuoc": int(ma_thuoc),
        "tenThuoc": ten_thuoc,
        "donViNhap": don_vi_nhap,
        "donViBanLe": don_vi_ban_le,
        "tyLeQuyDoi": ty_le,
        "giaBanLe": Decimal(str(gia_ban_le)),
        "laThuocKeDon": bool(la_ke_don),
    }


def xac_dinh_he_so_quy_doi(
    thuoc: dict, don_vi: Optional[str], *, default_to_import: bool
) -> tuple[int, str]:
    """Xác định hệ số quy đổi về đơn vị bán lẻ nhỏ nhất dựa theo đơn vị nhập/bán."""
    don_vi_nhap = thuoc["donViNhap"].strip()
    don_vi_ban_le = thuoc["donViBanLe"].strip()
    target = (don_vi or "").strip()

    if not target:
        if default_to_import:
            return thuoc["tyLeQuyDoi"], don_vi_nhap
        return 1, don_vi_ban_le

    target_norm = target.casefold()
    import_pair = (don_vi_nhap.casefold(), thuoc["tyLeQuyDoi"], don_vi_nhap)
    retail_pair = (don_vi_ban_le.casefold(), 1, don_vi_ban_le)
    ordered_pairs = (import_pair, retail_pair) if default_to_import else (retail_pair, import_pair)

    for norm_name, factor, canonical in ordered_pairs:
        if target_norm == norm_name:
            return factor, canonical

    raise ValueError(
        f"Đơn vị '{target}' không hợp lệ cho thuốc '{thuoc['tenThuoc']}' "
        f"(hỗ trợ '{don_vi_nhap}' hoặc '{don_vi_ban_le}')."
    )
