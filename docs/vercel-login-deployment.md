# Public login through Vercel Functions

The Vercel Function at `POST /api/auth/login` lets the existing frontend use
its own domain for login; an Azure subscription or separate API host is not
required. The function checks the existing SQL Server users and signs a
12-hour JWT. It does not create demo users or accept plaintext password
values.

## Configure Vercel

In the Vercel project, confirm the project root is `src/frontend`, then add
these Production environment variables under **Settings → Environment
Variables**:

| Variable | Value |
| --- | --- |
| `DB_SERVER` | SQL Server hostname (or `tcp:hostname,1433`) |
| `DB_PORT` | SQL Server port; optional, defaults to `1433` |
| `DB_NAME` | Database containing `NguoiDung` and `KhachHang` |
| `DB_USER` | Dedicated SQL login with only the permissions the app needs |
| `DB_PASSWORD` | SQL login password; store only as a Vercel secret |
| `JWT_SECRET_KEY` | Random secret of at least 32 bytes; store only as a Vercel secret |
| `DB_ENCRYPT` | Optional; defaults to `true` |
| `DB_TRUST_SERVER_CERTIFICATE` | Optional; defaults to `false` |

Do not put database credentials or the JWT key in frontend files or Git. The
SQL Server network/firewall must permit connections from the deployed
function. Do not expose the database to all IP addresses to work around a
firewall restriction; use a hosting/network option with an allowlisted egress
address if needed. Staff authentication needs `NguoiDung` with the columns
`MaND`, `TenDangNhap`, `MatKhauHash`, `HoTen`, `VaiTro`, and `TrangThai`.
Customer authentication additionally needs `KhachHang` with `MaKH`, `HoTen`,
`SoDienThoai`, `MatKhauHash`, and `DiemTichLuy`.

After setting the variables, redeploy the Vercel project. A wrong login should
return HTTP 401; a database/network problem returns HTTP 503, and missing
environment variables return HTTP 500. The function requires bcrypt password
hashes in the database.

This function implements authentication only. The pharmacy dashboard and
other business APIs still require the FastAPI backend and database described
in [the Azure deployment guide](./azure-fastapi-deployment.md).
