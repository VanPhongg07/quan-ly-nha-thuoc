# Hệ Thống Quản Lý Nhà Thuốc (Pharmacy Management System)

## 1. Giới thiệu dự án
Phần mềm hỗ trợ quản lý hoạt động kinh doanh và kho dược phẩm tại nhà thuốc, tập trung vào các nghiệp vụ cốt lõi:
- Quản lý danh mục thuốc, hoạt chất, đơn vị tính (Hộp / Vỉ / Viên) và nhà cung cấp.
- Nhập kho theo từng **lô sản xuất** và theo dõi **hạn sử dụng**.
- Bán lẻ theo đơn hoặc không đơn, tự động xuất kho theo nguyên tắc **FEFO** (*First Expired, First Out* – hết hạn trước xuất trước).
- Cảnh báo thuốc cận hạn sử dụng và thuốc dưới mức tồn kho tối thiểu.
- Thống kê doanh thu, lợi nhuận theo ngày/tháng.

## 2. Thành viên nhóm

| STT | Họ và tên | MSSV | Vai trò dự kiến | GitHub |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Lê Văn Phong | @VanPhongg07 | Nhóm trưởng (Scrum Master / Dev) |
| 2 | Mai Tiến Đạt | 25S1020018 | Thành viên / Backend | [@tdat47](https://github.com/tdat47) |
| 3 | Tuấn Phan Công | 25S1020112| Thành viên/ Database Dev | [@pct2904](https://github.com/pct2904) | 
| 4 | Trần Phi Quân | quandaychang | Thành viên/ Database Dev) | [@quandaychang](https://github.com/quandaychang)
| 5 | Vi Kim Quang | KimKang | Thành viên/ Database Dev |  [@quangvi27](https://github.com/quangvi27) | 

## 3. Cấu trúc dự án

| Thành phần | Mã nguồn | Cách hoạt động |
| --- | --- | --- |
| Giao diện HTML và JavaScript | [src/frontend](src/frontend) | Trang đăng nhập gọi `/api/auth/login` trên Vercel hoặc FastAPI cục bộ ở cổng 8000. Hướng dẫn cấu hình đăng nhập công khai: [docs/vercel-login-deployment.md](docs/vercel-login-deployment.md). |
| Python và FastAPI | [src/backend](src/backend) | Kết nối SQL Server qua ODBC. Các tập lệnh tạo bảng và dữ liệu mẫu nằm trong [database](database). |
| Node.js và Express | [src/app.js](src/app.js) | API chạy độc lập ở cổng 5000, dùng dữ liệu mẫu trong [mockDb.js](src/data/mockDb.js). Dữ liệu trở về trạng thái ban đầu khi khởi động lại. |

### Kiểm thử API Node.js

Chạy các lệnh sau từ thư mục chứa `package.json` trong PowerShell trên Windows. Dự án đã được kiểm thử với Node.js 26.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd test
```

Các bài kiểm thử trong [tests](tests) tự tạo khóa JWT tạm thời và mở máy chủ trên một cổng trống của `127.0.0.1`. Bạn có thể chạy chúng khi chưa cài SQL Server hoặc tạo tệp `.env`. Để kiểm tra riêng phần quản lý thuốc, chạy `node --test tests/medicines.test.js`.

### Chạy thử API Node.js

Tạo khóa JWT cho phiên PowerShell hiện tại rồi khởi động máy chủ.

```powershell
$env:JWT_SECRET = node -p "require('node:crypto').randomBytes(32).toString('hex')"
npm.cmd start
```

Mở cửa sổ PowerShell thứ hai và gọi API kiểm tra trạng thái. Nếu bạn đã cấu hình `PORT`, hãy thay `5000` bằng cổng tương ứng.

```powershell
Invoke-RestMethod http://localhost:5000/api/health
```

Khi máy chủ sẵn sàng, trường `status` có giá trị `OK`. Nhấn `Ctrl+C` trong cửa sổ chạy máy chủ để dừng. Chỉ dùng dữ liệu và tài khoản mẫu khi phát triển cục bộ.

## 4. Quy trình làm việc trên Git (Git Flow)
1. `main`: Nhánh chính, chỉ chứa bản chạy ổn định cuối mỗi Sprint.
2. `develop`: Nhánh tích hợp chung của cả nhóm.
3. `feature/<ten-tinh-nang>`: Nhánh phát triển từng chức năng, tách từ `develop` và gửi Pull Request (PR) để review trước khi merge vào `develop`.



