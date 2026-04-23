from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, Document, Approval, AuditLog
from backend.auth import get_current_user
from backend.schemas import ApprovalAction


router = APIRouter()

@router.post("/{doc_id}/send")
def send_for_approval(
    doc_id: int,
    approver_username: str = "manager",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Отправить документ на согласование руководителю"""
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Документ не найден")
    
    if doc.owner != current_user.username:
        raise HTTPException(status_code=403, detail="Вы не автор документа")
    
    if doc.status not in ["draft", "rework", "rejected"]:
        raise HTTPException(status_code=400, detail="Документ нельзя отправить")
    

# Удаляем ВСЕ старые approvals для этого документа (не только pending)
    old_approvals = db.query(Approval).filter(
        Approval.document_id == doc.id
    ).all()
    for old in old_approvals:
        db.delete(old)
    
    manager = db.query(User).filter(User.username == approver_username).first()
    if not manager:
        raise HTTPException(status_code=404, detail="Руководитель не найден")
    
    approval = Approval(
        document_id=doc.id,
        approver_id=manager.id,
        status="pending",
        created_by=current_user.username
    )
    db.add(approval)
    
    doc.status = "pending"
    db.commit()
    
    return {
        "status": "sent", 
        "message": f"Документ отправлен {approver_username}",
        "approval_id": approval.id
    }

@router.post("/{approval_id}/rework")
def rework_document(
    approval_id: int,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "rejected"
    approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "rework"  # ← меняем на rework, а не draft
    
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="REWORK_DOCUMENT",
        details=f"Document {doc.title} sent back for rework. Reason: {action.comment}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "rework"}

@router.post("/{approval_id}/sign")
def sign_document(
    approval_id: int,
    action: ApprovalAction = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "approved"
    if action and action.comment:
        approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "signed"  # подписан ЭЦП
    
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="SIGN_DOCUMENT",
        details=f"Signed document {doc.title}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "signed"}

@router.post("/{approval_id}/reject_sign")
def reject_sign_document(
    approval_id: int,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "rejected"
    approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "rejected"
    
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="REJECT_SIGN_DOCUMENT",
        details=f"Rejected signing document {doc.title}. Reason: {action.comment}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "rejected"}

@router.get("/pending")
def get_pending_approvals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print(f"DEBUG: current_user.role = {current_user.role}")
    print(f"DEBUG: current_user.id = {current_user.id}")
    
    if current_user.role == "employee":
        # Находим все approval, где автор - текущий пользователь
        approvals = db.query(Approval).filter(
            Approval.created_by == current_user.username
        ).all()
        
        # Фильтруем: показываем ТОЛЬКО документы, которые НЕ в черновике
        result = []
        for approval in approvals:
            doc = db.query(Document).filter(Document.id == approval.document_id).first()
            if doc and doc.status != 'draft':  # ← ГЛАВНОЕ: исключаем черновики
                result.append({
                    "approval_id": approval.id,
                    "document_id": doc.id,
                    "document_title": doc.title,
                    "owner": doc.owner,
                    "status": doc.status,
                    "created_at": doc.created_at.isoformat() if doc.created_at else None,
                    "comment": approval.comment
                })
        return result
    
    else:
        # Для manager и chief
        approvals = db.query(Approval).filter(
            Approval.approver_id == current_user.id,
            Approval.status == "pending"
        ).all()
        
        result = []
        for approval in approvals:
            doc = db.query(Document).filter(Document.id == approval.document_id).first()
            if doc:
                result.append({
                    "approval_id": approval.id,
                    "document_id": doc.id,
                    "document_title": doc.title,
                    "owner": doc.owner,
                    "status": doc.status,
                    "created_at": doc.created_at.isoformat() if doc.created_at else None,
                    "comment": approval.comment
                })
        return result

@router.post("/{approval_id}/approve")
def approve_document(
    approval_id: int,
    action: ApprovalAction = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "approved"
    if action and action.comment:
        approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "approved_by_manager"
    
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="APPROVE_DOCUMENT",
        details=f"Approved document {doc.title}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "approved"}

@router.post("/{approval_id}/reject")
def reject_document(
    approval_id: int,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "rejected"
    approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "rejected"
    
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="REJECT_DOCUMENT",
        details=f"Rejected document {doc.title}. Reason: {action.comment}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "rejected"}

@router.post("/{doc_id}/send_to_chief")
def send_to_chief(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if doc.status != "approved_by_manager":
        raise HTTPException(status_code=400, detail=f"Document status is {doc.status}, expected approved_by_manager")
    
    # Удаляем старые approvals для этого документа (если есть)
    old_approvals = db.query(Approval).filter(
        Approval.document_id == doc.id
    ).all()
    for old in old_approvals:
        db.delete(old)
    
    # Находим начальника
    chief = db.query(User).filter(User.role == "chief").first()
    if not chief:
        raise HTTPException(status_code=404, detail="Chief not found")
    
    # Создаём новую запись для начальника
    approval = Approval(
        document_id=doc.id,
        approver_id=chief.id,
        status="pending",
        created_by=current_user.username
    )
    db.add(approval)
    
    doc.status = "pending_chief"
    db.commit()
    
    return {"status": "sent_to_chief", "approval_id": approval.id}

@router.post("/{approval_id}/rework_chief")
def rework_chief_document(
    approval_id: int,
    action: ApprovalAction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    
    if not approval or approval.approver_id != current_user.id:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    approval.status = "rejected"
    approval.comment = action.comment
    
    doc = db.query(Document).filter(Document.id == approval.document_id).first()
    doc.status = "rework_chief"  # статус для доработки от начальника
    
    db.commit()
    
    return {"status": "rework_chief"}