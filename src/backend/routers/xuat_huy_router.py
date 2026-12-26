from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Generator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from middlewares.auth_middleware import get_current_user, require_roles

router = APIRouter(prefix="/api/xuat-huy", tags=["Xuất kho / Xuất hủy & ChiTietXuatHuy"])

try:
    from config.database import db_session as _db_session  # type: ignore
except Exception:
    _db_session = None

try:
    from config.database import get_connection as _get_connection  # type: ignore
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


def _to_date(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and len(value) >= 10:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _resolve_next_status(new_ton: int, hsd_value: Any, current_status: Any) -> str:
    """Giữ nguyên trạng thái ConHan nếu lô vẫn còn tồn và chưa hết hạn."""
    if new_ton == 0:
        return "DaHuy"
    hsd = _to_date(hsd_value)
    if current_status == "HetHan" or (hsd is not None and hsd < date.today()):
        return "HetHan"
    return "ConHan"


def _aggregate_chi_tiet(items: List["ChiTietXuatHuyItem"]) -> List[dict]:
    """Gộp các dòng trùng MaLo để tránh vi phạm khóa chính (MaPhieuHuy, MaLo)."""
    merged: dict[int, dict[str, Any]] = {}
    for item in items:
        if item.MaLo not in merged:
            merged[item.MaLo] = {
                "MaLo": int(item.MaLo),
                "SoLuongHuy": int(item.SoLuongHuy),
                "DonGiaNhap": float(item.DonGiaNhap),
            }
        else:
            prev = merged[item.MaLo]
            total_qty = prev["SoLuongHuy"] + int(item.SoLuongHuy)
            total_val = (
                prev["SoLuongHuy"] * prev["DonGiaNhap"]
                + int(item.SoLuongHuy) * float(item.DonGiaNhap)
            )
            prev["SoLuongHuy"] = total_qty
            prev["DonGiaNhap"] = round(total_val / total_qty, 2)
    return list(merged.values())


def _validate_date_range(
    tu_ngay: Optional[str],
    den_ngay: Optional[str],
) -> tuple[Optional[str], Optional[str]]:
    """Kiểm tra định dạng YYYY-MM-DD và đảm bảo tu_ngay <= den_ngay."""
    tu_date: Optional[date] = None
    den_date: Optional[date] = None

    if tu_ngay and tu_ngay.strip():
        raw_tu = tu_ngay.strip()[:10]
        try:
            tu_date = date.fromisoformat(raw_tu)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ngày bắt đầu (tu_ngay) không đúng định dạng YYYY-MM-DD.",
            )

    if den_ngay and den_ngay.strip():
        raw_den = den_ngay.strip()[:10]
        try:
            den_date = date.fromisoformat(raw_den)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ngày kết thúc (den_ngay) không đúng định dạng YYYY-MM-DD.",
            )

    if tu_date and den_date and tu_date > den_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Khoảng ngày không hợp lệ: tu_ngay không được lớn hơn den_ngay.",
        )

    return (
        tu_date.isoformat() if tu_date else None,
        den_date.isoformat() if den_date else None,
    )


def _fetch_rows(sql_sa: str, params_sa: Optional[dict[str, Any]] = None, params_odbc: tuple[Any, ...] = ()) -> List[dict]:
    """Thực thi câu SELECT tương thích cả SQLAlchemy Session và pyodbc connection."""
    with _open_session() as db:
        if _is_sqlalchemy_session(db):
            from sqlalchemy import text

            return [dict(r._mapping) for r in db.execute(text(sql_sa), params_sa or {}).fetchall()]
        cur = db.cursor()
        sql_odbc = sql_sa
        if params_sa:
            for key in params_sa:
                sql_odbc = sql_odbc.replace(f":{key}", "?")
        cur.execute(sql_odbc, params_odbc)
        return _rows_to_dicts_cursor(cur)


class ChiTietXuatHuyItem(BaseModel):
    MaLo: int = Field(..., gt=0)
    SoLuongHuy: int = Field(..., gt=0)
    DonGiaNhap: float = Field(..., ge=0)


class TaoPhieuXuatHuyReq(BaseModel):
    MaND: Optional[int] = Field(default=None, gt=0)
    LyDoHuy: str = Field(..., min_length=1, max_length=255)
    ChiTiet: List[ChiTietXuatHuyItem]


@router.get("/lo-can-huy")
def lay_danh_sach_lo_can_huy(current_user=Depends(get_current_user)):
    """Lấy các lô còn tồn đã hết hạn hoặc đang ở trạng thái HetHan."""
    sql = """
        SELECT l.MaLo, l.SoLo, t.TenThuoc, t.DonViBanLe,
               l.HanSuDung, l.SoLuongTon, l.GiaNhapCoBan, l.TrangThai
        FROM LoThuoc l
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE l.SoLuongTon > 0
          AND (l.TrangThai = N'HetHan' OR l.HanSuDung < CAST(GETDATE() AS DATE))
        ORDER BY l.HanSuDung ASC, l.MaLo ASC
    """
    return {"items": _fetch_rows(sql)}


@router.get("/lo-co-the-xuat")
def lay_danh_sach_lo_co_the_xuat(current_user=Depends(get_current_user)):
    """Lấy tất cả các lô còn tồn kho để lập phiếu xuất kho / xuất hủy."""
    sql = """
        SELECT l.MaLo, l.SoLo, l.MaThuoc, t.TenThuoc, t.DonViBanLe,
               l.HanSuDung, l.SoLuongTon, l.GiaNhapCoBan, l.TrangThai,
               DATEDIFF(day, CAST(GETDATE() AS DATE), l.HanSuDung) AS SoNgayConLai
        FROM LoThuoc l
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE l.SoLuongTon > 0
          AND l.TrangThai <> N'DaHuy'
        ORDER BY
            CASE WHEN l.TrangThai = N'HetHan' OR l.HanSuDung < CAST(GETDATE() AS DATE) THEN 0 ELSE 1 END,
            l.HanSuDung ASC,
            l.MaLo ASC
    """
    return {"items": _fetch_rows(sql)}


@router.post("/khoa-lo-het-han")
def khoa_lo_het_han(current_user=Depends(require_roles(["QuanLy", "ThuKho"]))):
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
def danh_sach_phieu_xuat_huy(
    limit: int = Query(default=100, ge=1, le=500),
    tu_ngay: Optional[str] = Query(default=None),
    den_ngay: Optional[str] = Query(default=None),
    tu_khoa: Optional[str] = Query(default=None),
    current_user=Depends(get_current_user),
):
    """Lấy danh sách PhieuXuatHuy kèm tổng số dòng chi tiết, hỗ trợ lọc theo ngày/từ khóa."""
    tu_iso, den_iso = _validate_date_range(tu_ngay, den_ngay)
    where_clauses: list[str] = []
    params_sa: dict[str, Any] = {"limit": int(limit)}
    params_odbc: list[Any] = [int(limit)]

    if tu_iso:
        where_clauses.append("CAST(p.NgayHuy AS DATE) >= :tu_ngay")
        params_sa["tu_ngay"] = tu_iso
        params_odbc.append(tu_iso)
    if den_iso:
        where_clauses.append("CAST(p.NgayHuy AS DATE) <= :den_ngay")
        params_sa["den_ngay"] = den_iso
        params_odbc.append(den_iso)
    if tu_khoa and tu_khoa.strip():
        kw = f"%{tu_khoa.strip()}%"
        where_clauses.append(
            "(CAST(p.MaPhieuHuy AS VARCHAR(20)) LIKE :kw OR p.LyDoHuy LIKE :kw OR nd.HoTen LIKE :kw)"
        )
        params_sa["kw"] = kw
        params_odbc.extend([kw, kw, kw])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    sql = f"""
        SELECT TOP (:limit)
               p.MaPhieuHuy, p.NgayHuy, p.MaND, nd.HoTen AS TenNguoiLap,
               p.LyDoHuy, p.TongGiaTriHuy,
               COUNT(ct.MaLo) AS SoLoHuy
        FROM PhieuXuatHuy p
        JOIN NguoiDung nd ON p.MaND = nd.MaND
        LEFT JOIN ChiTietXuatHuy ct ON p.MaPhieuHuy = ct.MaPhieuHuy
        {where_sql}
        GROUP BY p.MaPhieuHuy, p.NgayHuy, p.MaND, nd.HoTen, p.LyDoHuy, p.TongGiaTriHuy
        ORDER BY p.NgayHuy DESC, p.MaPhieuHuy DESC
    """
    return {"items": _fetch_rows(sql, params_sa=params_sa, params_odbc=tuple(params_odbc))}


@router.get("/{ma_phieu_huy}/chi-tiet")
def lay_chi_tiet_xuat_huy(
    ma_phieu_huy: int,
    current_user=Depends(get_current_user),
):
    """Lấy chi tiết các lô trong 1 phiếu xuất hủy (ChiTietXuatHuy)."""
    if ma_phieu_huy <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã phiếu xuất hủy phải lớn hơn 0.",
        )

    header_sql = """
        SELECT p.MaPhieuHuy, p.NgayHuy, p.MaND, nd.HoTen AS TenNguoiLap,
               p.LyDoHuy, p.TongGiaTriHuy
        FROM PhieuXuatHuy p
        JOIN NguoiDung nd ON p.MaND = nd.MaND
        WHERE p.MaPhieuHuy = :ma_phieu_huy
    """
    headers = _fetch_rows(
        header_sql,
        params_sa={"ma_phieu_huy": int(ma_phieu_huy)},
        params_odbc=(int(ma_phieu_huy),),
    )
    if not headers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy phiếu xuất hủy #{ma_phieu_huy}.",
        )

    sql = """
        SELECT ct.MaPhieuHuy, ct.MaLo, l.SoLo, t.TenThuoc, t.DonViBanLe,
               ct.SoLuongHuy, ct.DonGiaNhap,
               (ct.SoLuongHuy * ct.DonGiaNhap) AS ThanhTien
        FROM ChiTietXuatHuy ct
        JOIN LoThuoc l ON ct.MaLo = l.MaLo
        JOIN Thuoc t ON l.MaThuoc = t.MaThuoc
        WHERE ct.MaPhieuHuy = :ma_phieu_huy
    """
    items = _fetch_rows(
        sql,
        params_sa={"ma_phieu_huy": int(ma_phieu_huy)},
        params_odbc=(int(ma_phieu_huy),),
    )
    return {"header": headers[0], "items": items}


@router.post("/", status_code=status.HTTP_201_CREATED)
def tao_phieu_xuat_huy(
    req: TaoPhieuXuatHuyReq,
    current_user=Depends(require_roles(["QuanLy", "ThuKho"])),
):
    """Tạo PhieuXuatHuy + ChiTietXuatHuy, trừ tồn LoThuoc trong 1 transaction."""
    ly_do = (req.LyDoHuy or "").strip()
    if not ly_do:
        raise HTTPException(status_code=400, detail="Lý do xuất hủy không được để trống.")
    if not req.ChiTiet:
        raise HTTPException(status_code=400, detail="Cần ít nhất 1 lô trong ChiTietXuatHuy.")

    ma_nd = current_user.get("MaND") or req.MaND
    if not ma_nd:
        raise HTTPException(status_code=401, detail="Không xác định được người lập phiếu.")

    chi_tiet_gop = _aggregate_chi_tiet(req.ChiTiet)
    tong_gia_tri = round(
        sum(item["SoLuongHuy"] * item["DonGiaNhap"] for item in chi_tiet_gop), 2
    )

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
                    {"ma_nd": int(ma_nd), "ly_do": ly_do, "tong": tong_gia_tri},
                ).fetchone()
                ma_phieu_huy = int(row_phieu[0])

                for item in chi_tiet_gop:
                    lo = db.execute(
                        text("""
                            SELECT SoLuongTon, HanSuDung, TrangThai
                            FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                            WHERE MaLo = :ma_lo
                        """),
                        {"ma_lo": item["MaLo"]},
                    ).fetchone()
                    if not lo:
                        raise HTTPException(status_code=404, detail=f"Không tìm thấy MaLo={item['MaLo']}")
                    ton_hien_tai = int(lo[0])
                    if ton_hien_tai < item["SoLuongHuy"]:
                        raise HTTPException(
                            status_code=400,
                            detail=f"MaLo={item['MaLo']} chỉ còn tồn {ton_hien_tai}, không đủ xuất hủy {item['SoLuongHuy']}",
                        )

                    db.execute(
                        text("""
                            INSERT INTO ChiTietXuatHuy (MaPhieuHuy, MaLo, SoLuongHuy, DonGiaNhap)
                            VALUES (:ma_phieu, :ma_lo, :sl, :don_gia)
                        """),
                        {
                            "ma_phieu": ma_phieu_huy,
                            "ma_lo": item["MaLo"],
                            "sl": item["SoLuongHuy"],
                            "don_gia": item["DonGiaNhap"],
                        },
                    )

                    new_ton = ton_hien_tai - item["SoLuongHuy"]
                    new_status = _resolve_next_status(new_ton, lo[1], lo[2])
                    db.execute(
                        text("""
                            UPDATE LoThuoc
                            SET SoLuongTon = :ton, TrangThai = :status
                            WHERE MaLo = :ma_lo
                        """),
                        {"ton": new_ton, "status": new_status, "ma_lo": item["MaLo"]},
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
                    (int(ma_nd), ly_do, tong_gia_tri),
                )
                ma_phieu_huy = int(cur.fetchone()[0])

                for item in chi_tiet_gop:
                    cur.execute(
                        """
                        SELECT SoLuongTon, HanSuDung, TrangThai
                        FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                        WHERE MaLo = ?
                        """,
                        (item["MaLo"],),
                    )
                    lo = cur.fetchone()
                    if not lo:
                        raise HTTPException(status_code=404, detail=f"Không tìm thấy MaLo={item['MaLo']}")
                    ton_hien_tai = int(lo[0])
                    if ton_hien_tai < item["SoLuongHuy"]:
                        raise HTTPException(
                            status_code=400,
                            detail=f"MaLo={item['MaLo']} chỉ còn tồn {ton_hien_tai}, không đủ xuất hủy {item['SoLuongHuy']}",
                        )

                    cur.execute(
                        """
                            INSERT INTO ChiTietXuatHuy (MaPhieuHuy, MaLo, SoLuongHuy, DonGiaNhap)
                            VALUES (?, ?, ?, ?)
                        """,
                        (ma_phieu_huy, item["MaLo"], item["SoLuongHuy"], item["DonGiaNhap"]),
                    )

                    new_ton = ton_hien_tai - item["SoLuongHuy"]
                    new_status = _resolve_next_status(new_ton, lo[1], lo[2])
                    cur.execute(
                        """
                            UPDATE LoThuoc
                            SET SoLuongTon = ?, TrangThai = ?
                            WHERE MaLo = ?
                        """,
                        (new_ton, new_status, item["MaLo"]),
                    )

                db.commit()

            return {
                "MaPhieuHuy": ma_phieu_huy,
                "MaND": int(ma_nd),
                "TongGiaTriHuy": tong_gia_tri,
                "SoLoHuy": len(chi_tiet_gop),
                "message": "Đã lập phiếu xuất hủy và cập nhật tồn kho thành công.",
            }
        except HTTPException:
            db.rollback()
            raise
        except Exception as ex:
            db.rollback()
            raise HTTPException(status_code=500, detail=str(ex))