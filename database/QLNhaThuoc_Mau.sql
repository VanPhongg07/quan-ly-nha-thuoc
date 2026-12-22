USE QLNHATHUOC;
GO

SET NOCOUNT ON;

-- 1. Người dùng (tránh chèn trùng TenDangNhap)
IF NOT EXISTS (SELECT 1 FROM NguoiDung WHERE TenDangNhap = N'admin')
BEGIN
    INSERT INTO NguoiDung (TenDangNhap, MatKhauHash, HoTen, VaiTro)
    VALUES
        (N'admin', N'123456', N'Nguyễn Văn Quản Lý', N'QuanLy'),
        (N'duocsi1', N'123456', N'Trần Thị Dược Sĩ', N'DuocSi'),
        (N'duocsi2', N'123456', N'Lê Minh Dược Sĩ', N'DuocSi');
END
GO

-- 2. Nhà cung cấp
IF NOT EXISTS (SELECT 1 FROM NhaCungCap WHERE TenNCC = N'Công ty CP Dược phẩm Hậu Giang (DHG)')
BEGIN
    INSERT INTO NhaCungCap (TenNCC, SoDienThoai, DiaChi)
    VALUES
        (N'Công ty CP Dược phẩm Hậu Giang (DHG)', N'02923891433', N'288 Bis Nguyễn Văn Cừ, Cần Thơ'),
        (N'Công ty CP Traphaco', N'02436815080', N'75 Yên Ninh, Ba Đình, Hà Nội'),
        (N'Công ty TNHH Dược phẩm Imexpharm', N'02773851941', N'Số 4 Đường 30/4, Cao Lãnh, Đồng Tháp');
END
GO

-- 3. Danh mục thuốc
IF NOT EXISTS (SELECT 1 FROM Thuoc WHERE TenThuoc = N'Panadol Extra')
BEGIN
    INSERT INTO Thuoc (TenThuoc, DonViTinh, GiaBan, HoatChat)
    VALUES
        (N'Panadol Extra', N'Viên', 1500, N'Paracetamol 500mg + Caffeine 65mg'),
        (N'Augmentin 625mg', N'Viên', 18000, N'Amoxicillin 500mg + Clavulanic acid 125mg'),
        (N'Efferalgan 500mg', N'Viên', 3500, N'Paracetamol 500mg'),
        (N'Smecta', N'Gói', 4500, N'Diosmectite 3g'),
        (N'Vitamin C 500mg', N'Viên', 1200, N'Acid ascorbic 500mg');
END
GO

-- 4. Lô thuốc (phục vụ test FEFO, lô hết hạn, lô cận hạn và tồn kho)
DECLARE @MaPanadol INT = (SELECT TOP 1 MaThuoc FROM Thuoc WHERE TenThuoc = N'Panadol Extra');
DECLARE @MaAugmentin INT = (SELECT TOP 1 MaThuoc FROM Thuoc WHERE TenThuoc = N'Augmentin 625mg');
DECLARE @MaEfferalgan INT = (SELECT TOP 1 MaThuoc FROM Thuoc WHERE TenThuoc = N'Efferalgan 500mg');
DECLARE @MaSmecta INT = (SELECT TOP 1 MaThuoc FROM Thuoc WHERE TenThuoc = N'Smecta');
DECLARE @MaVitC INT = (SELECT TOP 1 MaThuoc FROM Thuoc WHERE TenThuoc = N'Vitamin C 500mg');

IF @MaPanadol IS NOT NULL AND NOT EXISTS (SELECT 1 FROM LoThuoc WHERE SoLo = N'LOT-PN-01')
BEGIN
    INSERT INTO LoThuoc (MaThuoc, SoLo, NgaySanXuat, HanSuDung, GiaNhap, SoLuongTon)
    VALUES
        -- Lô hết hạn cách đây 5 ngày
        (@MaPanadol, N'LOT-PN-01', DATEADD(YEAR, -2, GETDATE()), DATEADD(DAY, -5, GETDATE()), 1000, 40),
        -- Lô cận hạn 15 ngày -> ưu tiên FEFO trước
        (@MaPanadol, N'LOT-PN-02', DATEADD(YEAR, -1, GETDATE()), DATEADD(DAY, 15, GETDATE()), 1050, 30),
        -- Lô còn hạn 1 năm -> xuất tiếp khi lô 15 ngày hết
        (@MaPanadol, N'LOT-PN-03', DATEADD(MONTH, -2, GETDATE()), DATEADD(YEAR, 1, GETDATE()), 1100, 500),
        -- Thuốc kê đơn / tồn thấp
        (@MaAugmentin, N'LOT-AU-01', DATEADD(MONTH, -3, GETDATE()), DATEADD(MONTH, 10, GETDATE()), 14000, 25),
        (@MaEfferalgan, N'LOT-EF-01', DATEADD(MONTH, -4, GETDATE()), DATEADD(MONTH, 8, GETDATE()), 2500, 120),
        (@MaSmecta, N'LOT-SM-01', DATEADD(MONTH, -1, GETDATE()), DATEADD(DAY, 20, GETDATE()), 3200, 60),
        (@MaVitC, N'LOT-VC-01', DATEADD(MONTH, -2, GETDATE()), DATEADD(YEAR, 2, GETDATE()), 800, 200);
END
GO

-- 5. Phiếu nhập & Chi tiết phiếu nhập mẫu (nếu có bảng)
DECLARE @MaND INT = (SELECT TOP 1 MaND FROM NguoiDung WHERE TenDangNhap = N'admin');
DECLARE @MaNCC INT = (SELECT TOP 1 MaNCC FROM NhaCungCap ORDER BY MaNCC);
DECLARE @MaLoPN03 INT = (SELECT TOP 1 MaLo FROM LoThuoc WHERE SoLo = N'LOT-PN-03');

IF OBJECT_ID(N'PhieuNhap', N'U') IS NOT NULL
   AND OBJECT_ID(N'ChiTietPhieuNhap', N'U') IS NOT NULL
   AND @MaND IS NOT NULL AND @MaNCC IS NOT NULL AND @MaLoPN03 IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM PhieuNhap)
BEGIN
    INSERT INTO PhieuNhap (MaNCC, MaND, NgayNhap, TongTien)
    VALUES (@MaNCC, @MaND, GETDATE(), 550000);

    DECLARE @MaPN INT = SCOPE_IDENTITY();
    INSERT INTO ChiTietPhieuNhap (MaPN, MaLo, SoLuong, GiaNhap)
    VALUES (@MaPN, @MaLoPN03, 500, 1100);
END
GO

-- 6. Hóa đơn & Chi tiết hóa đơn mẫu (nếu có bảng)
DECLARE @MaND_HD INT = (SELECT TOP 1 MaND FROM NguoiDung WHERE TenDangNhap = N'duocsi1');
DECLARE @MaLoEF01 INT = (SELECT TOP 1 MaLo FROM LoThuoc WHERE SoLo = N'LOT-EF-01');

IF OBJECT_ID(N'HoaDon', N'U') IS NOT NULL
   AND OBJECT_ID(N'ChiTietHoaDon', N'U') IS NOT NULL
   AND @MaND_HD IS NOT NULL AND @MaLoEF01 IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM HoaDon)
BEGIN
    INSERT INTO HoaDon (MaND, NgayLap, TongTien)
    VALUES (@MaND_HD, GETDATE(), 35000);

    DECLARE @MaHD INT = SCOPE_IDENTITY();
    INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuong, DonGiaBan)
    VALUES (@MaHD, @MaLoEF01, 10, 3500);
END
GO

-- Kiểm tra lại dữ liệu vừa chèn
SELECT * FROM NguoiDung;
SELECT * FROM Thuoc;
SELECT * FROM LoThuoc;