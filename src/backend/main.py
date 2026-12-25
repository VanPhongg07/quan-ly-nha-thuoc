from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers import (
    thuoc_router,
    ncc_router,
    api_router,
    nhap_kho_router,
    ban_hang_router,
    canh_bao_router,
    thong_ke_router,
    khach_hang_router,
)
from routers.bao_cao_ai import router as bao_cao_ai_router
from routers.role_guard_example import router as role_guard_router
from routers.fefo_checkout import router as fefo_checkout_router
from routers.mo_rong_gpp import router as mo_rong_gpp_router
from routers.rbac_pos_loyalty_router import router as rbac_pos_loyalty_router
from routers.auth_portal_router import router as auth_portal_router




app = FastAPI(title="Quản Lý Nhà Thuốc API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "https://quan-ly-nha-thuoc-frontend.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "detail": str(exc)},
    )


app.include_router(thuoc_router.router)
app.include_router(ncc_router.router)
app.include_router(api_router.router)
app.include_router(nhap_kho_router.router)
app.include_router(ban_hang_router.router)
app.include_router(canh_bao_router.router)
app.include_router(thong_ke_router.router)
app.include_router(khach_hang_router.router)
app.include_router(bao_cao_ai_router)
app.include_router(role_guard_router)
app.include_router(fefo_checkout_router)
app.include_router(mo_rong_gpp_router)
app.include_router(rbac_pos_loyalty_router)
app.include_router(auth_portal_router)
