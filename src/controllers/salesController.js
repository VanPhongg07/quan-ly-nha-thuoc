const { donHangTable, khachHangTable } = require('../data/mockDb');

function createSaleOrder(req, res) {
  const { HoTenKhachHang, SoDienThoai, DanhSachThuoc } = req.body;

  const customer = {
    MaKhachHang: khachHangTable.length + 1,
    HoTenKhachHang,
    SoDienThoai,
  };
  khachHangTable.push(customer);

  const order = {
    MaDonHang: donHangTable.length + 1,
    DuocSi: req.user.TenDangNhap,
    KhachHang: customer,
    DanhSachThuoc: DanhSachThuoc || [],
    NgayBan: new Date().toISOString(),
  };
  donHangTable.push(order);

  return res.status(201).json({
    success: true,
    message: 'Tạo đơn bán hàng và lưu thông tin khách hàng thành công',
    data: order,
  });
}

function getCustomers(req, res) {
  return res.status(200).json({
    success: true,
    data: khachHangTable,
  });
}

module.exports = { createSaleOrder, getCustomers };