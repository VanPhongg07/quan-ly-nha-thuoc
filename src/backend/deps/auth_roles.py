import base64
import json
import os
from typing import Any, Callable, Dict, Iterable, List, Optional

from fastapi import Depends, Header, HTTPException, status


def _decode_jwt_payload(token: str) -> Dict[str, Any]:
    """Giải mã JWT payload (ưu tiên PyJWT nếu có SECRET_KEY, fallback base64 khi dev)."""
    try:
        import jwt  # type: ignore

        secret = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", ""))
        algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        if secret:
            return jwt.decode(token, secret, algorithms=[algorithm])
    except Exception:
        pass

    parts = token.split(".")
    if len(parts) != 3:
        return {}
    payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
    except Exception:
        return {}


def normalize_role_name(raw_role: Optional[str]) -> str:
    role = str(raw_role or "").strip().lower()
    if any(k in role for k in ("admin", "quan_tri", "quản trị", "quantri", "chu", "chủ")):
        return "admin"
    if any(k in role for k in ("nhan_vien", "nhân viên", "staff", "duoc_si", "dược sĩ", "duocsi")):
        return "staff"
    return role or "staff"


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
    raw_role = payload.get("VaiTro") or payload.get("vai_tro") or payload.get("role") or ""
    role = normalize_role_name(raw_role)

    return {
        "username": payload.get("sub") or payload.get("TenDangNhap") or "user",
        "raw_role": raw_role,
        "role": role,
    }


def require_roles(*allowed_roles: str) -> Callable:
    normalized_allowed: List[str] = [normalize_role_name(r) for r in allowed_roles if r]

    def _checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        current_role = normalize_role_name(user.get("role"))
        if normalized_allowed and current_role not in normalized_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Vai trò '{current_role}' không có quyền truy cập tài nguyên này.",
            )
        return user

    return _checker


def require_admin(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if normalize_role_name(user.get("role")) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ tài khoản Admin mới được thực hiện thao tác này.",
        )
    return user


def ensure_roles(user: Dict[str, Any], allowed: Iterable[str]) -> None:
    allowed_set = {normalize_role_name(r) for r in allowed}
    if normalize_role_name(user.get("role")) not in allowed_set:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Không đủ quyền thực hiện hành động.",
        )