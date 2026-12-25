import asyncio
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from main import app  # noqa: E402
except ModuleNotFoundError:
    from fastapi import FastAPI  # noqa: E402
    from routers.api_router import router as api_router  # noqa: E402

    app = FastAPI(title="Test Quản Lý Nhà Thuốc API")
    app.include_router(api_router)
from routers.api_router import (  # noqa: E402
    ChiTietBanModel,
    ChiTietNhapModel,
    HoaDonRequestModel,
    PhieuNhapRequestModel,
    post_hoa_don,
    post_phieu_nhap,
)
from services import ban_hang_service, nhap_kho_service  # noqa: E402


class InMemoryPharmacyDB:
    """Mô phỏng SQL Server (bảng, ràng buộc, transaction commit/rollback) cho kiểm thử."""

    def __init__(self):
        today = date.today()
        self.state = {
            "NguoiDung": {
                1: {"TrangThai": 1},
                2: {"TrangThai": 1},
                3: {"TrangThai": 1},
                99: {"TrangThai": 0},
            },
            "NhaCungCap": {
                1: {"TrangThai": 1},
                2: {"TrangThai": 1},
                99: {"TrangThai": 0},
            },
            "KhachHang": {1: {}, 2: {}},
            "Thuoc": {
                1: {
                    "MaThuoc": 1,
                    "TenThuoc": "Panadol Extra",
                    "DonViNhap": "Hộp",
                    "DonViBanLe": "Viên",
                    "TyLeQuyDoi": 100,
                    "GiaBanLe": Decimal("1500.00"),
                    "LaThuocKeDon": 0,
                    "TrangThai": 1,
                },
                2: {
                    "MaThuoc": 2,
                    "TenThuoc": "Augmentin 625mg",
                    "DonViNhap": "Hộp",
                    "DonViBanLe": "Viên",
                    "TyLeQuyDoi": 14,
                    "GiaBanLe": Decimal("18000.00"),
                    "LaThuocKeDon": 1,
                    "TrangThai": 1,
                },
                99: {
                    "MaThuoc": 99,
                    "TenThuoc": "Thuốc ngừng bán",
                    "DonViNhap": "Hộp",
                    "DonViBanLe": "Viên",
                    "TyLeQuyDoi": 10,
                    "GiaBanLe": Decimal("1000.00"),
                    "LaThuocKeDon": 0,
                    "TrangThai": 0,
                },
            },
            "LoThuoc": [
                {
                    "MaLo": 1,
                    "MaThuoc": 1,
                    "SoLo": "LOT-PN-01",
                    "NgaySanXuat": today - timedelta(days=730),
                    "HanSuDung": today - timedelta(days=5),
                    "GiaNhapCoBan": Decimal("1000.00"),
                    "SoLuongTon": 40,
                    "TrangThai": "HetHan",
                },
                {
                    "MaLo": 2,
                    "MaThuoc": 1,
                    "SoLo": "LOT-PN-02",
                    "NgaySanXuat": today - timedelta(days=365),
                    "HanSuDung": today + timedelta(days=15),
                    "GiaNhapCoBan": Decimal("1050.00"),
                    "SoLuongTon": 30,
                    "TrangThai": "ConHan",
                },
                {
                    "MaLo": 3,
                    "MaThuoc": 1,
                    "SoLo": "LOT-PN-03",
                    "NgaySanXuat": today - timedelta(days=60),
                    "HanSuDung": today + timedelta(days=365),
                    "GiaNhapCoBan": Decimal("1100.00"),
                    "SoLuongTon": 500,
                    "TrangThai": "ConHan",
                },
                {
                    "MaLo": 4,
                    "MaThuoc": 2,
                    "SoLo": "LOT-AU-01",
                    "NgaySanXuat": today - timedelta(days=90),
                    "HanSuDung": today + timedelta(days=300),
                    "GiaNhapCoBan": Decimal("14000.00"),
                    "SoLuongTon": 28,
                    "TrangThai": "ConHan",
                },
            ],
            "PhieuNhap": [],
            "ChiTietPhieuNhap": [],
            "HoaDon": [],
            "ChiTietHoaDon": [],
            "_seq": {"LoThuoc": 4, "PhieuNhap": 0, "HoaDon": 0},
        }
        self.commit_count = 0
        self.rollback_count = 0
        self.fail_on_sql_substring = None

    def connect(self):
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, db: InMemoryPharmacyDB):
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
        self._rows = []
        self._idx = 0
        self.closed = False

    def execute(self, sql: str, params=()):
        norm = " ".join(sql.split())
        if self.conn.db.fail_on_sql_substring and self.conn.db.fail_on_sql_substring in norm:
            raise RuntimeError("Simulated SQL Server failure")

        state = self.conn.db.state
        self._rows = []
        self._idx = 0

        if norm.startswith("SELECT TrangThai FROM NguoiDung"):
            row = state["NguoiDung"].get(int(params[0]))
            self._rows = [(row["TrangThai"],)] if row else []
        elif norm.startswith("SELECT TrangThai FROM NhaCungCap"):
            row = state["NhaCungCap"].get(int(params[0]))
            self._rows = [(row["TrangThai"],)] if row else []
        elif norm.startswith("SELECT 1 FROM KhachHang"):
            self._rows = [(1,)] if int(params[0]) in state["KhachHang"] else []
        elif norm.startswith("SELECT MaThuoc, TenThuoc, DonViNhap, DonViBanLe"):
            t = state["Thuoc"].get(int(params[0]))
            if t:
                self._rows = [
                    (
                        t["MaThuoc"],
                        t["TenThuoc"],
                        t["DonViNhap"],
                        t["DonViBanLe"],
                        t["TyLeQuyDoi"],
                        t["GiaBanLe"],
                        t["LaThuocKeDon"],
                        t["TrangThai"],
                    )
                ]
        elif norm.startswith("SELECT MaLo FROM LoThuoc WHERE MaThuoc = ? AND SoLo = ?"):
            ma_thuoc, so_lo = int(params[0]), params[1]
            self._rows = [
                (lot["MaLo"],)
                for lot in state["LoThuoc"]
                if lot["MaThuoc"] == ma_thuoc and lot["SoLo"].casefold() == so_lo.casefold()
            ]
        elif norm.startswith("INSERT INTO PhieuNhap"):
            state["_seq"]["PhieuNhap"] += 1
            ma_pn = state["_seq"]["PhieuNhap"]
            state["PhieuNhap"].append(
                {
                    "MaPN": ma_pn,
                    "MaNCC": int(params[0]),
                    "MaND": int(params[1]),
                    "TongTienNhap": Decimal(str(params[2])),
                    "GhiChu": params[3],
                }
            )
            self._rows = [(ma_pn,)]
        elif norm.startswith("INSERT INTO LoThuoc"):
            ma_thuoc, so_lo, nsx, hsd, gia_nhap, so_luong = params
            if hsd <= nsx:
                raise RuntimeError("CHK_HanSuDung violated")
            for lot in state["LoThuoc"]:
                if lot["MaThuoc"] == int(ma_thuoc) and lot["SoLo"].casefold() == so_lo.casefold():
                    raise RuntimeError("UQ_Thuoc_SoLo violated")
            state["_seq"]["LoThuoc"] += 1
            ma_lo = state["_seq"]["LoThuoc"]
            state["LoThuoc"].append(
                {
                    "MaLo": ma_lo,
                    "MaThuoc": int(ma_thuoc),
                    "SoLo": so_lo,
                    "NgaySanXuat": nsx,
                    "HanSuDung": hsd,
                    "GiaNhapCoBan": Decimal(str(gia_nhap)),
                    "SoLuongTon": int(so_luong),
                    "TrangThai": "ConHan",
                }
            )
            self._rows = [(ma_lo,)]
        elif norm.startswith("INSERT INTO ChiTietPhieuNhap"):
            ma_pn, ma_lo, so_luong, don_gia = params
            for row in state["ChiTietPhieuNhap"]:
                if row["MaPN"] == int(ma_pn) and row["MaLo"] == int(ma_lo):
                    raise RuntimeError("PK_ChiTietPhieuNhap violated")
            state["ChiTietPhieuNhap"].append(
                {
                    "MaPN": int(ma_pn),
                    "MaLo": int(ma_lo),
                    "SoLuongNhap": int(so_luong),
                    "DonGiaNhap": Decimal(str(don_gia)),
                }
            )
        elif norm.startswith("INSERT INTO HoaDon"):
            state["_seq"]["HoaDon"] += 1
            ma_hd = state["_seq"]["HoaDon"]
            state["HoaDon"].append(
                {
                    "MaHD": ma_hd,
                    "MaND": int(params[0]),
                    "MaKH": params[1],
                    "ThongTinDonBacSi": params[2],
                    "TongTien": Decimal("0.00"),
                }
            )
            self._rows = [(ma_hd,)]
        elif norm.startswith("SELECT MaLo, SoLo, HanSuDung, SoLuongTon FROM LoThuoc"):
            today = date.today()
            ma_thuoc = int(params[0])
            eligible = [
                lot
                for lot in state["LoThuoc"]
                if lot["MaThuoc"] == ma_thuoc
                and lot["SoLuongTon"] > 0
                and lot["HanSuDung"] > today
                and lot["TrangThai"] == "ConHan"
            ]
            eligible.sort(key=lambda x: (x["HanSuDung"], x["MaLo"]))
            self._rows = [
                (lot["MaLo"], lot["SoLo"], lot["HanSuDung"], lot["SoLuongTon"])
                for lot in eligible
            ]
        elif norm.startswith("UPDATE LoThuoc SET SoLuongTon = SoLuongTon - ? WHERE MaLo = ?"):
            tru, ma_lo = int(params[0]), int(params[1])
            for lot in state["LoThuoc"]:
                if lot["MaLo"] == ma_lo:
                    if lot["SoLuongTon"] < tru:
                        raise RuntimeError("CK_SoLuongTon >= 0 violated")
                    lot["SoLuongTon"] -= tru
                    break
        elif norm.startswith("INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan)"):
            ma_hd, ma_lo, so_luong, don_gia = params
            for row in state["ChiTietHoaDon"]:
                if row["MaHD"] == int(ma_hd) and row["MaLo"] == int(ma_lo):
                    raise RuntimeError("PK_ChiTietHoaDon violated")
            state["ChiTietHoaDon"].append(
                {
                    "MaHD": int(ma_hd),
                    "MaLo": int(ma_lo),
                    "SoLuongBan": int(so_luong),
                    "DonGiaBan": Decimal(str(don_gia)),
                }
            )
        elif norm.startswith("UPDATE HoaDon SET TongTien = ? WHERE MaHD = ?"):
            tong_tien, ma_hd = Decimal(str(params[0])), int(params[1])
            for hd in state["HoaDon"]:
                if hd["MaHD"] == ma_hd:
                    hd["TongTien"] = tong_tien
                    break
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
        self.closed = True


async def _call_asgi(
    method: str, path: str, payload: dict | None = None, *, query: str = ""
) -> tuple[int, dict]:
    """Gọi trực tiếp ASGI app FastAPI để kiểm tra routing và HTTP status codes."""
    body = json.dumps(payload).encode("utf-8") if payload is not None else b""
    headers = [(b"host", b"testserver")]
    if payload is not None:
        headers.append((b"content-type", b"application/json"))
        headers.append((b"content-length", str(len(body)).encode("ascii")))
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


class TestNhapKhoVaBanHangFEFO(unittest.TestCase):
    def setUp(self):
        self.db = InMemoryPharmacyDB()
        self.today = date.today()

    def test_nhap_kho_quy_doi_hop_sang_vien_va_sinh_lo_moi(self):
        with patch.object(nhap_kho_service, "get_connection", self.db.connect):
            res = nhap_kho_service.tao_phieu_nhap(
                ma_ncc=1,
                ma_nd=3,
                ghi_chu="Nhập Panadol đợt mới",
                chi_tiet_nhap=[
                    {
                        "maThuoc": 1,
                        "soLo": "LOT-PN-04",
                        "ngaySanXuat": self.today - timedelta(days=30),
                        "hanSuDung": self.today + timedelta(days=730),
                        "soLuongNhap": 5,
                        "donViNhap": "Hộp",
                        "donGiaNhap": 100000,
                    }
                ],
            )

        self.assertEqual(self.db.commit_count, 1)
        self.assertEqual(self.db.rollback_count, 0)
        self.assertEqual(res["maPN"], 1)
        self.assertEqual(res["tongTienNhap"], 500000.0)
        self.assertEqual(res["chiTietLo"][0]["soLuongQuyDoi"], 500)
        self.assertEqual(res["chiTietLo"][0]["giaNhapCoBan"], 1000.0)

        lo_moi = self.db.state["LoThuoc"][-1]
        self.assertEqual(lo_moi["SoLo"], "LOT-PN-04")
        self.assertEqual(lo_moi["SoLuongTon"], 500)
        self.assertEqual(lo_moi["GiaNhapCoBan"], Decimal("1000.00"))
        self.assertEqual(lo_moi["TrangThai"], "ConHan")

        ct_pn = self.db.state["ChiTietPhieuNhap"][-1]
        self.assertEqual(ct_pn["SoLuongNhap"], 500)
        self.assertEqual(ct_pn["DonGiaNhap"], Decimal("1000.00"))

    def test_nhap_kho_theo_don_vi_ban_le_va_nhieu_mat_hang(self):
        with patch.object(nhap_kho_service, "get_connection", self.db.connect):
            res = nhap_kho_service.tao_phieu_nhap(
                ma_ncc=2,
                ma_nd=3,
                chi_tiet_nhap=[
                    {
                        "maThuoc": 1,
                        "soLo": "LOT-PN-05",
                        "ngaySanXuat": self.today - timedelta(days=10),
                        "hanSuDung": self.today + timedelta(days=365),
                        "soLuongNhap": 50,
                        "donViNhap": "Viên",
                        "donGiaNhap": 1200,
                    },
                    {
                        "maThuoc": 2,
                        "soLo": "LOT-AU-02",
                        "ngaySanXuat": self.today - timedelta(days=10),
                        "hanSuDung": self.today + timedelta(days=365),
                        "soLuongNhap": 2,
                        "donGiaNhap": 196000,
                    },
                ],
            )

        self.assertEqual(self.db.commit_count, 1)
        self.assertEqual(res["tongTienNhap"], 452000.0)
        self.assertEqual(res["chiTietLo"][0]["soLuongQuyDoi"], 50)
        self.assertEqual(res["chiTietLo"][1]["soLuongQuyDoi"], 28)
        self.assertEqual(res["chiTietLo"][1]["giaNhapCoBan"], 14000.0)

    def test_nhap_kho_rollback_khi_mat_hang_thu_hai_trung_so_lo(self):
        initial_state = deepcopy(self.db.state)
        with patch.object(nhap_kho_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError) as ctx:
                nhap_kho_service.tao_phieu_nhap(
                    ma_ncc=1,
                    ma_nd=3,
                    chi_tiet_nhap=[
                        {
                            "maThuoc": 1,
                            "soLo": "LOT-PN-NEW",
                            "ngaySanXuat": self.today - timedelta(days=10),
                            "hanSuDung": self.today + timedelta(days=365),
                            "soLuongNhap": 2,
                            "donViNhap": "Hộp",
                            "donGiaNhap": 100000,
                        },
                        {
                            "maThuoc": 1,
                            "soLo": "LOT-PN-02",
                            "ngaySanXuat": self.today - timedelta(days=10),
                            "hanSuDung": self.today + timedelta(days=365),
                            "soLuongNhap": 1,
                            "donViNhap": "Hộp",
                            "donGiaNhap": 100000,
                        },
                    ],
                )

        self.assertIn("đã tồn tại", str(ctx.exception))
        self.assertEqual(self.db.commit_count, 0)
        self.assertEqual(self.db.rollback_count, 1)
        self.assertEqual(self.db.state, initial_state)

    def test_nhap_kho_tu_choi_lo_het_han_hoac_ngay_sai(self):
        with patch.object(nhap_kho_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError):
                nhap_kho_service.tao_phieu_nhap(
                    ma_ncc=1,
                    ma_nd=3,
                    chi_tiet_nhap=[
                        {
                            "maThuoc": 1,
                            "soLo": "LOT-EXPIRED",
                            "ngaySanXuat": self.today - timedelta(days=100),
                            "hanSuDung": self.today,
                            "soLuongNhap": 1,
                            "donGiaNhap": 100000,
                        }
                    ],
                )
        self.assertEqual(self.db.rollback_count, 1)
        self.assertEqual(len(self.db.state["PhieuNhap"]), 0)

    def test_ban_hang_fefo_tach_nhieu_lo_va_bo_qua_lo_het_han(self):
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            res = ban_hang_service.tao_hoa_don_fefo(
                ma_kh=1,
                ma_nd=2,
                chi_tiet_ban=[
                    {"maThuoc": 1, "soLuongMua": 50, "donViBan": "Viên"}
                ],
            )

        self.assertEqual(self.db.commit_count, 1)
        self.assertEqual(self.db.rollback_count, 0)
        self.assertEqual(res["maHD"], 1)
        self.assertEqual(res["tongTien"], 75000.0)

        lots = {lot["SoLo"]: lot["SoLuongTon"] for lot in self.db.state["LoThuoc"]}
        self.assertEqual(lots["LOT-PN-01"], 40)   # Hết hạn, không được trừ
        self.assertEqual(lots["LOT-PN-02"], 0)    # Hạn +15 ngày: xuất hết 30
        self.assertEqual(lots["LOT-PN-03"], 480)  # Hạn +365 ngày: xuất tiếp 20

        ct_hd = self.db.state["ChiTietHoaDon"]
        self.assertEqual(len(ct_hd), 2)
        self.assertEqual([(r["MaLo"], r["SoLuongBan"], r["DonGiaBan"]) for r in ct_hd], [
            (2, 30, Decimal("1500.00")),
            (3, 20, Decimal("1500.00")),
        ])

    def test_ban_hang_theo_hop_va_gop_cung_thuoc_khach_vang_lai(self):
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            res = ban_hang_service.tao_hoa_don_fefo(
                ma_kh=None,
                ma_nd=2,
                chi_tiet_ban=[
                    {"maThuoc": 1, "soLuongMua": 1, "donViBan": "Hộp"},
                    {"maThuoc": 1, "soLuongMua": 15, "donViBan": "Viên"},
                ],
            )

        self.assertEqual(self.db.commit_count, 1)
        self.assertIsNone(self.db.state["HoaDon"][0]["MaKH"])
        # 1 Hộp (100) + 15 Viên = 115 Viên => 30 (LOT-PN-02) + 85 (LOT-PN-03)
        self.assertEqual(res["tongTien"], 172500.0)
        lots = {lot["SoLo"]: lot["SoLuongTon"] for lot in self.db.state["LoThuoc"]}
        self.assertEqual(lots["LOT-PN-02"], 0)
        self.assertEqual(lots["LOT-PN-03"], 415)

    def test_ban_hang_thuoc_ke_don_bat_buoc_don_bac_si(self):
        initial_state = deepcopy(self.db.state)
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError) as ctx:
                ban_hang_service.tao_hoa_don_fefo(
                    ma_kh=1,
                    ma_nd=2,
                    chi_tiet_ban=[{"maThuoc": 2, "soLuongMua": 7, "donViBan": "Viên"}],
                )
        self.assertIn("thuốc kê đơn", str(ctx.exception))
        self.assertEqual(self.db.rollback_count, 1)
        self.assertEqual(self.db.state, initial_state)

        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            res = ban_hang_service.tao_hoa_don_fefo(
                ma_kh=1,
                ma_nd=2,
                chi_tiet_ban=[{"maThuoc": 2, "soLuongMua": 1, "donViBan": "Hộp"}],
                thong_tin_don_bac_si="BS. Nguyễn Văn A - BV Chợ Rẫy",
            )
        self.assertEqual(res["tongTien"], 252000.0)
        self.assertEqual(self.db.state["LoThuoc"][3]["SoLuongTon"], 14)

    def test_ban_hang_rollback_toan_bo_khi_mat_hang_sau_thieu_ton_kho(self):
        initial_state = deepcopy(self.db.state)
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError) as ctx:
                ban_hang_service.tao_hoa_don_fefo(
                    ma_kh=1,
                    ma_nd=2,
                    thong_tin_don_bac_si="BS. Test",
                    chi_tiet_ban=[
                        {"maThuoc": 2, "soLuongMua": 10, "donViBan": "Viên"},
                        {"maThuoc": 1, "soLuongMua": 600, "donViBan": "Viên"},
                    ],
                )

        self.assertIn("Không đủ tồn kho khả dụng", str(ctx.exception))
        self.assertIn("còn thiếu 70 Viên", str(ctx.exception))
        self.assertEqual(self.db.commit_count, 0)
        self.assertEqual(self.db.rollback_count, 1)
        # Lô thuốc Augmentin (mặt hàng 1 đã trừ trước đó) phải được rollback nguyên vẹn
        self.assertEqual(self.db.state, initial_state)

    def test_ban_hang_rollback_khi_loi_csdl_giua_chung(self):
        initial_state = deepcopy(self.db.state)
        self.db.fail_on_sql_substring = "INSERT INTO ChiTietHoaDon"
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            with self.assertRaises(RuntimeError):
                ban_hang_service.tao_hoa_don_fefo(
                    ma_kh=1,
                    ma_nd=2,
                    chi_tiet_ban=[{"maThuoc": 1, "soLuongMua": 10, "donViBan": "Viên"}],
                )
        self.assertEqual(self.db.commit_count, 0)
        self.assertEqual(self.db.rollback_count, 1)
        self.assertEqual(self.db.state, initial_state)

    def test_router_endpoints_va_asgi_http(self):
        with patch.object(nhap_kho_service, "get_connection", self.db.connect), patch.object(
            ban_hang_service, "get_connection", self.db.connect
        ):
            status_in, data_in = asyncio.run(
                _call_asgi(
                    "POST",
                    "/api/phieu-nhap",
                    {
                        "maNCC": 1,
                        "maND": 3,
                        "ghiChu": "Nhập qua HTTP",
                        "chiTietNhap": [
                            {
                                "maThuoc": 1,
                                "soLo": "LOT-HTTP-01",
                                "ngaySanXuat": (self.today - timedelta(days=5)).isoformat(),
                                "hanSuDung": (self.today + timedelta(days=10)).isoformat(),
                                "soLuongNhap": 1,
                                "donViNhap": "Hộp",
                                "donGiaNhap": 95000,
                            }
                        ],
                    },
                )
            )
            self.assertEqual(status_in, 200)
            self.assertTrue(data_in["success"])
            self.assertEqual(data_in["chiTietLo"][0]["soLuongQuyDoi"], 100)

            # Lô mới hạn +10 ngày phải được xuất trước LOT-PN-02 (+15 ngày) theo FEFO
            status_out, data_out = asyncio.run(
                _call_asgi(
                    "POST",
                    "/api/hoa-don",
                    {
                        "maKH": None,
                        "maND": 2,
                        "chiTietBan": [
                            {"maThuoc": 1, "soLuongMua": 120, "donViBan": "Viên"}
                        ],
                    },
                )
            )
            self.assertEqual(status_out, 200)
            self.assertTrue(data_out["success"])
            self.assertEqual(
                [(x["soLo"], x["soLuongBan"]) for x in data_out["chiTietLoDaXuat"]],
                [("LOT-HTTP-01", 100), ("LOT-PN-02", 20)],
            )

            # Thiếu tồn kho trả HTTP 400
            status_err, data_err = asyncio.run(
                _call_asgi(
                    "POST",
                    "/api/hoa-don",
                    {
                        "maKH": 1,
                        "maND": 2,
                        "chiTietBan": [
                            {"maThuoc": 1, "soLuongMua": 9999, "donViBan": "Viên"}
                        ],
                    },
                )
            )
            self.assertEqual(status_err, 400)
            self.assertIn("Không đủ tồn kho khả dụng", data_err["detail"])

            # Direct router handler smoke check
            pn_req = PhieuNhapRequestModel(
                maNCC=1,
                maND=3,
                chiTietNhap=[
                    ChiTietNhapModel(
                        maThuoc=1,
                        soLo="LOT-DIRECT-01",
                        ngaySanXuat=self.today - timedelta(days=1),
                        hanSuDung=self.today + timedelta(days=200),
                        soLuongNhap=2,
                        donGiaNhap=100000,
                    )
                ],
            )
            self.assertTrue(post_phieu_nhap(pn_req)["success"])

            hd_req = HoaDonRequestModel(
                maKH=1,
                maND=2,
                chiTietBan=[ChiTietBanModel(maThuoc=1, soLuongMua=5, donViBan="Viên")],
            )
            self.assertTrue(post_hoa_don(hd_req)["success"])

            with self.assertRaises(HTTPException) as exc_ctx:
                post_hoa_don(
                    HoaDonRequestModel(
                        maKH=1,
                        maND=2,
                        chiTietBan=[ChiTietBanModel(maThuoc=2, soLuongMua=1, donViBan="Viên")],
                    )
                )
            self.assertEqual(exc_ctx.exception.status_code, 400)

    def test_nhap_kho_tu_choi_ngay_san_xuat_tuong_lai_va_tra_ve_ngay_lo(self):
        initial_state = deepcopy(self.db.state)
        with patch.object(nhap_kho_service, "get_connection", self.db.connect):
            with self.assertRaises(ValueError) as ctx:
                nhap_kho_service.tao_phieu_nhap(
                    ma_ncc=1,
                    ma_nd=3,
                    chi_tiet_nhap=[
                        {
                            "maThuoc": 1,
                            "soLo": "LOT-FUTURE-NSX",
                            "ngaySanXuat": self.today + timedelta(days=2),
                            "hanSuDung": self.today + timedelta(days=180),
                            "soLuongNhap": 1,
                            "donViNhap": "Hộp",
                            "donGiaNhap": 100000,
                        }
                    ],
                )
            self.assertIn("tương lai", str(ctx.exception))
            self.assertEqual(self.db.rollback_count, 1)
            self.assertEqual(self.db.state, initial_state)

            nsx = self.today - timedelta(days=7)
            hsd = self.today + timedelta(days=365)
            res = nhap_kho_service.tao_phieu_nhap(
                ma_ncc=1,
                ma_nd=3,
                chi_tiet_nhap=[
                    {
                        "maThuoc": 1,
                        "soLo": "LOT-DATES-01",
                        "ngaySanXuat": nsx,
                        "hanSuDung": hsd,
                        "soLuongNhap": 1,
                        "donViNhap": "Hộp",
                        "donGiaNhap": 100000,
                    }
                ],
            )
            self.assertEqual(res["chiTietLo"][0]["ngaySanXuat"], nsx.isoformat())
            self.assertEqual(res["chiTietLo"][0]["hanSuDung"], hsd.isoformat())

    def test_xem_truoc_xuat_kho_fefo_va_endpoint_http(self):
        initial_state = deepcopy(self.db.state)
        with patch.object(ban_hang_service, "get_connection", self.db.connect):
            preview_ok = ban_hang_service.xem_truoc_xuat_kho_fefo(1, 50, "Viên")
            self.assertTrue(preview_ok["duTonKho"])
            self.assertEqual(preview_ok["soLuongThieu"], 0)
            self.assertEqual(
                [(x["soLo"], x["soLuongDuKien"]) for x in preview_ok["duKienLoXuat"]],
                [("LOT-PN-02", 30), ("LOT-PN-03", 20)],
            )
            self.assertEqual(self.db.commit_count, 0)
            self.assertEqual(self.db.state, initial_state)

            preview_short = ban_hang_service.xem_truoc_xuat_kho_fefo(1, 600, "Viên")
            self.assertFalse(preview_short["duTonKho"])
            self.assertEqual(preview_short["soLuongThieu"], 70)
            self.assertEqual(preview_short["tongKhaDung"], 530)

            st_ok, data_ok = asyncio.run(
                _call_asgi(
                    "GET",
                    "/api/hoa-don/du-kien-fefo",
                    query="maThuoc=1&soLuongMua=1&donViBan=H%E1%BB%99p",
                )
            )
            self.assertEqual(st_ok, 200)
            self.assertTrue(data_ok["success"])
            self.assertEqual(data_ok["data"]["soLuongCanXuat"], 100)
            self.assertTrue(data_ok["data"]["duTonKho"])

            st_err, data_err = asyncio.run(
                _call_asgi(
                    "GET",
                    "/api/hoa-don/du-kien-fefo",
                    query="maThuoc=99&soLuongMua=1",
                )
            )
            self.assertEqual(st_err, 400)
            self.assertIn("ngừng kinh doanh", data_err["detail"])

    def test_tu_choi_don_vi_khong_hop_le_va_danh_muc_ngung_hoat_dong(self):
        initial_state = deepcopy(self.db.state)
        valid_item = {
            "maThuoc": 1,
            "soLo": "LOT-VALID-01",
            "ngaySanXuat": self.today - timedelta(days=5),
            "hanSuDung": self.today + timedelta(days=180),
            "soLuongNhap": 1,
            "donViNhap": "Hộp",
            "donGiaNhap": 100000,
        }
        with patch.object(nhap_kho_service, "get_connection", self.db.connect), patch.object(
            ban_hang_service, "get_connection", self.db.connect
        ):
            with self.assertRaises(ValueError) as ctx_in_unit:
                nhap_kho_service.tao_phieu_nhap(
                    1, 3, [{**valid_item, "donViNhap": "Thùng"}]
                )
            self.assertIn("không hợp lệ", str(ctx_in_unit.exception))

            with self.assertRaises(ValueError) as ctx_out_unit:
                ban_hang_service.tao_hoa_don_fefo(
                    1, 2, [{"maThuoc": 1, "soLuongMua": 1, "donViBan": "Thùng"}]
                )
            self.assertIn("không hợp lệ", str(ctx_out_unit.exception))

            with self.assertRaises(ValueError):
                nhap_kho_service.tao_phieu_nhap(99, 3, [valid_item])
            with self.assertRaises(ValueError):
                nhap_kho_service.tao_phieu_nhap(1, 99, [valid_item])
            with self.assertRaises(ValueError):
                nhap_kho_service.tao_phieu_nhap(
                    1, 3, [{**valid_item, "maThuoc": 99, "soLo": "LOT-INACTIVE"}]
                )
            self.assertEqual(self.db.rollback_count, 5)
            self.assertEqual(self.db.state, initial_state)


if __name__ == "__main__":
    unittest.main()
