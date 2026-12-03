from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import api_router, auth_router, khach_hang_router, ncc_router, thuoc_router

app = FastAPI(title="Quản Lý Nhà Thuốc API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(thuoc_router.router)
app.include_router(ncc_router.router)
app.include_router(api_router.router)
app.include_router(khach_hang_router.router)

@app.get("/")
def home():
    return {"success": True, "message": "Backend FastAPI - Hệ Thống Quản Lý Nhà Thuốc đang hoạt động!"}
