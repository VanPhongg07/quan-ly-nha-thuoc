from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from deps.auth_roles import require_admin, require_roles
from routers.bao_cao_ai import get_db_connection

router = APIRouter(prefix="/api/mo-rong", tags=["Mở rộng GPP & Hóa đơn"])


# ---------------------------------------------------------------------------
# 1. Lấy dữ liệu in hóa đơn theo MaHoaDon (hỗ trợ quét mã / tra nhanh)
# ---------------------------------------------------------------------------
@router.get("/hoa-don/{ma_hoa_don}/in")
def lay_hoa_don_in(
    ma_hoa_don: str,
    _user: Dict[str, Any] = Depends(require_roles("admin", "staff")),
) -> Dict[str, Any]:
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            ma_hd_int = int(ma_hoa_don)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Mã hóa đơn không hợp lệ: {ma_hoa_don}.",
            )

        cursor.execute(
            """
            SELECT hd.MaHD, hd.NgayLap, COALESCE(nd.HoTen, CAST(hd.MaND AS nvarchar(50))), hd.MaKH, hd.TongTien, hd.ThongTinDonBacSi
            FROM HoaDon hd
            LEFT JOIN NguoiDung nd ON nd.MaND = hd.MaND
            WHERE hd.MaHD = ?
            """,
            (ma_hd_int,),
        )
        hd = cursor.fetchone()
        if not hd:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy hóa đơn {ma_hoa_don}.",
            )

        cursor.execute(
            """
            SELECT
                t.MaThuoc,
                t.TenThuoc,
                t.DonViBanLe,
                lt.SoLo,
                CONVERT(varchar(10), lt.HanSuDung, 23) AS HanSuDung,
                ct.SoLuongBan,
                ct.DonGiaBan,
                ct.SoLuongBan * ct.DonGiaBan AS ThanhTien
            FROM ChiTietHoaDon ct
            JOIN LoThuoc lt ON lt.MaLo = ct.MaLo
            JOIN Thuoc t ON t.MaThuoc = lt.MaThuoc
            WHERE ct.MaHD = ?
            ORDER BY t.TenThuoc ASC
            """,
            (ma_hd_int,),
        )
        items = [
            {
                "ma_thuoc": r[0],
                "ten_thuoc": r[1],
                "don_vi_tinh": r[2],
                "so_lo": r[3],
                "han_su_dung": r[4] or "",
                "so_luong": int(r[5] or 0),
                "don_gia": float(r[6] or 0),
                "thanh_tien": float(r[7] or 0),
            }
            for r in cursor.fetchall()
        ]

        return {
            "nha_thuoc": {
                "ten": "QLNHATHUOC - Nhà thuốc chuẩn GPP",
                "dia_chi": "Thuận Hóa, TP. Huế",
                "hotline": "1800 6928",
            },
            "hoa_don": {
                "ma_hoa_don": hd[0],
                "ngay_lap": str(hd[1]),
                "nguoi_lap": hd[2],
                "ma_khach_hang": hd[3],
                "tong_tien": float(hd[4] or 0),
                "ghi_chu": hd[5] or "",
            },
            "items": items,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi lấy dữ liệu in hóa đơn: {exc}",
        ) from exc
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# 2. Tổng hợp công nợ Nhà cung cấp & Khách hàng (chỉ Admin)
# ---------------------------------------------------------------------------
@router.get("/cong-no")
def tong_hop_cong_no(
    _admin: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        ncc_rows: List[Dict[str, Any]] = []
        try:
            cursor.execute(
                """
                SELECT
                    ncc.MaNCC,
                    ncc.TenNCC,
                    COALESCE(ncc.SoDienThoai, '') AS SoDienThoai,
                    COALESCE(SUM(lt.SoLuongTon * lt.GiaNhap), 0) AS GiaTriLoTon
                FROM NhaCungCap ncc
                LEFT JOIN LoThuoc lt ON lt.MaNCC = ncc.MaNCC AND lt.SoLuongTon > 0
                GROUP BY ncc.MaNCC, ncc.TenNCC, ncc.SoDienThoai
                ORDER BY GiaTriLoTon DESC
                """
            )
            ncc_rows = [
                {
                    "ma_ncc": r[0],
                    "ten_ncc": r[1],
                    "so_dien_thoai": r[2],
                    "cong_no_tam_tinh": float(r[3] or 0),
                }
                for r in cursor.fetchall()
            ]
        except Exception:
            ncc_rows = []

        khach_rows: List[Dict[str, Any]] = []
        try:
            cursor.execute(
                """
                SELECT
                    COALESCE(MaKhachHang, N'Khách lẻ') AS KhachHang,
                    COUNT(*) AS SoDon,
                    COALESCE(SUM(TongTien), 0) AS TongMua
                FROM HoaDon
                GROUP BY COALESCE(MaKhachHang, N'Khách lẻ')
                ORDER BY TongMua DESC
                """
            )
            khach_rows = [
                {
                    "khach_hang": r[0],
                    "so_don": int(r[1] or 0),
                    "tong_mua": float(r[2] or 0),
                }
                for r in cursor.fetchall()
            ]
        except Exception:
            khach_rows = []

        return {
            "nha_cung_cap": ncc_rows,
            "khach_hang": khach_rows,
        }
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# 3. Chuẩn bị payload & ghi nhật ký liên thông Dược quốc gia (chỉ Admin)
# ---------------------------------------------------------------------------
class LienThongRequest(BaseModel):
    ma_hoa_don: str = Field(..., min_length=1)
    ma_co_so_gpp: str = Field(default="GPP-HUE-001", min_length=1)


@router.post("/duoc-quoc-gia/dong-bo")
def dong_bo_duoc_quoc_gia(
    payload: LienThongRequest,
    admin: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    """
    Tạo bản ghi chuẩn bị liên thông Cơ sở dữ liệu Dược quốc gia cho hóa đơn.
    Khi có API/chứng thư thật của cơ quan quản lý, thay phần mock_status bằng HTTP client.
    """
    return {
        "success": True,
        "status": "QUEUED_SANDBOX",
        "ma_co_so_gpp": payload.ma_co_so_gpp,
        "ma_hoa_don": payload.ma_hoa_don,
        "nguoi_thuc_hien": admin.get("username"),
        "thoi_gian": datetime.now().isoformat(),
        "note": "Đã đóng gói payload chuẩn GPP (chờ cấu hình endpoint & token liên thông thật).",
    }