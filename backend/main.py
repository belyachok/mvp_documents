from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.database import engine, SessionLocal
from backend.models import Base, Approval, Document
from fastapi.responses import FileResponse
from backend.database import engine, Base
from backend.routes import auth_routes, document_routes, template_routes, approval_routes, audit_routes, admin_routes
import os

# Создаем таблицы
Base.metadata.create_all(bind=engine)

app = FastAPI(title="EDMS System", version="1.0.0")

# CORS для фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Подключаем роуты
app.include_router(auth_routes.router, prefix="/api/auth", tags=["auth"])
app.include_router(document_routes.router, prefix="/api/documents", tags=["documents"])
app.include_router(template_routes.router, prefix="/api/templates", tags=["templates"])
app.include_router(approval_routes.router, prefix="/api/approvals", tags=["approvals"])
app.include_router(audit_routes.router, prefix="/api/audit", tags=["audit"])
app.include_router(admin_routes.router, prefix="/api/admin", tags=["admin"])


# Путь к папке с фронтендом
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

# Проверяем существует ли папка frontend
if os.path.exists(FRONTEND_DIR):
    # Монтируем статические файлы (CSS, JS)
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")
    
    # Корневой маршрут - отдаем index.html
    @app.get("/")
    async def serve_index():
        index_path = os.path.join(FRONTEND_DIR, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"error": "index.html not found", "frontend_dir": FRONTEND_DIR}
else:
    print(f"WARNING: Frontend directory not found at {FRONTEND_DIR}")
    
    @app.get("/")
    async def root():
        return {
            "status": "ok",
            "message": "Backend is running. Frontend not found.",
            "frontend_path": FRONTEND_DIR
        }

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

# Дополнительный маршрут для отладки
@app.get("/debug/paths")
def debug_paths():
    import os
    current_dir = os.getcwd()
    return {
        "current_dir": current_dir,
        "frontend_dir": FRONTEND_DIR,
        "frontend_exists": os.path.exists(FRONTEND_DIR),
        "index_exists": os.path.exists(os.path.join(FRONTEND_DIR, "index.html"))
    }

@app.on_event("startup")
def cleanup_approvals():
    """Автоматическая очистка устаревших записей approvals при запуске"""
    db = SessionLocal()
    try:
        # Удаляем approvals, у которых нет связанного документа
        orphaned = db.query(Approval).filter(
            ~Approval.document_id.in_(db.query(Document.id))
        ).all()
        for approval in orphaned:
            db.delete(approval)
        
        # Удаляем дубликаты (несколько pending для одного документа)
        from sqlalchemy import func
        duplicates = db.query(
            Approval.document_id, 
            func.count(Approval.id).label('cnt')
        ).group_by(Approval.document_id).having(func.count(Approval.id) > 1).all()
        
        for dup in duplicates:
            # Оставляем только последний approval, остальные удаляем
            approvals_to_delete = db.query(Approval).filter(
                Approval.document_id == dup.document_id
            ).order_by(Approval.created_at.desc()).all()[1:]
            for a in approvals_to_delete:
                db.delete(a)
        
        db.commit()
        print(f"✅ Очищено approvals: сирот={len(orphaned)}, дубликатов={sum(d[1]-1 for d in duplicates)}")
    except Exception as e:
        print(f"Ошибка очистки approvals: {e}")
    finally:
        db.close()