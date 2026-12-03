from decimal import Decimal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from config.db import get_db_connection
from routers.api_router import router as api_router
from routers.khach_hang_router import router as khach_hang_router

app = FastAPI(title="Quản Lý Nhà Thuốc API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(khach_hang_router)

@app.get("/")
def home():
    return {"success": True, "message": "Backend FastAPI đang hoạt động!"}

@app.get("/api/thuoc")
def get_danh_sach_thuoc():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT MaThuoc, MaVach, TenThuoc, HoatChat, DonViNhap,
                   DonViBanLe, TyLeQuyDoi, GiaBanLe, TonToiThieu, LaThuocKeDon
            FROM Thuoc
            WHERE TrangThai = 1
        """)
        columns = [col[0] for col in cursor.description]
        rows = [
            {col: float(val) if isinstance(val, Decimal) else val for col, val in zip(columns, row)}
            for row in cursor.fetchall()
        ]
        cursor.close()
        conn.close()
        return {"success": True, "data": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))