import asyncio
from copy import deepcopy
from datetime import date, datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from main import app  # noqa: E402
except ModuleNotFoundError:
    from fastapi import FastAPI  # noqa: E402
    from routers.khach_hang_router import router as khach_hang_router  # noqa: E402

    app = FastAPI(title="Test Quản Lý Nhà Thuốc API")
    app.include_router(khach_hang_router)
from services import khach_hang_service  # noqa: E402
from services.khach_hang_service import CustomerNotFoundError  # noqa: E402


class InMemoryCustomerDB:
    """Mô phỏng SQL Server cho nghiệp vụ KhachHang, HoaDon và ChiTietHoaDon (US-09)."""

    def __init__(self):
        now = datetime(2026, 12, 3, 9, 0, 0)
        today = date.today()
        self.state = {
            "NguoiDung": {
                1: {"MaND": 1, "HoTen": "Nguyễn Văn Quản Lý"},
                2: {"MaND": 2, "HoTen": "Trần Thị Dược Sĩ"},
            },
            "Thuoc": {
                1: {
                    "MaThuoc": 1,
                    "TenThuoc": "Panadol Extra",
                    "HoatChat": "Paracetamol 500mg + Caffeine 65mg",
                    "DonViBanLe": "Viên",
                    "LaThuocKeDon": 0,
                },
                2: {
                    "MaThuoc": 2,
                    "TenThuoc": "Augmentin 625mg",
                    "HoatChat": "Amoxicillin + Acid Clavulanic",
                    "DonViBanLe": "Viên",
                    "LaThuocKeDon": 1,
                },
            },
            "LoThuoc": {
                3: {
                    "MaLo": 3,
                    "MaThuoc": 1,
                    "SoLo": "LOT-PN-03",
                    "HanSuDung": today + timedelta(days=365),
                },
                4: {
                    "MaLo": 4,
                    "MaThuoc": 2,
                    "SoLo": "LOT-AU-01",
                    "HanSuDung": today + timedelta(days=300),
                },
            },
            "KhachHang": [
                {
                    "MaKH": 1,
                    "HoTen": "Phạm Minh Tuấn",
                    "SoDienThoai": "0905123456",
                    "DiaChi": "12 Lê Lợi, TP. Huế",
                    "NamSinh": 1985,
                    "GioiTinh": "Nam",
                    "GhiChuDiUng": "Dị ứng kháng sinh nhóm Penicillin",
                    "NgayTao": now - timedelta(days=15),
                },
                {
                    "MaKH": 2,
                    "HoTen": "Hoàng Thị Lan",
                    "SoDienThoai": "0914987654",
                    "DiaChi": "88 Nguyễn Huệ, Đà Nẵng",
                    "NamSinh": 1992,
                    "GioiTinh": "Nữ",
                    "GhiChuDiUng": None,
                    "NgayTao": now - timedelta(days=5),
                },
            ],
            "HoaDon": [
                {
                    "MaHD": 1,
                    "NgayLap": now - timedelta(days=10),
                    "MaND": 2,
                    "MaKH": 1,
                    "ThongTinDonBacSi": None,
                    "TongTien": Decimal("15000.00"),
                },
                {
                    "MaHD": 2,
                    "NgayLap": now - timedelta(days=2),
                    "MaND": 2,
                    "MaKH": 1,
                    "ThongTinDonBacSi": "BS. Lê Minh - BV Trung ương Huế",
                    "TongTien": Decimal("252000.00"),
                },
            ],
            "ChiTietHoaDon": [
                {
                    "MaHD": 1,
                    "MaLo": 3,
                    "SoLuongBan": 10,
                    "DonGiaBan": Decimal("1500.00"),
                },
                {
                    "MaHD": 2,
                    "MaLo": 4,
                    "SoLuongBan": 14,
                    "DonGiaBan": Decimal("18000.00"),
                },
            ],
            "_seq": {"KhachHang": 2},
        }
        self.commit_count = 0
        self.rollback_count = 0

    def connect(self):
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, db: InMemoryCustomerDB):
        self.db = db
        self.autocommit = True
        self.snapshot = deepcopy(db.state)
        self.closed = False

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.snapshot = deepcopy(self.db.state)
        self.db.commit_count += 1

    def rollback(self):
        self.db.state = deepcopy(self.snapshot)
        self.db.rollback_count += 1

    def close(self):
        self.closed = True


class FakeCursor:
    def __init__(self, conn: FakeConnection):
        self.conn = conn
        self.description = []
        self._rows = []
        self._idx = 0

    def _set_result(self, cols: list[str], rows: list[tuple]):
        self.description = [(c,) for c in cols]
        self._rows = rows
        self._idx = 0

    def execute(self, sql: str, params=()):
        norm = " ".join(sql.split())
        state = self.conn.db.state
        self.description = []
        self._rows = []
        self._idx = 0

        cust_cols = [
            "MaKH",
            "HoTen",
            "SoDienThoai",
            "DiaChi",
            "NamSinh",
            "GioiTinh",
            "GhiChuDiUng",
            "NgayTao",
        ]

        if norm.startswith(
            "SELECT MaKH, HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao FROM KhachHang WHERE HoTen LIKE ?"
        ):
            kw = params[0].strip("%").casefold()
            matched = [
                c
                for c in state["KhachHang"]
                if kw in c["HoTen"].casefold()
                or kw in c["SoDienThoai"].casefold()
                or kw in (c["DiaChi"] or "").casefold()
            ]
            matched.sort(key=lambda c: (c["NgayTao"], c["MaKH"]), reverse=True)
            self._set_result(cust_cols, [tuple(c[col] for col in cust_cols) for c in matched])
        elif norm.startswith(
            "SELECT MaKH, HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao FROM KhachHang ORDER BY"
        ):
            ordered = sorted(
                state["KhachHang"], key=lambda c: (c["NgayTao"], c["MaKH"]), reverse=True
            )
            self._set_result(cust_cols, [tuple(c[col] for col in cust_cols) for c in ordered])
        elif norm.startswith(
            "SELECT MaKH, HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao FROM KhachHang WHERE MaKH = ?"
        ):
            ma_kh = int(params[0])
            matched = [c for c in state["KhachHang"] if c["MaKH"] == ma_kh]
            self._set_result(cust_cols, [tuple(c[col] for col in cust_cols) for c in matched])
        elif norm.startswith(
            "SELECT MaKH, HoTen, SoDienThoai, DiaChi, NamSinh, GioiTinh, GhiChuDiUng, NgayTao FROM KhachHang WHERE SoDienThoai = ?"
        ):
            sdt = params[0]
            matched = [c for c in state["KhachHang"] if c["SoDienThoai"] == sdt]
            self._set_result(cust_cols, [tuple(c[col] for col in cust_cols) for c in matched])
        elif norm == "SELECT MaKH FROM KhachHang WHERE SoDienThoai = ?":
            sdt = params[0]
            self._set_result(
                ["MaKH"], [(c["MaKH"],) for c in state["KhachHang"] if c["SoDienThoai"] == sdt]
            )
        elif norm == "SELECT MaKH FROM KhachHang WHERE SoDienThoai = ? AND MaKH <> ?":
            sdt, ma_kh = params[0], int(params[1])
            self._set_result(
                ["MaKH"],
                [
                    (c["MaKH"],)
                    for c in state["KhachHang"]
                    if c["SoDienThoai"] == sdt and c["MaKH"] != ma_kh
                ],
            )
        elif norm.startswith("INSERT INTO KhachHang"):
            ho_ten, sdt, dia_chi, nam_sinh, gioi_tinh, ghi_chu = params
            if any(c["SoDienThoai"] == sdt for c in state["KhachHang"]):
                raise RuntimeError("UQ_KhachHang_SoDienThoai violated")
            state["_seq"]["KhachHang"] += 1
            new_row = {
                "MaKH": state["_seq"]["KhachHang"],
                "HoTen": ho_ten,
                "SoDienThoai": sdt,
                "DiaChi": dia_chi,
                "NamSinh": nam_sinh,
                "GioiTinh": gioi_tinh,
                "GhiChuDiUng": ghi_chu,
                "NgayTao": datetime(2026, 12, 3, 12, 30, 0),
            }
            state["KhachHang"].append(new_row)
            self._set_result(cust_cols, [tuple(new_row[col] for col in cust_cols)])
        elif norm.startswith("UPDATE KhachHang SET"):
            ho_ten, sdt, dia_chi, nam_sinh, gioi_tinh, ghi_chu, ma_kh = params
            ma_kh = int(ma_kh)
            for c in state["KhachHang"]:
                if c["MaKH"] == ma_kh:
                    c["HoTen"] = ho_ten
                    c["SoDienThoai"] = sdt
                    c["DiaChi"] = dia_chi
                    c["NamSinh"] = nam_sinh
                    c["GioiTinh"] = gioi_tinh
                    c["GhiChuDiUng"] = ghi_chu
                    break
        elif norm == "SELECT TOP 1 MaHD FROM HoaDon WHERE MaKH = ?":
            ma_kh = int(params[0])
            rows = [(hd["MaHD"],) for hd in state["HoaDon"] if hd["MaKH"] == ma_kh][:1]
            self._set_result(["MaHD"], rows)
        elif norm == "DELETE FROM KhachHang WHERE MaKH = ?":
            ma_kh = int(params[0])
            state["KhachHang"] = [c for c in state["KhachHang"] if c["MaKH"] != ma_kh]
        elif norm.startswith("SELECT hd.MaHD, hd.NgayLap, hd.MaND"):
            ma_kh = int(params[0])
            ma_hd_filter = int(params[1]) if len(params) > 1 else None
            matched = [
                hd
                for hd in state["HoaDon"]
                if hd["MaKH"] == ma_kh
                and (ma_hd_filter is None or hd["MaHD"] == ma_hd_filter)
            ]
            matched.sort(key=lambda h: (h["NgayLap"], h["MaHD"]), reverse=True)
            cols = [
                "MaHD",
                "NgayLap",
                "MaND",
                "NguoiLap",
                "MaKH",
                "ThongTinDonBacSi",
                "TongTien",
            ]
            rows = [
                (
                    hd["MaHD"],
                    hd["NgayLap"],
                    hd["MaND"],
                    state["NguoiDung"].get(hd["MaND"], {}).get("HoTen"),
                    hd["MaKH"],
                    hd["ThongTinDonBacSi"],
                    hd["TongTien"],
                )
                for hd in matched
            ]
            self._set_result(cols, rows)
        elif norm.startswith("SELECT ct.MaHD, ct.MaLo, lo.SoLo"):
            ma_kh = int(params[0])
            ma_hd_filter = int(params[1]) if len(params) > 1 else None
            hd_map = {
                hd["MaHD"]: hd
                for hd in state["HoaDon"]
                if hd["MaKH"] == ma_kh
                and (ma_hd_filter is None or hd["MaHD"] == ma_hd_filter)
            }
            joined = []
            for ct in state["ChiTietHoaDon"]:
                hd = hd_map.get(ct["MaHD"])
                if not hd:
                    continue
                lo = state["LoThuoc"][ct["MaLo"]]
                thuoc = state["Thuoc"][lo["MaThuoc"]]
                thanh_tien = Decimal(ct["SoLuongBan"]) * ct["DonGiaBan"]
                joined.append(
                    (
                        hd["NgayLap"],
                        ct["MaHD"],
                        ct["MaLo"],
                        lo["SoLo"],
                        lo["HanSuDung"],
                        thuoc["MaThuoc"],
                        thuoc["TenThuoc"],
                        thuoc["HoatChat"],
                        thuoc["DonViBanLe"],
                        thuoc["LaThuocKeDon"],
                        ct["SoLuongBan"],
                        ct["DonGiaBan"],
                        thanh_tien,
                    )
                )
            joined.sort(key=lambda x: (-x[0].timestamp(), -x[1], x[6], x[2]))
            cols = [
                "MaHD",
                "MaLo",
                "SoLo",
                "HanSuDung",
                "MaThuoc",
                "TenThuoc",
                "HoatChat",
                "DonViBanLe",
                "LaThuocKeDon",
                "SoLuongBan",
                "DonGiaBan",
                "ThanhTien",
            ]
            self._set_result(cols, [row[1:] for row in joined])
        else:
            raise NotImplementedError(f"Unhandled SQL in mock: {norm}")

    def fetchone(self):
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchall(self):
        rows = self._rows[self._idx :]
        self._idx = len(self._rows)
        return rows

    def close(self):
        pass


async def _call_asgi(method: str, path: str, payload: dict | None = None, query: str = "") -> tuple[int, dict]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else b""
    headers = [(b"host", b"testserver")]
    if payload is not None:
        headers.extend(
            [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
            ]
        )

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": query.encode("utf-8"),
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }

    messages = [{"type": "http.request", "body": body, "more_body": False}]
    sent = []

    async def receive():
        return messages.pop(0) if messages else {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    await app(scope, receive, send)
    status_code = next(m["status"] for m in sent if m["type"] == "http.response.start")
    raw_body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status_code, json.loads(raw_body.decode("utf-8"))


class TestKhachHangUS09(unittest.TestCase):
    def setUp(self):
        self.db = InMemoryCustomerDB()

    def test_them_khach_hang_thanh_cong_va_chan_trung_sdt(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            created = khach_hang_service.tao_khach_hang(
                {
                    "hoTen": "Trần Văn Bình",
                    "soDienThoai": "0935 111 222",
                    "diaChi": "99 Hai Bà Trưng, TP. Huế",
                    "namSinh": 1990,
                    "gioiTinh": "Nam",
                    "ghiChuDiUng": "Dị ứng Sulfa",
                }
            )
            self.assertEqual(created["MaKH"], 3)
            self.assertEqual(created["SoDienThoai"], "0935111222")
            self.assertEqual(created["GhiChuDiUng"], "Dị ứng Sulfa")
            self.assertEqual(self.db.commit_count, 1)

            snapshot_before_dup = deepcopy(self.db.state)
            with self.assertRaises(ValueError) as ctx:
                khach_hang_service.tao_khach_hang(
                    {
                        "hoTen": "Người trùng SĐT",
                        "soDienThoai": "0905123456",
                    }
                )
            self.assertIn("đã được đăng ký", str(ctx.exception))
            self.assertEqual(self.db.rollback_count, 1)
            self.assertEqual(self.db.state, snapshot_before_dup)

    def test_validate_ho_ten_va_sdt_khong_hop_le(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError):
                khach_hang_service.tao_khach_hang(
                    {"hoTen": "   ", "soDienThoai": "0905123456"}
                )
            with self.assertRaises(ValueError):
                khach_hang_service.tao_khach_hang(
                    {"hoTen": "Nguyễn A", "soDienThoai": "abc123"}
                )

    def test_tim_kiem_va_tra_cuu_theo_sdt(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            all_list = khach_hang_service.danh_sach_va_tim_kiem_khach_hang()
            self.assertEqual([c["MaKH"] for c in all_list], [2, 1])

            by_name = khach_hang_service.danh_sach_va_tim_kiem_khach_hang("Tuấn")
            self.assertEqual(len(by_name), 1)
            self.assertEqual(by_name[0]["MaKH"], 1)

            by_addr = khach_hang_service.danh_sach_va_tim_kiem_khach_hang("Đà Nẵng")
            self.assertEqual(len(by_addr), 1)
            self.assertEqual(by_addr[0]["MaKH"], 2)

            by_phone = khach_hang_service.tim_khach_hang_theo_sdt("0905 123 456")
            self.assertEqual(by_phone["HoTen"], "Phạm Minh Tuấn")
            self.assertIn("Penicillin", by_phone["GhiChuDiUng"])

            with self.assertRaises(CustomerNotFoundError):
                khach_hang_service.tim_khach_hang_theo_sdt("0999999999")

    def test_cap_nhat_va_xoa_khach_hang(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            updated = khach_hang_service.cap_nhat_khach_hang(
                2,
                {
                    "hoTen": "Hoàng Thị Lan Anh",
                    "soDienThoai": "0914987654",
                    "diaChi": "10 Bạch Đằng, Đà Nẵng",
                    "ghiChuDiUng": "Không có",
                },
            )
            self.assertEqual(updated["HoTen"], "Hoàng Thị Lan Anh")
            self.assertEqual(updated["DiaChi"], "10 Bạch Đằng, Đà Nẵng")

            with self.assertRaises(ValueError) as dup_ctx:
                khach_hang_service.cap_nhat_khach_hang(
                    2,
                    {"hoTen": "Hoàng Thị Lan Anh", "soDienThoai": "0905123456"},
                )
            self.assertIn("đã được sử dụng", str(dup_ctx.exception))

            # Khách mã 1 đã có hóa đơn -> không cho xóa
            with self.assertRaises(ValueError) as del_ctx:
                khach_hang_service.xoa_khach_hang(1)
            self.assertIn("lịch sử hóa đơn", str(del_ctx.exception))

            # Khách mã 2 chưa có hóa đơn -> xóa thành công
            deleted = khach_hang_service.xoa_khach_hang(2)
            self.assertEqual(deleted["maKH"], 2)
            with self.assertRaises(CustomerNotFoundError):
                khach_hang_service.lay_khach_hang_theo_id(2)

    def test_truy_xuat_lich_su_hoa_don_va_chi_tiet_don_thuoc_cu(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            history = khach_hang_service.lay_lich_su_mua_hang(1)
            self.assertEqual(history["khachHang"]["HoTen"], "Phạm Minh Tuấn")
            self.assertEqual(history["tongSoHoaDon"], 2)
            self.assertEqual(history["tongChiTieu"], 267000.0)

            orders = history["lichSuHoaDon"]
            self.assertEqual([o["MaHD"] for o in orders], [2, 1])  # Mới nhất lên đầu
            self.assertEqual(orders[0]["NguoiLap"], "Trần Thị Dược Sĩ")
            self.assertEqual(orders[0]["ThongTinDonBacSi"], "BS. Lê Minh - BV Trung ương Huế")
            self.assertEqual(orders[0]["chiTietThuoc"][0]["TenThuoc"], "Augmentin 625mg")
            self.assertTrue(orders[0]["chiTietThuoc"][0]["LaThuocKeDon"])
            self.assertEqual(orders[0]["chiTietThuoc"][0]["SoLuongBan"], 14)
            self.assertEqual(orders[0]["chiTietThuoc"][0]["ThanhTien"], 252000.0)

            single = khach_hang_service.lay_chi_tiet_hoa_don_khach_hang(1, 1)
            self.assertEqual(single["hoaDon"]["chiTietThuoc"][0]["TenThuoc"], "Panadol Extra")
            self.assertFalse(single["hoaDon"]["chiTietThuoc"][0]["LaThuocKeDon"])

            empty_hist = khach_hang_service.lay_lich_su_mua_hang(2)
            self.assertEqual(empty_hist["tongSoHoaDon"], 0)
            self.assertEqual(empty_hist["tongChiTieu"], 0.0)
            self.assertEqual(empty_hist["lichSuHoaDon"], [])

            with self.assertRaises(CustomerNotFoundError):
                khach_hang_service.lay_chi_tiet_hoa_don_khach_hang(2, 1)

    def test_http_endpoints_asgi(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            st, res = asyncio.run(_call_asgi("GET", "/api/khach-hang", query="q=Tu%E1%BA%A5n"))
            self.assertEqual(st, 200)
            self.assertEqual(len(res["data"]), 1)

            st_search, res_search = asyncio.run(
                _call_asgi("GET", "/api/khach-hang/search", query="q=0914")
            )
            self.assertEqual(st_search, 200)
            self.assertEqual(res_search["data"][0]["MaKH"], 2)

            st_phone, res_phone = asyncio.run(
                _call_asgi("GET", "/api/khach-hang/phone/0905123456")
            )
            self.assertEqual(st_phone, 200)
            self.assertEqual(res_phone["data"]["MaKH"], 1)

            st_404, _ = asyncio.run(_call_asgi("GET", "/api/khach-hang/phone/0999888777"))
            self.assertEqual(st_404, 404)

            st_post, res_post = asyncio.run(
                _call_asgi(
                    "POST",
                    "/api/khach-hang",
                    {
                        "hoTen": "Lê Minh Khoa",
                        "soDienThoai": "0977666555",
                        "diaChi": "TP. Huế",
                        "ghiChuDiUng": "Không",
                    },
                )
            )
            self.assertEqual(st_post, 201)
            new_id = res_post["data"]["MaKH"]

            st_dup, res_dup = asyncio.run(
                _call_asgi(
                    "POST",
                    "/api/khach-hang",
                    {"hoTen": "Trùng SĐT", "soDienThoai": "0977666555"},
                )
            )
            self.assertEqual(st_dup, 400)
            self.assertIn("đã được đăng ký", res_dup["detail"])

            st_put, res_put = asyncio.run(
                _call_asgi(
                    "PUT",
                    f"/api/khach-hang/{new_id}",
                    {
                        "hoTen": "Lê Minh Khoa (Đã sửa)",
                        "soDienThoai": "0977666555",
                        "diaChi": "Đà Nẵng",
                    },
                )
            )
            self.assertEqual(st_put, 200)
            self.assertEqual(res_put["data"]["HoTen"], "Lê Minh Khoa (Đã sửa)")

            st_hist, res_hist = asyncio.run(_call_asgi("GET", "/api/khach-hang/1/lich-su"))
            self.assertEqual(st_hist, 200)
            self.assertEqual(res_hist["data"]["tongSoHoaDon"], 2)

            st_hd, res_hd = asyncio.run(_call_asgi("GET", "/api/khach-hang/1/hoa-don/2"))
            self.assertEqual(st_hd, 200)
            self.assertEqual(res_hd["data"]["hoaDon"]["MaHD"], 2)

            st_del, _ = asyncio.run(_call_asgi("DELETE", f"/api/khach-hang/{new_id}"))
            self.assertEqual(st_del, 200)

    def test_chuan_hoa_sdt_84_va_validate_gioi_tinh(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            cust_plus84 = khach_hang_service.tim_khach_hang_theo_sdt("+84905123456")
            self.assertEqual(cust_plus84["MaKH"], 1)

            cust_84 = khach_hang_service.tim_khach_hang_theo_sdt("84 905-123-456")
            self.assertEqual(cust_84["MaKH"], 1)

            with self.assertRaises(ValueError) as dup_ctx:
                khach_hang_service.tao_khach_hang(
                    {"hoTen": "Trùng +84", "soDienThoai": "+84905123456"}
                )
            self.assertIn("đã được đăng ký", str(dup_ctx.exception))

            created = khach_hang_service.tao_khach_hang(
                {
                    "hoTen": "Nguyễn Quốc Huy",
                    "soDienThoai": "+84935 222 333",
                    "gioiTinh": "nam",
                }
            )
            self.assertEqual(created["SoDienThoai"], "0935222333")
            self.assertEqual(created["GioiTinh"], "Nam")

            with self.assertRaises(ValueError) as gender_ctx:
                khach_hang_service.tao_khach_hang(
                    {
                        "hoTen": "Sai giới tính",
                        "soDienThoai": "0935444555",
                        "gioiTinh": "KhongRo",
                    }
                )
            self.assertIn("Giới tính", str(gender_ctx.exception))

    def test_thong_ke_khach_hang_va_endpoint_http(self):
        with patch.object(khach_hang_service, "get_connection", self.db.connect):
            stats = khach_hang_service.thong_ke_khach_hang()
            self.assertEqual(
                stats,
                {
                    "tongKhachHang": 2,
                    "coGhiChuDiUng": 1,
                    "khongGhiChuDiUng": 1,
                },
            )

            st_stats, res_stats = asyncio.run(_call_asgi("GET", "/api/khach-hang/thong-ke"))
            self.assertEqual(st_stats, 200)
            self.assertTrue(res_stats["success"])
            self.assertEqual(res_stats["data"], stats)

            khach_hang_service.tao_khach_hang(
                {
                    "hoTen": "Lê Thị Mai",
                    "soDienThoai": "0966123789",
                    "ghiChuDiUng": "Dị ứng Aspirin",
                }
            )
            st_after, res_after = asyncio.run(_call_asgi("GET", "/api/khach-hang/thong-ke"))
            self.assertEqual(st_after, 200)
            self.assertEqual(
                res_after["data"],
                {
                    "tongKhachHang": 3,
                    "coGhiChuDiUng": 2,
                    "khongGhiChuDiUng": 1,
                },
            )


if __name__ == "__main__":
    unittest.main()
