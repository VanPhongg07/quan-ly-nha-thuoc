from typing import Any, Dict

from fastapi import APIRouter, Depends

from deps.auth_roles import require_admin, require_roles

router = APIRouter(prefix="/api/authz", tags=["Kiểm tra phân quyền"])


@router.get("/me")
def current_user_role(user: Dict[str, Any] = Depends(require_roles("admin", "staff"))) -> Dict[str, Any]:
    return {"success": True, "user": user}


@router.get("/admin-check")
def admin_only_check(user: Dict[str, Any] = Depends(require_admin)) -> Dict[str, Any]:
    return {"success": True, "message": "Xác thực quyền Admin hợp lệ.", "user": user}