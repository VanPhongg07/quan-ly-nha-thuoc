from datetime import datetime, timedelta
import os
import re
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["Báo cáo & Trợ lý AI"])


# ---------------------------------------------------------------------------
# 1. Helper kết nối SQL Server (tương thích pyodbc / biến môi trường dự án)
# ---------------------------------------------------------------------------
def get_db_connection():
    """
    Ưu tiên dùng hàm get_connection() / get_db() sẵn có của dự án nếu tồn tại;
    nếu không thì mở kết nối pyodbc từ biến môi trường SQL Server.
    """
    try:
        from database import get_connection  # type: ignore

        return get_connection()
    except Exception:
        pass

    try:
        import pyodbc  # type: ignore
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Thiếu thư viện pyodbc để kết nối SQL Server.",
        ) from exc

    server = os.getenv("SQLSERVER_HOST", "localhost")
    database = os.getenv("SQLSERVER_DB", "QLNhaThuoc")
    user = os.getenv("SQLSERVER_USER", "")
    password = os.getenv("SQLSERVER_PASSWORD", "")
    driver = os.getenv("SQLSERVER_DRIVER", "{ODBC Driver 17 for SQL Server}")

    if user and password:
        conn_str = (
            f"DRIVER={driver};SERVER={server};DATABASE={database};"
            f"UID={user};PWD={password};TrustServerCertificate=yes;"
        )
    else:
        conn_str = (
            f"DRIVER={driver};SERVER={server};DATABASE={database};"
            "Trusted_Connection=yes;TrustServerCertificate=yes;"
        )
    return pyodbc.connect(conn_str, timeout=10)


# ---------------------------------------------------------------------------
# 2. Xác thực & kiểm tra quyền Admin
# ---------------------------------------------------------------------------
def _decode_jwt_payload(token: str) -> Dict[str, Any]:
    """Giải mã payload JWT (ưu tiên PyJWT nếu có, fallback base64 khi dev)."""
    try:
        import jwt  # type: ignore

        secret = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", ""))
        algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        if secret:
            return jwt.decode(token, secret, algorithms=[algorithm])
    except Exception:
        pass

    import base64
    import json

    parts = token.split(".")
    if len(parts) != 3:
        return {}
    payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
    except Exception:
        return {}


def get_current_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu hoặc sai định dạng Bearer token.",
        )
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token rỗng.",
        )
    payload = _decode_jwt_payload(token)
    role = str(
        payload.get("VaiTro")
        or payload.get("vai_tro")
        or payload.get("role")
        or ""
    ).strip()
    return {
        "username": payload.get("sub") or payload.get("TenDangNhap") or "user",
        "role": role,
    }


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    role_norm = str(user.get("role", "")).strip().lower()
    is_admin = any(
        k in role_norm
        for k in ("admin", "quan_tri", "quản trị", "chu", "chủ", "quantri")
    )
    if not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ tài khoản Admin mới được xem báo cáo tổng quan.",
        )
    return user


# ---------------------------------------------------------------------------
# 3. GET /api/bao-cao/tong-quan?days=7|30 (chỉ Admin)
# ---------------------------------------------------------------------------
@router.get("/bao-cao/tong-quan")
def bao_cao_tong_quan(
    days: Literal[7, 30] = Query(default=7, description="Số ngày thống kê: 7 hoặc 30"),
    _admin: Dict[str, Any] = Depends(require_admin),
) -> Dict[str, Any]:
    """
    Trả doanh thu, lợi nhuận, số đơn, số cảnh báo cận hạn/hết hàng
    và top sản phẩm bán chạy từ SQL Server.
    """
    start_date = (datetime.now() - timedelta(days=days - 1)).strftime("%Y-%m-%d 00:00:00")
    expiry_cutoff = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1) Doanh thu & lợi nhuận theo ngày (điều chỉnh tên bảng/cột nếu DB bạn khác)
        cursor.execute(
            """
            SELECT
                CONVERT(varchar(5), hd.NgayLap, 103) AS NgayLabel,
                CAST(hd.NgayLap AS date) AS NgaySort,
                COALESCE(SUM(ct.SoLuong * ct.DonGia), 0) AS DoanhThu,
                COALESCE(SUM(ct.SoLuong * (ct.DonGia - COALESCE(lt.GiaNhap, ct.DonGia * 0.78))), 0) AS LoiNhuan
            FROM HoaDon hd
            LEFT JOIN ChiTietHoaDon ct ON ct.MaHoaDon = hd.MaHoaDon
            LEFT JOIN LoThuoc lt ON lt.MaLo = ct.MaLo
            WHERE hd.NgayLap >= ?
            GROUP BY CONVERT(varchar(5), hd.NgayLap, 103), CAST(hd.NgayLap AS date)
            ORDER BY NgaySort ASC
            """,
            (start_date,),
        )
        daily_rows = cursor.fetchall()

        labels: List[str] = []
        revenue: List[float] = []
        profit: List[float] = []
        for r in daily_rows:
            labels.append(str(r[0]))
            revenue.append(float(r[2] or 0))
            profit.append(float(r[3] or 0))

        # 2) Tổng số đơn hàng
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM HoaDon
            WHERE NgayLap >= ?
            """,
            (start_date,),
        )
        orders_count = int(cursor.fetchone()[0] or 0)

        # 3) Số cảnh báo lô cận hạn (<= 30 ngày) hoặc hết hàng (ton <= 10)
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM LoThuoc
            WHERE SoLuongTon <= 10 OR HanSuDung <= ?
            """,
            (expiry_cutoff,),
        )
        alerts_count = int(cursor.fetchone()[0] or 0)

        # 4) Top 5 sản phẩm bán chạy
        cursor.execute(
            """
            SELECT TOP 5
                COALESCE(t.TenThuoc, ct.MaThuoc) AS TenThuoc,
                COALESCE(SUM(ct.SoLuong), 0) AS TongBan
            FROM ChiTietHoaDon ct
            INNER JOIN HoaDon hd ON hd.MaHoaDon = ct.MaHoaDon
            LEFT JOIN Thuoc t ON t.MaThuoc = ct.MaThuoc
            WHERE hd.NgayLap >= ?
            GROUP BY COALESCE(t.TenThuoc, ct.MaThuoc)
            ORDER BY TongBan DESC
            """,
            (start_date,),
        )
        top_products = [
            {"name": str(r[0]), "qty": int(r[1] or 0)}
            for r in cursor.fetchall()
        ]

        return {
            "days": days,
            "labels": labels,
            "revenue": revenue,
            "profit": profit,
            "orders": orders_count,
            "alerts": alerts_count,
            "topProducts": top_products,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi truy vấn báo cáo SQL Server: {exc}",
        ) from exc
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# 4. POST /api/ai/chat (truy vấn thuốc, tồn kho & hạn dùng thực tế)
# ---------------------------------------------------------------------------
class AiChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


@router.post("/ai/chat")
def ai_chat(
    payload: AiChatRequest,
    _user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Tìm thuốc, tồn kho và lô cận hạn thực tế từ SQL Server để trả lời
    thay vì thông báo fallback.
    """
    question = payload.message.strip()
    q_lower = question.lower()

    # Tách từ khóa tìm kiếm (bỏ các từ hỏi phổ biến)
    stopwords = {
        "cho", "toi", "tôi", "hoi", "hỏi", "thuoc", "thuốc", "ton", "tồn",
        "kho", "han", "hạn", "su", "sử", "dung", "dùng", "gia", "giá", "bao",
        "nhieu", "nhiêu", "con", "còn", "khong", "không", "nao", "nào", "can", "cần",
    }
    tokens = [
        w
        for w in re.findall(r"[0-9a-zA-ZÀ-ỹ]+", q_lower)
        if len(w) >= 2 and w not in stopwords
    ]
    keyword = tokens[0] if tokens else q_lower[:40]
    like_pattern = f"%{keyword}%"

    ask_expiry = any(k in q_lower for k in ("hạn", "het han", "hết hạn", "cận hạn", "HSD", "hsd"))
    ask_low_stock = any(k in q_lower for k in ("hết hàng", "sap het", "sắp hết", "tồn thấp", "cảnh báo"))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        if ask_expiry or ask_low_stock:
            cutoff = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
            cursor.execute(
                """
                SELECT TOP 8
                    t.MaThuoc,
                    t.TenThuoc,
                    lt.SoLo,
                    CONVERT(varchar(10), lt.HanSuDung, 23) AS HanSuDung,
                    lt.SoLuongTon,
                    t.DonViTinh,
                    t.GiaBan
                FROM LoThuoc lt
                INNER JOIN Thuoc t ON t.MaThuoc = lt.MaThuoc
                WHERE lt.SoLuongTon <= 10 OR lt.HanSuDung <= ?
                ORDER BY lt.HanSuDung ASC, lt.SoLuongTon ASC
                """,
                (cutoff,),
            )
            rows = cursor.fetchall()
            if not rows:
                return {
                    "reply": "Hiện không có lô thuốc nào sắp hết hạn (trong 30 ngày) hoặc chạm ngưỡng tồn thấp (<= 10).",
                    "items": [],
                }

            lines = ["Các lô thuốc cần lưu ý (cận hạn ≤ 30 ngày hoặc tồn ≤ 10):"]
            items = []
            for r in rows:
                item = {
                    "ma_thuoc": r[0],
                    "ten_thuoc": r[1],
                    "so_lo": r[2],
                    "han_su_dung": r[3],
                    "ton_kho": int(r[4] or 0),
                    "don_vi_tinh": r[5],
                    "gia_ban": float(r[6] or 0),
                }
                items.append(item)
                lines.append(
                    f"- {item['ten_thuoc']} ({item['ma_thuoc']}) | Lô {item['so_lo']} | "
                    f"HSD: {item['han_su_dung']} | Tồn: {item['ton_kho']} {item['don_vi_tinh']} | "
                    f"Giá: {item['gia_ban']:,.0f}đ"
                )
            lines.append("\nLưu ý: Thông tin hỗ trợ tra cứu nội bộ, cần đối chiếu dược sĩ trước khi cấp phát.")
            return {"reply": "\n".join(lines), "items": items}

        # Tìm theo tên thuốc / hoạt chất / mã thuốc + tổng hợp tồn kho & lô gần hết hạn nhất
        cursor.execute(
            """
            SELECT TOP 6
                t.MaThuoc,
                t.TenThuoc,
                COALESCE(t.HoatChat, '') AS HoatChat,
                COALESCE(t.DonViTinh, 'Hộp') AS DonViTinh,
                COALESCE(t.GiaBan, 0) AS GiaBan,
                COALESCE(SUM(lt.SoLuongTon), 0) AS TongTon,
                CONVERT(varchar(10), MIN(lt.HanSuDung), 23) AS HanGanNhat
            FROM Thuoc t
            LEFT JOIN LoThuoc lt ON lt.MaThuoc = t.MaThuoc AND lt.SoLuongTon > 0
            WHERE t.TenThuoc LIKE ? OR t.HoatChat LIKE ? OR t.MaThuoc LIKE ?
            GROUP BY t.MaThuoc, t.TenThuoc, t.HoatChat, t.DonViTinh, t.GiaBan
            ORDER BY TongTon DESC, t.TenThuoc ASC
            """,
            (like_pattern, like_pattern, like_pattern),
        )
        rows = cursor.fetchall()

        if not rows:
            return {
                "reply": (
                    f"Không tìm thấy thuốc khớp với từ khóa \"{keyword}\" trong SQL Server. "
                    "Bạn có thể thử tên hoạt chất, mã thuốc hoặc hỏi \"lô cận hạn\"."
                ),
                "items": [],
            }

        lines = [f"Kết quả tra cứu cho \"{question}\":"]
        items = []
        for r in rows:
            item = {
                "ma_thuoc": r[0],
                "ten_thuoc": r[1],
                "hoat_chat": r[2],
                "don_vi_tinh": r[3],
                "gia_ban": float(r[4] or 0),
                "ton_kho": int(r[5] or 0),
                "han_gan_nhat": r[6] or "Chưa có lô tồn",
            }
            items.append(item)
            hc = f" ({item['hoat_chat']})" if item["hoat_chat"] else ""
            lines.append(
                f"- {item['ten_thuoc']}{hc} [{item['ma_thuoc']}]: "
                f"Giá {item['gia_ban']:,.0f}đ/{item['don_vi_tinh']} | "
                f"Tồn {item['ton_kho']} | HSD gần nhất: {item['han_gan_nhat']}"
            )
        lines.append("\nLưu ý: Kết quả dựa trên dữ liệu tồn kho hiện tại; tư vấn liều dùng cần dược sĩ xác nhận.")
        return {"reply": "\n".join(lines), "items": items}

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi truy vấn AI/SQL Server: {exc}",
        ) from exc
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass