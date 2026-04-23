from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    username: str
    password: str
    email: EmailStr

class UserLogin(BaseModel):
    username: str
    password: str

class HtmlContentSchema(BaseModel):
    html_content: str
    title: Optional[str] = None

class SaveDocumentRequest(BaseModel):
    content: str

class SaveHtmlRequest(BaseModel):
    html_content: str
    title: Optional[str] = None

class ExportDocxRequest(BaseModel):
    html_content: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str

class TemplateCreate(BaseModel):
    name: str
    description: Optional[str] = None

class TemplateResponse(BaseModel):
    id: int
    name: str
    filename: str
    description: Optional[str]
    created_by: str
    created_at: datetime

class DocumentCreate(BaseModel):
    title: str
    template_id: Optional[int] = None

class DocumentResponse(BaseModel):
    id: int
    title: str
    template_id: Optional[int]
    owner: str
    version: int
    status: str
    created_at: datetime

class ApprovalAction(BaseModel):
    comment: Optional[str] = None