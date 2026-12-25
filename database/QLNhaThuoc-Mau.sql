-- 1. Tạo tài khoản mẫu (Mật khẩu gốc: 123456 - nhóm thay bằng chuỗi hash thực tế của thư viện bcrypt)
INSERT INTO NguoiDung (TenDangNhap, MatKhauHash, HoTen, VaiTro) VALUES
('admin', '$2b$10$examplehashquanly123456', N'Nguyễn Văn Quản Lý', N'QuanLy'),
('duocsi1', '$2b$10$examplehashduocsi123456', N'Trần Thị Dược Sĩ', N'DuocSi'),
('thukho1', '$2b$10$examplehashthukho123456', N'Lê Văn Thủ Kho', N'ThuKho');

-- 2. Tạo nhà cung cấp & khách hàng (có khách dị ứng thuốc để test US-09)
INSERT INTO NhaCungCap (TenNCC, SoDienThoai, DiaChi) VALUES
(N'Công ty Dược phẩm Hậu Giang (DHG)', '02923891433', N'Cần Thơ'),
(N'Công ty CP Traphaco', '02436815080', N'Hà Nội');

INSERT INTO KhachHang (HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng) VALUES
(N'Phạm Minh Tuấn', '0905123456', N'TP. Huế', 1985, N'Nam', N'Dị ứng kháng sinh nhóm Penicillin'),
(N'Hoàng Thị Lan', '0914987654', N'Đà Nẵng', 1992, N'Nữ', NULL);

-- 3. Tạo danh mục thuốc
INSERT INTO Thuoc (MaVach, TenThuoc, HoatChat, DonViNhap, DonViBanLe, TyLeQuyDoi, GiaBanLe, TonToiThieu, LaThuocKeDon) VALUES
('893456789001', N'Panadol Extra', N'Paracetamol 500mg + Caffeine 65mg', N'Hộp', N'Viên', 100, 1500, 200, 0),
('893456789002', N'Augmentin 625mg', N'Amoxicillin + Acid Clavulanic', N'Hộp', N'Viên', 14, 18000, 70, 1);

-- 4. Tạo các lô thuốc với ngày tương đối để test FEFO, Cảnh báo cận hạn và Xuất hủy
INSERT INTO LoThuoc (MaThuoc, SoLo, NgaySanXuat, HanSuDung, GiaNhapCoBan, SoLuongTon, TrangThai) VALUES
-- Lô 1: Đã hết hạn cách đây 5 ngày -> Dùng để test US-10 (Xuất hủy) và đảm bảo FEFO không bán nhầm lô này
(1, 'LOT-PN-01', DATEADD(YEAR, -2, GETDATE()), DATEADD(DAY, -5, GETDATE()), 1000, 40, N'HetHan'),

-- Lô 2: Còn hạn 15 ngày (Cận hạn dưới 30 ngày) -> Dùng để test US-06 (Cảnh báo đỏ) và US-05 (FEFO ưu tiên xuất trước)
(1, 'LOT-PN-02', DATEADD(YEAR, -1, GETDATE()), DATEADD(DAY, 15, GETDATE()), 1050, 30, N'ConHan'),

-- Lô 3: Còn hạn 1 năm -> Dùng để test xuất gộp 2 lô khi khách mua 50 viên (lấy 30 viên Lô 2 + 20 viên Lô 3)
(1, 'LOT-PN-03', DATEADD(MONTH, -2, GETDATE()), DATEADD(YEAR, 1, GETDATE()), 1100, 500, N'ConHan'),

-- Lô 4: Thuốc kê đơn, tồn kho thấp (28 viên < TonToiThieu 70) -> Test cảnh báo tồn tối thiểu
(2, 'LOT-AU-01', DATEADD(MONTH, -3, GETDATE()), DATEADD(MONTH, 10, GETDATE()), 14000, 28, N'ConHan');

-- 5. Dữ liệu hóa đơn mẫu để test tra cứu lịch sử mua thuốc của khách hàng (US-09)
INSERT INTO HoaDon (NgayLap, MaND, MaKH, ThongTinDonBacSi, TongTien) VALUES
(DATEADD(DAY, -10, GETDATE()), 2, 1, NULL, 15000),
(DATEADD(DAY, -3, GETDATE()), 2, 2, N'BS. Lê Minh - BV Trung ương Huế', 252000);

INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan) VALUES
(1, 3, 10, 1500),
(2, 4, 14, 18000);
GO