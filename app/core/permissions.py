
from app.core.exceptions import PermissionDeniedError

def is_admin(user: dict) -> bool:
    return user.get("role") == "admin"

def is_owner_or_admin(user: dict, owner_id) -> bool:
    return is_admin(user) or user.get("id") == owner_id

def ensure_admin(
        user: dict,
        message: str = "Admin access required.",
        code: str = "ADMIN_REQUIRED",
) -> None:
    if not is_admin(user):
        raise PermissionDeniedError(message=message, code=code)

def ensure_owner_or_admin(
        user: dict,
        owner_id: int,
        message: str = "You don't have permission to perform this action.",
        code: str = "PERMISSION_DENIED",
) -> None:
    if not is_owner_or_admin(user, owner_id):
        raise PermissionDeniedError(message=message, code=code)
