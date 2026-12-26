from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from deps.auth_roles import require_roles
from routers.bao_cao_ai import get_db_connection

router = APIRouter(prefix="/api/ban-hang", tags=["Bán hàng FEFO"])


class FefoItemInput(BaseModel):
    ma_thuoc: int = Field(..., gt=0)
    so_luong: int = Field(..., gt=0)
    giam_gia_dong: float = Field(default=0, ge=0)


class FefoCheckoutRequest(BaseModel):
    ma_khach_hang: Optional[int] = Field(default=None, gt=0)
    thong_tin_don_bac_si: Optional[str] = None
    ghi_chu: Optional[str] = None
    items: List[FefoItemInput] = Field(..., min_length=1)


@router.post("/fefo")
def checkout_fefo(
    payload: FefoCheckoutRequest,
    user: Dict[str, Any] = Depends(require_roles("admin", "staff")),
) -> Dict[str, Any]:
    conn = None
    try:
        conn = get_db_connection()
        conn.autocommit = False
        cursor = conn.cursor()

        ma_nd_raw = user.get("ma_nd") or user.get("MaND") or user.get("user_id")
        if ma_nd_raw is None:
            cursor.execute(
                "SELECT TOP 1 MaND FROM NguoiDung WHERE TenDangNhap = ?",
                (str(user.get("username") or ""),),
            )
            nd_row = cursor.fetchone()
            if not nd_row:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Không xác định được người dùng lập hóa đơn.",
                )
            ma_nd_raw = nd_row[0]
        ma_nd = int(ma_nd_raw)

        ngay_lap = datetime.now()
        tong_tien = 0.0
        deductions: List[Dict[str, Any]] = []
        merged_by_lot: Dict[int, Dict[str, Any]] = {}

        for item in payload.items:
            cursor.execute(
                """
                SELECT TenThuoc, COALESCE(GiaBanLe, 0), DonViBanLe, LaThuocKeDon
                FROM Thuoc
                WHERE MaThuoc = ? AND TrangThai = 1
                """,
                (item.ma_thuoc,),
            )
            thuoc_row = cursor.fetchone()
            if not thuoc_row:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Không tìm thấy thuốc mã {item.ma_thuoc}.",
                )
            ten_thuoc = str(thuoc_row[0])
            don_vi = str(thuoc_row[2] or "")
            la_thuoc_ke_don = bool(thuoc_row[3])
            if la_thuoc_ke_don and not (payload.thong_tin_don_bac_si or "").strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Thuốc kê đơn '{ten_thuoc}' bắt buộc nhập thông tin đơn bác sĩ.",
                )

            don_gia = max(0.0, float(thuoc_row[1] or 0) - float(item.giam_gia_dong))

            cursor.execute(
                """
                SELECT MaLo, SoLo, HanSuDung, SoLuongTon
                FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                WHERE MaThuoc = ?
                  AND TrangThai = N'ConHan'
                  AND SoLuongTon > 0
                  AND HanSuDung >= CAST(GETDATE() AS date)
                ORDER BY HanSuDung ASC, MaLo ASC
                """,
                (item.ma_thuoc,),
            )
            lots = cursor.fetchall()
            con_can_tru = int(item.so_luong)

            for lot in lots:
                if con_can_tru <= 0:
                    break
                ma_lo, so_lo, hsd, ton_lo = int(lot[0]), lot[1], lot[2], int(lot[3] or 0)
                tru_lo = min(ton_lo, con_can_tru)

                cursor.execute(
                    """
                    UPDATE LoThuoc
                    SET SoLuongTon = SoLuongTon - ?
                    WHERE MaLo = ?
                    """,
                    (tru_lo, ma_lo),
                )

                tong_tien = round(tong_tien + tru_lo * don_gia, 2)
                con_can_tru -= tru_lo

                if ma_lo not in merged_by_lot:
                    merged_by_lot[ma_lo] = {"so_luong": tru_lo, "don_gia": don_gia}
                else:
                    merged_by_lot[ma_lo]["so_luong"] += tru_lo

                deductions.append(
                    {
                        "ma_thuoc": item.ma_thuoc,
                        "ten_thuoc": ten_thuoc,
                        "don_vi_ban_le": don_vi,
                        "ma_lo": ma_lo,
                        "so_lo": so_lo,
                        "han_su_dung": str(hsd)[:10],
                        "so_luong_tru": tru_lo,
                        "don_gia": don_gia,
                        "thanh_tien": round(tru_lo * don_gia, 2),
                    }
                )

            if con_can_tru > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Không đủ tồn lô còn hạn cho {ten_thuoc} ({item.ma_thuoc}), thiếu {con_can_tru} {don_vi}.",
                )

        cursor.execute(
            """
            INSERT INTO HoaDon (NgayLap, MaND, MaKH, ThongTinDonBacSi, TongTien)
            OUTPUT INSERTED.MaHD
            VALUES (?, ?, ?, ?, ?)
            """,
            (ngay_lap, ma_nd, payload.ma_khach_hang, payload.thong_tin_don_bac_si, tong_tien),
        )
        ma_hd = int(cursor.fetchone()[0])

        for ma_lo, info in merged_by_lot.items():
            cursor.execute(
                """
                INSERT INTO ChiTietHoaDon (MaHD, MaLo, SoLuongBan, DonGiaBan)
                VALUES (?, ?, ?, ?)
                """,
                (ma_hd, ma_lo, info["so_luong"], info["don_gia"]),
            )

        conn.commit()
        return {
            "success": True,
            "MaHD": ma_hd,
            "ma_hoa_don": ma_hd,
            "tong_tien": tong_tien,
            "TongTien": tong_tien,
            "deductions": deductions,
        }
    except HTTPException:
        if conn is not None:
            conn.rollback()
        raise
    except Exception as exc:
        if conn is not None:
            conn.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi thanh toán FEFO: {exc}",
        ) from exc
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass