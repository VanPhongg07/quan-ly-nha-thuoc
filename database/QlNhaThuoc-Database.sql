CREATE DATABASE [QLNHATHUOC];

CREATE TABLE NguoiDung (
    MaND INT IDENTITY(1,1) PRIMARY KEY,
    TenDangNhap VARCHAR(50) NOT NULL UNIQUE,
    MatKhauHash VARCHAR(255) NOT NULL, -- Lưu chuỗi đã bán (bcrypt), không lưu plain-text
    HoTen NVARCHAR(100) NOT NULL,
    VaiTro NVARCHAR(30) NOT NULL CHECK (VaiTro IN (N'QuanLy', N'DuocSi', N'ThuKho')),
    TrangThai BIT NOT NULL DEFAULT 1   -- 1: Hoạt động, 0: Khóa
);

CREATE TABLE NhaCungCap (
    MaNCC INT IDENTITY(1,1) PRIMARY KEY,
    TenNCC NVARCHAR(150) NOT NULL,
    SoDienThoai VARCHAR(15) NOT NULL,
    DiaChi NVARCHAR(255),
    TrangThai BIT NOT NULL DEFAULT 1
);

CREATE TABLE KhachHang (
    MaKH INT IDENTITY(1,1) PRIMARY KEY,
    HoTen NVARCHAR(100) NOT NULL,
    SoDienThoai VARCHAR(15) NOT NULL UNIQUE, -- Khóa tra cứu nhanh tại quầy POS (US-09)
    DiaChi NVARCHAR(255) NULL,
    NamSinh INT NULL,
    GioiTinh NVARCHAR(10) NULL,
    GhiChuDiUng NVARCHAR(255) NULL,          -- Lưu tiền sử dị ứng thuốc, bệnh nền (US-09)
    NgayTao DATETIME NOT NULL DEFAULT GETDATE()
);

CREATE TABLE Thuoc (
    MaThuoc INT IDENTITY(1,1) PRIMARY KEY,
    MaVach VARCHAR(50) UNIQUE,
    TenThuoc NVARCHAR(150) NOT NULL,
    HoatChat NVARCHAR(150) NOT NULL,
    DonViNhap NVARCHAR(30) NOT NULL,       -- VD: Hộp
    DonViBanLe NVARCHAR(30) NOT NULL,      -- VD: Viên (đơn vị cơ bản nhỏ nhất)
    TyLeQuyDoi INT NOT NULL DEFAULT 1 CHECK (TyLeQuyDoi >= 1), -- VD: 1 Hộp = 100 Viên
    GiaBanLe DECIMAL(18, 2) NOT NULL CHECK (GiaBanLe > 0),     -- Giá bán trên 1 đơn vị nhỏ nhất
    TonToiThieu INT NOT NULL DEFAULT 50 CHECK (TonToiThieu >= 0),
    LaThuocKeDon BIT NOT NULL DEFAULT 0,   -- 1: Thuốc kê đơn (Rx), 0: Không kê đơn (OTC)
    TrangThai BIT NOT NULL DEFAULT 1
);

CREATE TABLE LoThuoc (
    MaLo INT IDENTITY(1,1) PRIMARY KEY,
    MaThuoc INT NOT NULL FOREIGN KEY REFERENCES Thuoc(MaThuoc),
    SoLo VARCHAR(50) NOT NULL,
    NgaySanXuat DATE NOT NULL,
    HanSuDung DATE NOT NULL,
    GiaNhapCoBan DECIMAL(18, 2) NOT NULL CHECK (GiaNhapCoBan >= 0), -- Giá nhập quy về 1 đơn vị nhỏ nhất
    SoLuongTon INT NOT NULL CHECK (SoLuongTon >= 0),               -- Tồn kho tính theo DonViBanLe
    TrangThai NVARCHAR(20) NOT NULL DEFAULT N'ConHan' 
        CHECK (TrangThai IN (N'ConHan', N'HetHan', N'DaHuy')),
    CONSTRAINT CHK_HanSuDung CHECK (HanSuDung > NgaySanXuat),
    CONSTRAINT UQ_Thuoc_SoLo UNIQUE (MaThuoc, SoLo)
);

CREATE TABLE PhieuNhap (
    MaPN INT IDENTITY(1,1) PRIMARY KEY,
    NgayNhap DATETIME NOT NULL DEFAULT GETDATE(),
    MaNCC INT NOT NULL FOREIGN KEY REFERENCES NhaCungCap(MaNCC),
    MaND INT NOT NULL FOREIGN KEY REFERENCES NguoiDung(MaND),
    TongTienNhap DECIMAL(18, 2) NOT NULL DEFAULT 0,
    GhiChu NVARCHAR(255)
);

CREATE TABLE HoaDon (
    MaHD INT IDENTITY(1,1) PRIMARY KEY,
    NgayLap DATETIME NOT NULL DEFAULT GETDATE(),
    MaND INT NOT NULL FOREIGN KEY REFERENCES NguoiDung(MaND),
    MaKH INT NULL CONSTRAINT FK_HoaDon_KhachHang FOREIGN KEY REFERENCES KhachHang(MaKH), -- Cho phép NULL với khách vãng lai
    ThongTinDonBacSi NVARCHAR(255) NULL,                  -- Bắt buộc nhập nếu đơn có thuốc kê đơn
    TongTien DECIMAL(18, 2) NOT NULL DEFAULT 0
);

CREATE TABLE PhieuXuatHuy (
    MaPhieuHuy INT IDENTITY(1,1) PRIMARY KEY,
    NgayHuy DATETIME NOT NULL DEFAULT GETDATE(),
    MaND INT NOT NULL FOREIGN KEY REFERENCES NguoiDung(MaND),
    LyDoHuy NVARCHAR(255) NOT NULL,
    TongGiaTriHuy DECIMAL(18, 2) NOT NULL DEFAULT 0
);


CREATE TABLE ChiTietPhieuNhap (
    MaPN INT NOT NULL FOREIGN KEY REFERENCES PhieuNhap(MaPN),
    MaLo INT NOT NULL FOREIGN KEY REFERENCES LoThuoc(MaLo),
    SoLuongNhap INT NOT NULL CHECK (SoLuongNhap > 0), -- Lưu theo đơn vị nhỏ nhất đã quy đổi
    DonGiaNhap DECIMAL(18, 2) NOT NULL CHECK (DonGiaNhap >= 0),
    PRIMARY KEY (MaPN, MaLo)
);

CREATE TABLE ChiTietHoaDon (
    MaHD INT NOT NULL FOREIGN KEY REFERENCES HoaDon(MaHD),
    MaLo INT NOT NULL FOREIGN KEY REFERENCES LoThuoc(MaLo),
    SoLuongBan INT NOT NULL CHECK (SoLuongBan > 0),   -- Lưu theo đơn vị nhỏ nhất
    DonGiaBan DECIMAL(18, 2) NOT NULL CHECK (DonGiaBan >= 0),
    PRIMARY KEY (MaHD, MaLo)
);

CREATE TABLE ChiTietXuatHuy (
    MaPhieuHuy INT NOT NULL FOREIGN KEY REFERENCES PhieuXuatHuy(MaPhieuHuy),
    MaLo INT NOT NULL FOREIGN KEY REFERENCES LoThuoc(MaLo),
    SoLuongHuy INT NOT NULL CHECK (SoLuongHuy > 0),
    DonGiaNhap DECIMAL(18, 2) NOT NULL CHECK (DonGiaNhap >= 0),
    PRIMARY KEY (MaPhieuHuy, MaLo)
);
GO