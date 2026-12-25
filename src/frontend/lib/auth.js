import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import sql from "mssql";

async function verifyPassword(password, storedHash) {
  if (typeof storedHash !== "string" || !/^\$2[aby]\$/.test(storedHash)) {
    return false;
  }

  try {
    return await bcrypt.compare(password, storedHash.replace(/^\$2y\$/, "$2b$"));
  } catch {
    return false;
  }
}

export async function authenticate(pool, identifier, password, secret) {
  const staffResult = await pool
    .request()
    .input("identifier", sql.VarChar(50), identifier)
    .query(`
      SELECT TOP (1) MaND, TenDangNhap, MatKhauHash, HoTen, VaiTro, TrangThai
      FROM NguoiDung
      WHERE TenDangNhap = @identifier
    `);
  const staff = staffResult.recordset[0];

  if (staff) {
    if (!staff.TrangThai || !(await verifyPassword(password, staff.MatKhauHash))) {
      return { status: 401, body: { detail: "Sai tài khoản hoặc mật khẩu." } };
    }

    const isAdmin = ["Admin", "QuanLy"].includes(staff.VaiTro);
    const token = jwt.sign(
      { sub_nd: staff.MaND, role: staff.VaiTro, name: staff.HoTen },
      secret,
      { algorithm: "HS256", expiresIn: "12h" }
    );

    return {
      status: 200,
      body: {
        access_token: token,
        token_type: "bearer",
        view_role: isAdmin ? "admin" : "nhan_vien",
        user: {
          MaND: staff.MaND,
          TenDangNhap: staff.TenDangNhap,
          HoTen: staff.HoTen,
          VaiTro: staff.VaiTro
        },
        redirect: isAdmin ? "/pages/admin_dashboard.html" : "/index.html"
      }
    };
  }

  const customerResult = await pool
    .request()
    .input("identifier", sql.VarChar(50), identifier)
    .query(`
      SELECT TOP (1) MaKH, HoTen, SoDienThoai, MatKhauHash, DiemTichLuy
      FROM KhachHang
      WHERE SoDienThoai = @identifier
    `);
  const customer = customerResult.recordset[0];

  if (!customer || !(await verifyPassword(password, customer.MatKhauHash))) {
    return {
      status: 401,
      body: { detail: "Sai tài khoản/số điện thoại hoặc mật khẩu." }
    };
  }

  const token = jwt.sign(
    { sub_kh: customer.MaKH, role: "KhachHang", name: customer.HoTen },
    secret,
    { algorithm: "HS256", expiresIn: "12h" }
  );

  return {
    status: 200,
    body: {
      access_token: token,
      token_type: "bearer",
      view_role: "khach_hang",
      user: {
        MaKH: customer.MaKH,
        HoTen: customer.HoTen,
        SoDienThoai: customer.SoDienThoai,
        VaiTro: "KhachHang",
        DiemTichLuy: customer.DiemTichLuy
      },
      redirect: "/pages/khach_hang_diem.html"
    }
  };
}
