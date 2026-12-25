# Hệ Thống Quản Lý Nhà Thuốc

## Giới thiệu

- Nhóm: 20
- Đề tài: Hệ Thống Quản Lý Nhà Thuốc (Pharmacy Management System)
- Mô tả: Phần mềm hỗ trợ quản lý hoạt động kinh doanh và kho dược phẩm dành cho quản lý nhà thuốc, dược sĩ và thủ kho. Các chức năng chính gồm: quản lý danh mục thuốc, hoạt chất, đơn vị tính (Hộp / Vỉ / Viên) và nhà cung cấp; nhập kho theo lô sản xuất và theo dõi hạn sử dụng; bán lẻ tại quầy (POS) kèm lưu giỏ tạm, tự động xuất kho theo nguyên tắc FEFO (hết hạn trước xuất trước); quản lý khách hàng thân thiết, tích điểm và cảnh báo dị ứng; cảnh báo thuốc cận hạn / dưới mức tồn kho tối thiểu và thống kê doanh thu, lợi nhuận theo ngày/tháng.
- Công nghệ: Python (FastAPI, Uvicorn, Pydantic, PyODBC, PyJWT, bcrypt, python-dotenv), HTML/CSS/JavaScript thuần, SQL Server (ODBC Driver 17), Node.js >= 20 (Vercel Serverless Function cho API đăng nhập công khai `/api/auth/login`), kiểm thử bằng `unittest` / `node --test` / Python UI tests.
- Link Jira: (https://ple99905.atlassian.net/jira/software/projects/HTQLNT/boards/4?filter=&groupBy=none&sprint=)

## Cài đặt và chạy


1. Yêu cầu: Python 3.x, Node.js >= 20 (nếu chạy test JS hoặc triển khai API đăng nhập Vercel), SQL Server kèm `ODBC Driver 17 for SQL Server`.
2. Cài thư viện: `pip install -r requirements.txt python-dotenv` (lưu ý: `src/backend/config/database.py` có dùng `python-dotenv`; file `src/backend/requirements.txt` hiện lưu ở định dạng UTF-16). Nếu chạy test API đăng nhập ở frontend: `cd src/frontend && npm ci && npm test`.
3. Tạo cơ sở dữ liệu: Mở SQL Server Management Studio (SSMS) hoặc Azure Data Studio, chạy lần lượt `database/QlNhaThuoc-Database.sql` (tạo CSDL `QLNHATHUOC` và các bảng) rồi chạy `database/QLNhaThuoc_Mau.sql` (nạp dữ liệu mẫu). Cấu hình biến môi trường `DB_SERVER`, `DB_NAME` (mặc định `QLNHATHUOC`), `DB_DRIVER`, `DB_USER`, `DB_PASSWORD`, `DB_TRUSTED_CONNECTION` trong file `.env` nếu không dùng xác thực Windows mặc định.
4. Chạy chương trình: `python src/run_app.py` (lệnh này tự khởi động FastAPI tại `http://127.0.0.1:8000`, web tĩnh `src/frontend` tại `http://127.0.0.1:5500` và mở trình duyệt tới `/pages/login.html`). Hướng dẫn cấu hình đăng nhập công khai trên Vercel xem tại `docs/vercel-login-deployment.md`.
5. Tài khoản dùng thử: Có sẵn trong `database/QLNhaThuoc_Mau.sql` khi chạy FastAPI cục bộ: `admin` / `123456` (Quản lý), `duocsi1` / `123456` (Dược sĩ), `duocsi2` / `123456` (Dược sĩ). Lưu ý: Vercel Function tại `/api/auth/login` không tạo tài khoản demo và không chấp nhận mật khẩu dạng plain-text.

## Thành viên

| Mã SV | Họ và tên | GitHub | Email commit | Vai trò |
|---|---|---|---|---|
| 25S1020078 | Lê Văn Phong | VanPhongg07 | ple99905@gmail.com, email_cua_ban@example.com | Nhóm trưởng (Scrum Master / Dev) |
| 25S1020018 | Mai Tiến Đạt | tdat47 | maitiendat4747@gmail.com, 344601883+tdat47@users.noreply.github.com | Thành viên / Backend |
| 25S1020112 | Tuấn Phan Công | pct2904 | tp2007gg@gmail.com, 129345863+pct2904@users.noreply.github.com | Thành viên / Database Dev |
| 25S1020085 | Vi Kim Quang | quangvi27 | quangvi02072007@gmail.com | Thành viên / Database Dev |
| 25S1020084 | Trần Phi Quân | quandaychang | quandeptrai24112007@gmail.com | Thành viên / Database Dev |
| 25S1020080 | Gia Phuoc | Phuocpro2111 | trangiaphuoc21@gmail.com | Thành viên / Backend (Node.js) |

## Phân công và đóng góp

| Mã SV | Họ và tên | Nhiệm vụ chính | PR tiêu biểu | Đóng góp (%) |
|---|---|---|---|---|
| 25S1020078 | Lê Văn Phong | Khởi tạo repo, thiết kế CSDL & sơ đồ ERD; khung FastAPI + kết nối SQL Server; auth/RBAC, Portal Auth, nghiệp vụ Sprint 1–3 (thuốc, NCC, nhập kho, bán hàng FEFO, xuất hủy, báo cáo AI, mở rộng GPP); giao diện frontend, admin dashboard, tài nguyên ảnh/banner; triển khai Vercel/GitHub Pages/Cloudflare Tunnel, Vercel login API và dọn dẹp repo | #1, #7, #10, #11, #14, #15, #18, #31 | 100 |
| 25S1020018 | Mai Tiến Đạt | Phát triển API bán hàng theo FEFO và cảnh báo tồn kho, thuốc cận hạn (US05–US06). Sửa lỗi và bổ sung 26 ca kiểm thử API Node.js. Phát triển các chức năng tại quầy (POS): tìm kiếm không dấu, quản lý giỏ hàng và giỏ tạm, quản lý khách hàng, tích điểm, thanh toán, xuất hóa đơn PDF, chốt ca và xuất báo cáo CSV. Viết kiểm thử đơn vị bằng JavaScript và kiểm thử giao diện bằng Python/Playwright | #2, #8, #13, #27, #28, #29, #30, #32 | 64 |
| 25S1020112 | Tuấn Phan Công | Giao diện Dashboard cảnh báo (xuất Excel), màn hình POS (in hóa đơn), cấu hình `api.js` (fetch + JWT), dữ liệu mẫu `drugs-data.js`, gộp `dashboard-pos.html` (QLNT-15); tải dữ liệu JSON và ảnh sản phẩm thuốc | #3, #5, #6, #16, #17, #19, #21, #22, #23, #24 | 57 |
| 25S1020085 | Vi Kim Quang | Nghiệp vụ nhập kho & bán hàng FEFO với transaction, validate NSX tương lai và API xem trước tồn kho FEFO; CRUD khách hàng thân thiết, lịch sử mua hàng, chuẩn hóa SĐT +84, thống kê/lọc dị ứng và UI `khach-hang.html` (US09); viết unit test backend và xử lý merge conflict | #9, #12, #25, #26 | 52 |
| 25S1020084 | Trần Phi Quân | Cập nhật thông tin thành viên; đưa lên 4 bản vá dạng `git format-patch` cho xuất hủy, cảnh báo tồn kho, đồng bộ schema/hóa đơn FEFO và lưu giỏ hàng `localStorage` | #4, #20 | 40 |
| 25S1020080 | Gia Phuoc | Khởi tạo khung Backend Node.js/Express gồm JWT, phân quyền RBAC, validation, mockDb và các controller/route (auth, medicine, sales, warehouse, report) | Commit `b393552` | 10 |
