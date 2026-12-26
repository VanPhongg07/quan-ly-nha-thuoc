from contextlib import contextmanager
from datetime import date, timedelta
import importlib
import os
import sys
import types
import unittest
from unittest.mock import patch

from fastapi import HTTPException

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src", "backend"))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


class _FakeCursor:
    def __init__(self, handler):
        self._handler = handler
        self._rows = []
        self.description = []
        self.rowcount = 0

    def execute(self, sql, params=()):
        result = self._handler(sql, params)
        if isinstance(result, tuple) and len(result) == 2:
            self.description, self._rows = result
        elif isinstance(result, list):
            self._rows = result
        else:
            self._rows = []

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)


class _FakeConn:
    def __init__(self, handler):
        self._cursor = _FakeCursor(handler)
        self.committed = False
        self.rolled_back = False

    def cursor(self):
        return self._cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


def _build_stub_modules():
    fake_db = types.ModuleType("config.database")

    @contextmanager
    def _dummy_session():
        raise RuntimeError("Should be patched in tests")
        yield  # pragma: no cover

    fake_db.db_session = _dummy_session
    fake_db.get_connection = lambda: (_ for _ in ()).throw(RuntimeError("Should be patched in tests"))

    fake_config_pkg = types.ModuleType("config")
    fake_config_pkg.database = fake_db

    fake_auth = types.ModuleType("middlewares.auth_middleware")
    fake_auth.get_current_user = lambda: {"MaND": 1, "VaiTro": "QuanLy", "HoTen": "Test Admin"}
    fake_auth.require_roles = lambda roles: (lambda: {"MaND": 1, "VaiTro": roles[0], "HoTen": "Test Admin"})

    fake_mw_pkg = types.ModuleType("middlewares")
    fake_mw_pkg.auth_middleware = fake_auth

    return {
        "config": fake_config_pkg,
        "config.database": fake_db,
        "middlewares": fake_mw_pkg,
        "middlewares.auth_middleware": fake_auth,
    }


class TestPharmacyPatches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._sys_modules_patcher = patch.dict(sys.modules, _build_stub_modules())
        cls._sys_modules_patcher.start()
        for mod_name in (
            "routers.xuat_huy_router",
            "dal.canh_bao_dal",
            "services.canh_bao_service",
            "dal.ban_hang_dal",
            "services.ban_hang_service",
        ):
            if mod_name in sys.modules:
                importlib.reload(sys.modules[mod_name])
        cls.xuat_huy = importlib.import_module("routers.xuat_huy_router")
        cls.canh_bao_service = importlib.import_module("services.canh_bao_service")
        cls.ban_hang_dal = importlib.import_module("dal.ban_hang_dal")
        cls.ban_hang_service = importlib.import_module("services.ban_hang_service")

    @classmethod
    def tearDownClass(cls):
        cls._sys_modules_patcher.stop()

    # --- Xuất hủy tests ---
    def test_resolve_next_status(self):
        future = (date.today() + timedelta(days=30)).isoformat()
        past = (date.today() - timedelta(days=2)).isoformat()
        self.assertEqual(self.xuat_huy._resolve_next_status(0, future, "ConHan"), "DaHuy")
        self.assertEqual(self.xuat_huy._resolve_next_status(5, past, "ConHan"), "HetHan")
        self.assertEqual(self.xuat_huy._resolve_next_status(5, future, "HetHan"), "HetHan")
        self.assertEqual(self.xuat_huy._resolve_next_status(5, future, "ConHan"), "ConHan")

    def test_aggregate_chi_tiet_merges_duplicate_lots_weighted_price(self):
        item_cls = self.xuat_huy.ChiTietXuatHuyItem
        merged = self.xuat_huy._aggregate_chi_tiet(
            [
                item_cls(MaLo=1, SoLuongHuy=2, DonGiaNhap=10000),
                item_cls(MaLo=1, SoLuongHuy=3, DonGiaNhap=20000),
                item_cls(MaLo=2, SoLuongHuy=1, DonGiaNhap=5000),
            ]
        )
        self.assertEqual(len(merged), 2)
        by_lot = {r["MaLo"]: r for r in merged}
        self.assertEqual(by_lot[1]["SoLuongHuy"], 5)
        self.assertEqual(by_lot[1]["DonGiaNhap"], 16000.0)
        self.assertEqual(by_lot[2]["SoLuongHuy"], 1)

    def test_xuat_huy_date_range_validation(self):
        self.assertEqual(
            self.xuat_huy._validate_date_range("2026-12-01", "2026-12-26"),
            ("2026-12-01", "2026-12-26"),
        )
        with self.assertRaises(HTTPException) as ctx:
            self.xuat_huy._validate_date_range("2026-12-30", "2026-12-01")
        self.assertEqual(ctx.exception.status_code, 400)

        with self.assertRaises(HTTPException) as ctx_bad:
            self.xuat_huy._validate_date_range("invalid-date", None)
        self.assertEqual(ctx_bad.exception.status_code, 400)

    def test_lay_chi_tiet_xuat_huy_returns_404_when_missing(self):
        fake_conn = _FakeConn(lambda sql, params: [])

        @contextmanager
        def fake_open():
            yield fake_conn

        with patch.object(self.xuat_huy, "_open_session", fake_open):
            with self.assertRaises(HTTPException) as ctx:
                self.xuat_huy.lay_chi_tiet_xuat_huy(ma_phieu_huy=999, current_user={"MaND": 1})
            self.assertEqual(ctx.exception.status_code, 404)

    # --- Cảnh báo tồn kho tests ---
    def test_classify_stock_level_and_summary(self):
        self.assertEqual(self.canh_bao_service.classify_stock_level(0, 10), "het_hang")
        self.assertEqual(self.canh_bao_service.classify_stock_level(5, 10), "ton_thap")
        self.assertEqual(self.canh_bao_service.classify_stock_level(10, 10), "ton_thap")
        self.assertEqual(self.canh_bao_service.classify_stock_level(25, 10), "on_dinh")

        sample = [
            {"MaThuoc": 1, "TonKhaDung": 0, "TonHetHan": 5, "TonToiThieu": 10, "CanhBaoTonThap": True},
            {"MaThuoc": 2, "TonKhaDung": 4, "TonHetHan": 0, "TonToiThieu": 10, "CanhBaoTonThap": True},
            {"MaThuoc": 3, "TonKhaDung": 30, "TonHetHan": 2, "TonToiThieu": 10, "CanhBaoTonThap": False},
        ]
        with patch.object(self.canh_bao_service, "lay_tong_quan_ton_kho", return_value=sample):
            report = self.canh_bao_service.lay_bao_cao_ton_kho()
        self.assertEqual(report["summary"]["tong_mat_hang"], 3)
        self.assertEqual(report["summary"]["tong_ton_kha_dung"], 34)
        self.assertEqual(report["summary"]["tong_ton_het_han"], 7)
        self.assertEqual(report["summary"]["so_mat_hang_het_hang"], 1)
        self.assertEqual(report["summary"]["so_mat_hang_ton_thap"], 2)
        self.assertEqual(report["summary"]["so_mat_hang_on_dinh"], 1)

    def test_lay_danh_sach_lo_ton_kho_validates_trang_thai(self):
        with self.assertRaises(ValueError):
            self.canh_bao_service.lay_danh_sach_lo_ton_kho(trang_thai="SaiTrangThai")

        with patch.object(self.canh_bao_service, "lay_chi_tiet_ton_theo_lo", return_value=[{"MaLo": 1}]) as mock_dal:
            rows = self.canh_bao_service.lay_danh_sach_lo_ton_kho(ma_thuoc=3, trang_thai="ConHan")
        self.assertEqual(rows, [{"MaLo": 1}])
        mock_dal.assert_called_once_with(ma_thuoc=3, trang_thai="ConHan")

    # --- Đồng bộ schema & FEFO tests ---
    def test_normalize_items_supports_Items_alias_and_rejects_negative_price(self):
        items, ma_kh, don_bs, ghi_chu = self.ban_hang_service._normalize_items(
            {
                "MaKH": 7,
                "ThongTinDonBacSi": "  BS. Lan  ",
                "GhiChu": "Tư vấn",
                "Items": [{"MaThuoc": 1, "SoLuong": 3, "DonGiaBan": 0}],
            }
        )
        self.assertEqual(ma_kh, 7)
        self.assertEqual(don_bs, "BS. Lan")
        self.assertEqual(ghi_chu, "Tư vấn")
        self.assertEqual(items[0]["DonGiaBan"], 0.0)

        with self.assertRaises(HTTPException) as ctx:
            self.ban_hang_service._normalize_items({"items": [{"MaThuoc": 1, "SoLuong": 1, "DonGiaBan": -100}]})
        self.assertEqual(ctx.exception.status_code, 400)

    def test_check_allergy_warning_matches_active_ingredient_or_name(self):
        kh = {"HoTen": "Trần Minh", "GhiChuYTe": "Dị ứng Paracetamol và Penicillin"}
        msg = self.ban_hang_service._check_allergy_warning(kh, "Hapacol 500", "Paracetamol")
        self.assertIsNotNone(msg)
        self.assertIn("Trần Minh", msg)
        self.assertIsNone(self.ban_hang_service._check_allergy_warning(kh, "Vitamin C", "Acid Ascorbic"))

    def test_ban_hang_dal_enforces_rx_and_splits_across_fefo_lots(self):
        queries = []

        def handler(sql, params):
            queries.append((sql, params))
            if "FROM Thuoc WHERE MaThuoc = ?" in sql:
                if params[0] == 9:
                    return [("Amoxicillin 500mg", 5000.0, "Viên", 1)]
                return [("Paracetamol 500mg", 2000.0, "Viên", 0)]
            if "FROM LoThuoc WITH (UPDLOCK, ROWLOCK)" in sql:
                return [
                    (11, "LO-A", date.today() + timedelta(days=10), 2),
                    (12, "LO-B", date.today() + timedelta(days=60), 5),
                ]
            if "INSERT INTO HoaDon" in sql:
                return [(101,)]
            return []

        conn_holder = []

        @contextmanager
        def fake_db_session():
            conn = _FakeConn(handler)
            conn_holder.append(conn)
            yield conn

        with patch.object(self.ban_hang_dal, "db_session", fake_db_session):
            with self.assertRaises(ValueError) as ctx:
                self.ban_hang_dal.tao_hoa_don_fefo(1, [{"MaThuoc": 9, "SoLuongBan": 1}])
            self.assertIn("kê đơn", str(ctx.exception))
            self.assertTrue(conn_holder[-1].rolled_back)

            res = self.ban_hang_dal.tao_hoa_don_fefo(
                1,
                [{"MaThuoc": 1, "SoLuongBan": 2}, {"MaThuoc": 1, "SoLuongBan": 2}],
            )
            self.assertEqual(res["MaHD"], 101)
            self.assertEqual(res["TongTien"], 8000.0)
            self.assertEqual(len(res["chi_tiet"]), 2)
            self.assertEqual(res["chi_tiet"][0]["SoLo"], "LO-A")
            self.assertEqual(res["chi_tiet"][0]["SoLuongBan"], 2)
            self.assertEqual(res["chi_tiet"][1]["SoLo"], "LO-B")
            self.assertEqual(res["chi_tiet"][1]["SoLuongBan"], 2)
            self.assertTrue(conn_holder[-1].committed)


if __name__ == "__main__":
    unittest.main()
