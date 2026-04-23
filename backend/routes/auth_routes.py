from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, AuditLog
from backend.auth import hash_password, verify_password, create_token, get_current_user
from backend.schemas import UserCreate, UserLogin, Token

router = APIRouter()

@router.post("/register", response_model=dict)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    # Проверка существующего пользователя
    existing = db.query(User).filter(
        (User.username == user_data.username) | (User.email == user_data.email)
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    # Создание пользователя
    new_user = User(
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        email=user_data.email,
        role="engineer"
    )
    db.add(new_user)
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=user_data.username,
        action="REGISTER",
        details=f"User registered with email {user_data.email}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "user created", "username": user_data.username}

@router.post("/login", response_model=Token)
def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_data.username).first()
    
    if not user or not verify_password(user_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    token = create_token(user.username, user.role)
    
    # Логирование
    audit = AuditLog(
        username=user.username,
        action="LOGIN",
        details="User logged in"
    )
    db.add(audit)
    db.commit()
    
    return {"access_token": token, "token_type": "bearer"}

@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role
    }