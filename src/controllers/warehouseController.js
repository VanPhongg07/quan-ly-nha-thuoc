const { phieuKhoTable } = require('../data/mockDb');

function createImportSlip(req, res) {
  const slip = {
    MaPhieu: phieuKhoTable.length + 1,
    LoaiPhieu: 'PHIEU_NHAP',
    NguoiTao: req.user.TenDangNhap,
    ChiTiet: req.body,
    NgayTao: new Date().toISOString(),
  };
  phieuKhoTable.push(slip);
  return res.status(201).json({
    success: true,
    message: 'Tạo phiếu nhập thành công',
    data: slip,
  });
}

function createDisposalSlip(req, res) {
  const slip = {
    MaPhieu: phieuKhoTable.length + 1,
    LoaiPhieu: 'PHIEU_XUAT_HUY',
    NguoiTao: req.user.TenDangNhap,
    ChiTiet: req.body,
    NgayTao: new Date().toISOString(),
  };
  phieuKhoTable.push(slip);
  return res.status(201).json({
    success: true,
    message: 'Tạo phiếu xuất hủy thành công',
    data: slip,
  });
}

module.exports = { createImportSlip, createDisposalSlip };