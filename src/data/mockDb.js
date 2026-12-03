const bcrypt = require('bcrypt');
const ROLES = require('../config/roles');

const createInitialUsers = () => {
  const saltRounds = Number(process.env.BCRYPT_SALT_ROUNDS) || 10;
  const defaultHash = bcrypt.hashSync('123456', saltRounds);

  return [
    {
      MaNguoiDung: 1,
      TenDangNhap: 'quanly01',
      HoTen: 'Nguyễn Minh Quản Lý',
      MatKhauHash: defaultHash,
      VaiTro: ROLES.QUAN_LY,
    },
    {
      MaNguoiDung: 2,
      TenDangNhap: 'thukho01',
      HoTen: 'Trần Văn Thủ Kho',
      MatKhauHash: defaultHash,
      VaiTro: ROLES.THU_KHO,
    },
    {
      MaNguoiDung: 3,
      TenDangNhap: 'duocsi01',
      HoTen: 'Lê Thị Dược Sĩ',
      MatKhauHash: defaultHash,
      VaiTro: ROLES.DUOC_SI,
    },
  ];
};

const nguoiDungTable = createInitialUsers();

const thuocTable = [
  {
    MaThuoc: 1,
    TenThuoc: 'Paracetamol 500mg',
    GiaBan: 15000,
    NgaySanXuat: '2025-01-10',
    HanSuDung: '2027-01-10',
  },
];

const phieuKhoTable = [];
const donHangTable = [];
const khachHangTable = [];

module.exports = {
  nguoiDungTable,
  thuocTable,
  phieuKhoTable,
  donHangTable,
  khachHangTable,
};