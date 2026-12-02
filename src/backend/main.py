from fastapi import FastAPI
from routers.api_router import router

app = FastAPI(title="Quản Lý Nhà Thuốc API")
app.include_router(router)