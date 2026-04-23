from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, AuditLog
from backend.auth import get_current_user

router = APIRouter()

@router.get("/")
def get_audit_log(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 100,
    offset: int = 0
):
    # Только админ может смотреть журнал
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    
    return [
        {
            "id": l.id,
            "username": l.username,
            "action": l.action,
            "details": l.details,
            "timestamp": l.timestamp.isoformat()
        }
        for l in logs
    ]