from contextlib import contextmanager
from typing import Any, Generator, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/xuat-huy", tags=["S0-09 Xuất hủy & ChiTietXuatHuy"])

try:
    from config.database import db_session as _db_session  # type: ignore
except Exception:
    _db_session = None

try:
    from backend.dal.db import get_connection as _get_connection  # type: ignore
except Exception:
    _get_connection = None


@contextmanager
def _open_session() -> Generator[Any, None, None]:
    """Hỗ trợ cả SQLAlchemy Session/generator lẫn pyodbc connection."""
    if _db_session is not None:
        if callable(_db_session):
            obj = _db_session()
            if hasattr(obj, "__enter__"):
                with obj as sess:
                    yield sess
                return
            if hasattr(obj, "__next__"):
                sess = next(obj)
                try:
                    yield sess
                finally:
                    obj.close()
                return
            yield obj
            return
        if hasattr(_db_session, "execute"):
            yield _db_session
            return

    if _get_connection is not None:
        conn = _get_connection()
        try:
            yield conn
        finally:
            conn.close()
        return

    raise RuntimeError("Không tìm thấy db_session hoặc get_connection để kết nối DB.")


def _is_sqlalchemy_session(db: Any) -> bool:
    return hasattr(db, "commit") and hasattr(db, "rollback") and not hasattr(db, "cursor")


def _rows_to_dicts_cursor(cur: Any) -> List[dict]:
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


class ChiTietXuatHuyItem(BaseModel):
    MaLo: int
    SoLuongHuy: int = Field(..., gt=0)
    DonGiaNhap: float = Field(..., ge=0)


class TaoPhieuXuatHuyReq(BaseModel):
    MaND: int
    LyDoHuy: str
    ChiTiet: List[ChiTietXuatHuyItem]


@router.get("/lo-can-huy")
def lay_danh_sach_lo_can_huy():
    """Lấy các lô còn tồn đã hết hạn hoặc đang ở trạng thái HetHan."""
    sql = """
        SELECT l.MaLo, l.SoLo, t.TenThuoc, t.DonViBanLe,
               l.HanSuDung, l.SoLuongTon, l.GiaNhapCoBan, l.TrangThai
        FROM LoThuoc l
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE l.SoLuongTon > 0
          AND (l.TrangThai = N'HetHan' OR l.HanSuDung < CAST(GETDATE() AS DATE))
        ORDER BY l.HanSuDung ASC
    """
    with _open_session() as db:
        if _is_sqlalchemy_session(db):
            from sqlalchemy import text

            rows = [dict(r._mapping) for r in db.execute(text(sql)).fetchall()]
            return {"items": rows}
        cur = db.cursor()
        cur.execute(sql)
        return {"items": _rows_to_dicts_cursor(cur)}


@router.post("/khoa-lo-het-han")
def khoa_lo_het_han():
    """Chuyển trạng thái lô quá hạn từ ConHan -> HetHan để chặn bán ở FEFO."""
    sql = """
        UPDATE LoThuoc
        SET TrangThai = N'HetHan'
        WHERE HanSuDung < CAST(GETDATE() AS DATE)
          AND SoLuongTon > 0
          AND TrangThai = N'ConHan'
    """
    with _open_session() as db:
        if _is_sqlalchemy_session(db):
            from sqlalchemy import text

            res = db.execute(text(sql))
            db.commit()
            so_lo = res.rowcount or 0
            return {"message": f"Đã khóa {so_lo} lô thuốc hết hạn.", "so_lo_khoa": so_lo}
        cur = db.cursor()
        cur.execute(sql)
        so_lo = cur.rowcount
        db.commit()
        return {"message": f"Đã khóa {so_lo} lô thuốc hết hạn.", "so_lo_khoa": so_lo}


@router.get("/")
def danh_sach_phieu_xuat_huy():
    """Lấy danh sách PhieuXuatHuy kèm tổng số dòng chi tiết."""
    sql = """
        SELECT p.MaPhieuHuy, p.NgayHuy, p.MaND, nd.HoTen AS TenNguoiLap,
               p.LyDoHuy, p.TongGiaTriHuy,
               COUNT(ct.MaLo) AS SoLoHuy
        FROM PhieuXuatHuy p
        JOIN NguoiDung nd ON p.MaND = nd.MaND
        LEFT JOIN ChiTietXuatHuy ct ON p.MaPhieuHuy = ct.MaPhieuHuy
        GROUP BY p.MaPhieuHuy, p.NgayHuy, p.MaND, nd.HoTen, p.LyDoHuy, p.TongGiaTriHuy
        ORDER BY p.NgayHuy DESC
    """
    with _open_session() as db:
        if _is_sqlalchemy_session(db):
            from sqlalchemy import text

            rows = [dict(r._mapping) for r in db.execute(text(sql)).fetchall()]
            return {"items": rows}
        cur = db.cursor()
        cur.execute(sql)
        return {"items": _rows_to_dicts_cursor(cur)}


@router.get("/{ma_phieu_huy}/chi-tiet")
def lay_chi_tiet_xuat_huy(ma_phieu_huy: int):
    """Lấy chi tiết các lô trong 1 phiếu xuất hủy (ChiTietXuatHuy)."""
    sql = """
        SELECT ct.MaPhieuHuy, ct.MaLo, l.SoLo, t.TenThuoc, t.DonViBanLe,
               ct.SoLuongHuy, ct.DonGiaNhap,
               (ct.SoLuongHuy * ct.DonGiaNhap) AS ThanhTien
        FROM ChiTietXuatHuy ct
        JOIN LoThuoc l ON ct.MaLo = l.MaLo
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE ct.MaPhieuHuy = :ma_phieu_huy
    """
    with _open_session() as db:
        if _is_sqlalchemy_session(db):
            from sqlalchemy import text

            rows = [
                dict(r._mapping)
                for r in db.execute(text(sql), {"ma_phieu_huy": ma_phieu_huy}).fetchall()
            ]
            return {"items": rows}
        cur = db.cursor()
        cur.execute(sql.replace(":ma_phieu_huy", "?"), (ma_phieu_huy,))
        return {"items": _rows_to_dicts_cursor(cur)}


@router.post("/")
def tao_phieu_xuat_huy(req: TaoPhieuXuatHuyReq):
    """Tạo PhieuXuatHuy + ChiTietXuatHuy, trừ tồn LoThuoc trong 1 transaction."""
    if not req.ChiTiet:
        raise HTTPException(status_code=400, detail="Cần ít nhất 1 lô trong ChiTietXuatHuy.")

    tong_gia_tri = sum(item.SoLuongHuy * item.DonGiaNhap for item in req.ChiTiet)

    with _open_session() as db:
        try:
            if _is_sqlalchemy_session(db):
                from sqlalchemy import text

                row_phieu = db.execute(
                    text("""
                        INSERT INTO PhieuXuatHuy (MaND, LyDoHuy, TongGiaTriHuy)
                        OUTPUT INSERTED.MaPhieuHuy
                        VALUES (:ma_nd, :ly_do, :tong)
                    """),
                    {"ma_nd": req.MaND, "ly_do": req.LyDoHuy, "tong": tong_gia_tri},
                ).fetchone()
                ma_phieu_huy = row_phieu[0]

                for item in req.ChiTiet:
                    lo = db.execute(
                        text("SELECT SoLuongTon FROM LoThuoc WHERE MaLo = :ma_lo"),
                        {"ma_lo": item.MaLo},
                    ).fetchone()
                    if not lo:
                        raise HTTPException(status_code=404, detail=f"Không tìm thấy MaLo={item.MaLo}")
                    if lo[0] < item.SoLuongHuy:
                        raise HTTPException(
                            status_code=400,
                            detail=f"MaLo={item.MaLo} chỉ còn tồn {lo[0]}, không đủ hủy {item.SoLuongHuy}",
                        )

                    db.execute(
                        text("""
                            INSERT INTO ChiTietXuatHuy (MaPhieuHuy, MaLo, SoLuongHuy, DonGiaNhap)
                            VALUES (:ma_phieu, :ma_lo, :sl, :don_gia)
                        """),
                        {
                            "ma_phieu": ma_phieu_huy,
                            "ma_lo": item.MaLo,
                            "sl": item.SoLuongHuy,
                            "don_gia": item.DonGiaNhap,
                        },
                    )

                    new_ton = lo[0] - item.SoLuongHuy
                    new_status = "DaHuy" if new_ton == 0 else "HetHan"
                    db.execute(
                        text("""
                            UPDATE LoThuoc
                            SET SoLuongTon = :ton, TrangThai = :status
                            WHERE MaLo = :ma_lo
                        """),
                        {"ton": new_ton, "status": new_status, "ma_lo": item.MaLo},
                    )

                db.commit()
            else:
                cur = db.cursor()
                cur.execute(
                    """
                        INSERT INTO PhieuXuatHuy (MaND, LyDoHuy, TongGiaTriHuy)
                        OUTPUT INSERTED.MaPhieuHuy
                        VALUES (?, ?, ?)
                    """,
                    (req.MaND, req.LyDoHuy, tong_gia_tri),
                )
                ma_phieu_huy = cur.fetchone()[0]

                for item in req.ChiTiet:
                    cur.execute("SELECT SoLuongTon FROM LoThuoc WHERE MaLo = ?", (item.MaLo,))
                    lo = cur.fetchone()
                    if not lo:
                        raise HTTPException(status_code=404, detail=f"Không tìm thấy MaLo={item.MaLo}")
                    if lo[0] < item.SoLuongHuy:
                        raise HTTPException(
                            status_code=400,
                            detail=f"MaLo={item.MaLo} chỉ còn tồn {lo[0]}, không đủ hủy {item.SoLuongHuy}",
                        )

                    cur.execute(
                        """
                            INSERT INTO ChiTietXuatHuy (MaPhieuHuy, MaLo, SoLuongHuy, DonGiaNhap)
                            VALUES (?, ?, ?, ?)
                        """,
                        (ma_phieu_huy, item.MaLo, item.SoLuongHuy, item.DonGiaNhap),
                    )

                    new_ton = lo[0] - item.SoLuongHuy
                    new_status = "DaHuy" if new_ton == 0 else "HetHan"
                    cur.execute(
                        """
                            UPDATE LoThuoc
                            SET SoLuongTon = ?, TrangThai = ?
                            WHERE MaLo = ?
                        """,
                        (new_ton, new_status, item.MaLo),
                    )

                db.commit()

            return {
                "MaPhieuHuy": ma_phieu_huy,
                "TongGiaTriHuy": tong_gia_tri,
                "message": "Đã lập phiếu và lưu ChiTietXuatHuy thành công.",
            }
        except HTTPException:
            db.rollback()
            raise
        except Exception as ex:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(ex))