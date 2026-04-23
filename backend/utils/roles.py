from functools import wraps
from fastapi import HTTPException
from backend.models import User

def require_role(allowed_roles: list):
    """
    Декоратор для проверки роли пользователя
    Использование: @require_role(["admin", "manager"])
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = None, **kwargs):
            if not current_user:
                raise HTTPException(status_code=401, detail="Not authenticated")
            
            if current_user.role not in allowed_roles:
                raise HTTPException(
                    status_code=403, 
                    detail=f"Access denied. Required roles: {allowed_roles}"
                )
            
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

def is_admin(user: User) -> bool:
    """Проверка, является ли пользователь администратором"""
    return user.role == "admin"

def is_manager(user: User) -> bool:
    """Проверка, является ли пользователь руководителем"""
    return user.role == "manager"

def can_approve(user: User) -> bool:
    """Может ли пользователь согласовывать документы"""
    return user.role in ["manager", "admin"]

def can_upload_template(user: User) -> bool:
    """Может ли пользователь загружать шаблоны"""
    return user.role in ["admin", "archivist"]