from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from deps.auth_roles import require_roles
from routers.bao_cao_ai import get_db_connection

router = APIRouter(prefix="/api/ban-hang", tags=["Bán hàng FEFO"])


class FefoItemInput(BaseModel):
    ma_thuoc: str = Field(..., min_length=1)
    so_luong: int = Field(..., gt=0)
    giam_gia_dong: float = Field(default=0, ge=0)


class FefoCheckoutRequest(BaseModel):
    ma_khach_hang: Optional[str] = None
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

        ma_hoa_don = f"HD{datetime.now().strftime('%y%m%d%H%M%S')}{uuid4().hex[:4].upper()}"
        ngay_lap = datetime.now()
        tong_tien = 0.0
        deductions: List[Dict[str, Any]] = []

        # Tạo hóa đơn trước (cập nhật TongTien sau khi trừ đủ lô)
        cursor.execute(
            """
            INSERT INTO HoaDon (MaHoaDon, NgayLap, NguoiLap, MaKhachHang, TongTien, GhiChu)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (ma_hoa_don, ngay_lap, user.get("username"), payload.ma_khach_hang, payload.ghi_chu),
        )

        for item in payload.items:
            cursor.execute(
                """
                SELECT TenThuoc, COALESCE(GiaBan, 0)
                FROM Thuoc
                WHERE MaThuoc = ?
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
            don_gia = max(0.0, float(thuoc_row[1] or 0) - float(item.giam_gia_dong))

            cursor.execute(
                """
                SELECT MaLo, SoLo, HanSuDung, SoLuongTon
                FROM LoThuoc WITH (UPDLOCK, ROWLOCK)
                WHERE MaThuoc = ?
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
                ma_lo, so_lo, hsd, ton_lo = lot[0], lot[1], lot[2], int(lot[3] or 0)
                tru_lo = min(ton_lo, con_can_tru)

                cursor.execute(
                    """
                    UPDATE LoThuoc
                    SET SoLuongTon = SoLuongTon - ?
                    WHERE MaLo = ?
                    """,
                    (tru_lo, ma_lo),
                )
                cursor.execute(
                    """
                    INSERT INTO ChiTietHoaDon (MaHoaDon, MaThuoc, MaLo, SoLuong, DonGia)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (ma_hoa_don, item.ma_thuoc, ma_lo, tru_lo, don_gia),
                )

                tong_tien += tru_lo * don_gia
                con_can_tru -= tru_lo
                deductions.append(
                    {
                        "ma_thuoc": item.ma_thuoc,
                        "ten_thuoc": ten_thuoc,
                        "ma_lo": ma_lo,
                        "so_lo": so_lo,
                        "han_su_dung": str(hsd)[:10],
                        "so_luong_tru": tru_lo,
                        "don_gia": don_gia,
                    }
                )

            if con_can_tru > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Không đủ tồn lô còn hạn cho {ten_thuoc} ({item.ma_thuoc}), thiếu {con_can_tru}.",
                )

        cursor.execute(
            """
            UPDATE HoaDon
            SET TongTien = ?
            WHERE MaHoaDon = ?
            """,
            (tong_tien, ma_hoa_don),
        )

        conn.commit()
        return {
            "success": True,
            "ma_hoa_don": ma_hoa_don,
            "tong_tien": tong_tien,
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