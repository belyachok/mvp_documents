from sqlalchemy.orm import Session
from backend.models import AuditLog
from datetime import datetime

class AuditLogger:
    """Класс для логирования действий пользователей"""
    
    @staticmethod
    def log(db: Session, username: str, action: str, details: str = None, ip_address: str = None):
        """Добавляет запись в журнал аудита"""
        log_entry = AuditLog(
            username=username,
            action=action,
            details=details,
            ip_address=ip_address,
            timestamp=datetime.utcnow()
        )
        db.add(log_entry)
        db.commit()
        return log_entry
    
    @staticmethod
    def login_success(db: Session, username: str, ip: str = None):
        return AuditLogger.log(db, username, "LOGIN_SUCCESS", f"Successful login from {ip}", ip)
    
    @staticmethod
    def login_failed(db: Session, username: str, ip: str = None):
        return AuditLogger.log(db, username, "LOGIN_FAILED", f"Failed login attempt from {ip}", ip)
    
    @staticmethod
    def document_created(db: Session, username: str, doc_title: str, doc_id: int):
        return AuditLogger.log(db, username, "DOCUMENT_CREATED", f"Created document '{doc_title}' (ID: {doc_id})")
    
    @staticmethod
    def document_uploaded(db: Session, username: str, doc_title: str, doc_id: int):
        return AuditLogger.log(db, username, "DOCUMENT_UPLOADED", f"Uploaded document '{doc_title}' (ID: {doc_id})")
    
    @staticmethod
    def document_downloaded(db: Session, username: str, doc_title: str, doc_id: int):
        return AuditLogger.log(db, username, "DOCUMENT_DOWNLOADED", f"Downloaded document '{doc_title}' (ID: {doc_id})")
    
    @staticmethod
    def document_approved(db: Session, username: str, doc_title: str, doc_id: int):
        return AuditLogger.log(db, username, "DOCUMENT_APPROVED", f"Approved document '{doc_title}' (ID: {doc_id})")
    
    @staticmethod
    def document_rejected(db: Session, username: str, doc_title: str, doc_id: int, reason: str = None):
        return AuditLogger.log(db, username, "DOCUMENT_REJECTED", f"Rejected document '{doc_title}' (ID: {doc_id}). Reason: {reason}")
    
    @staticmethod
    def document_signed(db: Session, username: str, doc_title: str, doc_id: int):
        return AuditLogger.log(db, username, "DOCUMENT_SIGNED", f"Signed document '{doc_title}' (ID: {doc_id}) with EDS")
    
    @staticmethod
    def template_uploaded(db: Session, username: str, template_name: str, template_id: int):
        return AuditLogger.log(db, username, "TEMPLATE_UPLOADED", f"Uploaded template '{template_name}' (ID: {template_id})")
    
    @staticmethod
    def template_downloaded(db: Session, username: str, template_name: str, template_id: int):
        return AuditLogger.log(db, username, "TEMPLATE_DOWNLOADED", f"Downloaded template '{template_name}' (ID: {template_id})")
    
    @staticmethod
    def permission_denied(db: Session, username: str, action: str, resource: str):
        return AuditLogger.log(db, username, "PERMISSION_DENIED", f"Access denied for {action} on {resource}")