const bcrypt = require('bcrypt');
const jwt = require('jsonwebtoken');
const { nguoiDungTable } = require('../data/mockDb');

async function createNguoiDung({ TenDangNhap, HoTen, MatKhau, VaiTro }) {
  const saltRounds = Number(process.env.BCRYPT_SALT_ROUNDS) || 10;
  const MatKhauHash = await bcrypt.hash(MatKhau, saltRounds);

  const newUser = {
    MaNguoiDung: nguoiDungTable.length + 1,
    TenDangNhap,
    HoTen,
    MatKhauHash,
    VaiTro,
  };

  nguoiDungTable.push(newUser);
  return {
    MaNguoiDung: newUser.MaNguoiDung,
    TenDangNhap: newUser.TenDangNhap,
    HoTen: newUser.HoTen,
    VaiTro: newUser.VaiTro,
  };
}

async function login(req, res) {
  try {
    const { TenDangNhap, MatKhau } = req.body ?? {};

    if (
      typeof TenDangNhap !== 'string' || !TenDangNhap.trim() ||
      typeof MatKhau !== 'string' || !MatKhau
    ) {
      return res.status(400).json({
        success: false,
        message: 'TenDangNhap và MatKhau phải là chuỗi không rỗng',
      });
    }

    const user = nguoiDungTable.find((u) => u.TenDangNhap === TenDangNhap);
    if (!user) {
      return res.status(401).json({
        success: false,
        message: 'Tên đăng nhập hoặc mật khẩu không đúng',
      });
    }

    const isMatch = await bcrypt.compare(MatKhau, user.MatKhauHash);
    if (!isMatch) {
      return res.status(401).json({
        success: false,
        message: 'Tên đăng nhập hoặc mật khẩu không đúng',
      });
    }

    const payload = {
      MaNguoiDung: user.MaNguoiDung,
      TenDangNhap: user.TenDangNhap,
      HoTen: user.HoTen,
      VaiTro: user.VaiTro,
    };

    const token = jwt.sign(payload, process.env.JWT_SECRET, {
      expiresIn: process.env.JWT_EXPIRES_IN || '8h',
    });

    return res.status(200).json({
      success: true,
      message: 'Đăng nhập thành công',
      token,
      VaiTro: user.VaiTro,
      user: {
        MaNguoiDung: user.MaNguoiDung,
        TenDangNhap: user.TenDangNhap,
        HoTen: user.HoTen,
        VaiTro: user.VaiTro,
      },
    });
  } catch (error) {
    console.error('Login error:', error);
    return res.status(500).json({
      success: false,
      message: 'Lỗi hệ thống khi đăng nhập',
    });
  }
}

module.exports = {
  login,
  createNguoiDung,
};
