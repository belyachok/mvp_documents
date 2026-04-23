from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse, HTMLResponse
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, Document, DocumentVersion, Template, AuditLog, Approval
from backend.auth import get_current_user
from backend.crypto_utils import encrypt_file, decrypt_file
import io
import mammoth
from docx import Document as DocxDocument
from bs4 import BeautifulSoup
from backend.schemas import HtmlContentSchema
from backend.schemas import SaveDocumentRequest, SaveHtmlRequest, ExportDocxRequest

router = APIRouter()

@router.get("/preview/{doc_id}")
def preview_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Просмотр документа в браузере (конвертируем DOCX в читаемый HTML)"""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Проверка прав по ролям
    can_view = False

    if current_user.role == "admin":
        can_view = True
    elif current_user.role == "employee":
        can_view = (doc.owner == current_user.username)
    elif current_user.role == "manager":
        approval = db.query(Approval).filter(
            Approval.document_id == doc.id,
            Approval.approver_id == current_user.id
        ).first()
        can_view = (approval is not None)
    elif current_user.role == "chief":
        can_view = (doc.status == "pending_chief")

    if not can_view:
        raise HTTPException(status_code=403, detail="Access denied")
    
    decrypted = decrypt_file(doc.encrypted_content)
    
    # Конвертируем DOCX в читаемый HTML с помощью python-docx
    try:
        docx_file = io.BytesIO(decrypted)
        document = DocxDocument(docx_file)
        
        html_parts = ['<div class="docx-viewer">']
        
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                html_parts.append('<p style="height: 10px;"></p>')
                continue
            
            # Определяем стиль параграфа
            style = paragraph.style.name.lower() if paragraph.style else ''
            
            if 'heading 1' in style or 'заголовок 1' in style:
                html_parts.append(f'<h1 style="text-align: center;">{escape_html(text)}</h1>')
            elif 'heading 2' in style or 'заголовок 2' in style:
                html_parts.append(f'<h2>{escape_html(text)}</h2>')
            elif text.isupper() and len(text) > 3:
                # Вероятно заголовок
                html_parts.append(f'<h3 style="text-align: center;">{escape_html(text)}</h3>')
            else:
                # Обычный параграф
                html_parts.append(f'<p>{escape_html(text)}</p>')
        
        # Обрабатываем таблицы
        for table in document.tables:
            html_parts.append('<table class="docx-table" border="1" style="border-collapse: collapse; width: 100%;">')
            for row in table.rows:
                html_parts.append('<tr>')
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    html_parts.append(f'<td style="border: 1px solid #ccc; padding: 8px;">{escape_html(cell_text)}</td>')
                html_parts.append('</tr>')
            html_parts.append('</table>')
            html_parts.append('<p style="height: 10px;"></p>')
        
        html_parts.append('</div>')
        html_content = ''.join(html_parts)
        
    except Exception as e:
        print(f"Conversion error: {e}")
        html_content = "<p>Не удалось преобразовать документ для просмотра</p>"
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="PREVIEW_DOCUMENT",
        details=f"Previewed document: {doc.title}"
    )
    db.add(audit)
    db.commit()
    
    return {
        "id": doc.id,
        "title": doc.title,
        "content": html_content,
        "version": doc.version,
        "status": doc.status
    }


def escape_html(text):
    """Экранирует HTML специальные символы"""
    if not text:
        return ""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;"))

@router.post("/preview/{doc_id}/save")
def save_edited_document(
    doc_id: int,
    data: SaveDocumentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    content = data.content
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Сохраняем старую версию
    old_version = DocumentVersion(
        document_id=doc.id,
        version=doc.version,
        encrypted_content=doc.encrypted_content,
        created_by=current_user.username
    )
    db.add(old_version)
    
    # Обновляем документ с новым содержимым
    new_content_bytes = content.encode('utf-8')
    doc.encrypted_content = encrypt_file(new_content_bytes)
    doc.version += 1
    from sqlalchemy.sql import func
    doc.updated_at = func.now()
    
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="EDIT_DOCUMENT",
        details=f"Edited document {doc.title} to version {doc.version}"
    )
    db.add(audit)
    db.commit()
    
    return {
        "status": "saved",
        "new_version": doc.version,
        "message": f"Документ сохранён как версия {doc.version}"
    }

@router.post("/upload")
def upload_document(
    title: str,
    file: UploadFile = File(...),
    template_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not file.filename.endswith('.docx'):
        raise HTTPException(status_code=400, detail="Только DOCX файлы разрешены")
    try:
        print(f"=== UPLOAD DEBUG ===")
        print(f"Title: {title}")
        print(f"File: {file.filename}")
        print(f"User: {current_user.username}")
        
        # Читаем и шифруем файл
        file_bytes = file.file.read()
        print(f"File size: {len(file_bytes)} bytes")
        
        encrypted_content = encrypt_file(file_bytes)
        print(f"Encrypted size: {len(encrypted_content)} bytes")
        
        # Создаем документ
        doc = Document(
            title=title,
            template_id=template_id,
            owner=current_user.username,
            version=1,
            status="draft",
            encrypted_content=encrypted_content
        )
        db.add(doc)
        db.commit()
        
        print(f"Document created with ID: {doc.id}")
        
        # Логирование
        audit = AuditLog(
            username=current_user.username,
            action="UPLOAD_DOCUMENT",
            details=f"Uploaded document: {title}"
        )
        db.add(audit)
        db.commit()
        
        return {"id": doc.id, "status": "created", "version": 1}
        
    except Exception as e:
        print(f"=== ERROR: {e} ===")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/")
def get_my_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    print(f"🔍 Запрос документов для пользователя: {current_user.username}")  # Отладка
    
    docs = db.query(Document).filter(Document.owner == current_user.username).all()
    
    print(f"📄 Найдено документов: {len(docs)}")  # Отладка
    
    return [
        {
            "id": d.id,
            "title": d.title,
            "version": d.version,
            "status": d.status,
            "created_at": d.created_at.isoformat()
        }
        for d in docs
    ]

@router.get("/download/{doc_id}")
def download_document(
    doc_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Скачать документ (поддерживает токен в URL)"""
    
    # Поддержка токена из URL
    current_user = None
    if token:
        from backend.auth import decode_token
        try:
            payload = decode_token(token)
            username = payload.get("sub")
            current_user = db.query(User).filter(User.username == username).first()
        except:
            pass
    
    # Если токен не передан или невалидный, пробуем стандартную авторизацию
    if not current_user:
        from backend.auth import get_current_user
        try:
            current_user = get_current_user(db=db)
        except:
            raise HTTPException(status_code=401, detail="Not authenticated")
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    decrypted = decrypt_file(doc.encrypted_content)
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="DOWNLOAD_DOCUMENT",
        details=f"Downloaded document: {doc.title} (id: {doc_id})"
    )
    db.add(audit)
    db.commit()
    
    # Правильное формирование имени файла с поддержкой UTF-8
    filename = f"{doc.title}.docx"
    # Кодируем имя файла для HTTP заголовка (RFC 5987)
    from urllib.parse import quote
    encoded_filename = quote(filename, encoding='utf-8')
    
    return StreamingResponse(
        io.BytesIO(decrypted),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"}
    )

@router.post("/{doc_id}/new-version")
def new_version(
    doc_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Сохраняем старую версию
    old_version = DocumentVersion(
        document_id=doc.id,
        version=doc.version,
        encrypted_content=doc.encrypted_content,
        created_by=current_user.username
    )
    db.add(old_version)
    
    # Обновляем документ
    file_bytes = file.file.read()
    doc.encrypted_content = encrypt_file(file_bytes)
    doc.version += 1
    from sqlalchemy.sql import func
    doc.updated_at = func.now()
    
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="NEW_VERSION",
        details=f"Created version {doc.version} of document {doc.title}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "version created", "new_version": doc.version}

@router.get("/edit/{doc_id}")
def edit_document_form(
    doc_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Открыть документ в HTML-редакторе"""
    
    # Авторизация
    current_user = None
    if token:
        from backend.auth import decode_token
        try:
            payload = decode_token(token)
            username = payload.get("sub")
            current_user = db.query(User).filter(User.username == username).first()
        except:
            pass
    
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    decrypted = decrypt_file(doc.encrypted_content)
    
    # Конвертируем DOCX в HTML с помощью python-docx
    try:
        docx_file = io.BytesIO(decrypted)
        document = DocxDocument(docx_file)
        
        html_parts = ['<div class="docx-editor">']
        
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                html_parts.append('<p style="height: 10px;"></p>')
                continue
            
            # Определяем стиль параграфа
            style = paragraph.style.name.lower() if paragraph.style else ''
            
            if 'heading 1' in style or 'заголовок 1' in style:
                html_parts.append(f'<h1 style="text-align: center;">{escape_html(text)}</h1>')
            elif 'heading 2' in style or 'заголовок 2' in style:
                html_parts.append(f'<h2>{escape_html(text)}</h2>')
            elif text.isupper() and len(text) > 3 and len(text) < 50:
                html_parts.append(f'<h3 style="text-align: center;">{escape_html(text)}</h3>')
            else:
                html_parts.append(f'<p>{escape_html(text)}</p>')
        
        # Обрабатываем таблицы
        for table in document.tables:
            html_parts.append('<table class="docx-table" border="1" style="border-collapse: collapse; width: 100%; margin: 15px 0;">')
            for row in table.rows:
                html_parts.append('<tr>')
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    html_parts.append(f'<td style="border: 1px solid #ccc; padding: 8px;">{escape_html(cell_text)}</td>')
                html_parts.append('</tr>')
            html_parts.append('</table>')
        
        html_parts.append('</div>')
        html_content = ''.join(html_parts)
        
    except Exception as e:
        print(f"Conversion error: {e}")
        html_content = "<p>Не удалось преобразовать документ для редактирования</p>"
    
    # Генерируем токен для передачи в редактор
    from backend.auth import create_token
    editor_token = create_token(current_user.username, current_user.role)
    
    return HTMLResponse(content=f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Редактор: {doc.title}</title>
        <link href="https://cdn.quilljs.com/1.3.6/quill.snow.css" rel="stylesheet">
        <link href="https://fonts.googleapis.com/css2?family=Times+New+Roman&display=swap" rel="stylesheet">
        <style>
            body {{
                margin: 0;
                padding: 20px;
                font-family: 'Times New Roman', 'Georgia', serif;
                background: #f5f5f5;
            }}
            .editor-container {{
                max-width: 900px;
                margin: 0 auto;
                background: white;
                box-shadow: 0 4px 20px rgba(0,0,0,0.1);
                border-radius: 8px;
                overflow: hidden;
            }}
            .editor-header {{
                background: #1a56db;
                color: white;
                padding: 15px 20px;
                border-bottom: 1px solid #e5e7eb;
            }}
            .editor-header h2 {{
                margin: 0;
                font-size: 18px;
                font-family: Arial, sans-serif;
            }}
            .status-bar {{
                background: #f0f0f0;
                padding: 10px 20px;
                font-size: 14px;
                color: #666;
                border-bottom: 1px solid #ddd;
                font-family: Arial, sans-serif;
            }}
            #editor {{
                height: 500px;
                background: white;
                font-family: 'Times New Roman', 'Georgia', serif;
                font-size: 14px;
                line-height: 1.5;
            }}
            .toolbar-container {{
                padding: 15px 20px;
                background: #f9fafb;
                border-top: 1px solid #e5e7eb;
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }}
            button {{
                padding: 8px 16px;
                border: none;
                border-radius: 6px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 500;
                transition: all 0.2s;
                font-family: Arial, sans-serif;
            }}
            .btn-primary {{
                background: #1a56db;
                color: white;
            }}
            .btn-primary:hover {{
                background: #1e429f;
            }}
            .btn-success {{
                background: #0e9f6e;
                color: white;
            }}
            .btn-success:hover {{
                background: #0a7a55;
            }}
            .btn-warning {{
                background: #e02424;
                color: white;
            }}
            .btn-warning:hover {{
                background: #c01a1a;
            }}
            .ql-container {{
                font-family: 'Times New Roman', 'Georgia', serif;
                font-size: 14px;
            }}
            .ql-editor {{
                padding: 30px;
                min-height: 400px;
            }}
            /* Стили для документа */
            .ql-editor h1 {{
                font-size: 20px;
                font-weight: bold;
                margin: 20px 0 10px;
                text-align: center;
            }}
            .ql-editor h2 {{
                font-size: 18px;
                font-weight: bold;
                margin: 15px 0 10px;
            }}
            .ql-editor h3 {{
                font-size: 16px;
                font-weight: bold;
                margin: 12px 0 8px;
                text-align: center;
            }}
            .ql-editor p {{
                margin: 8px 0;
            }}
            .ql-editor table {{
                margin: 15px 0;
                border-collapse: collapse;
                width: 100%;
            }}
            .ql-editor td {{
                border: 1px solid #ccc;
                padding: 8px;
            }}
        </style>
    </head>
    <body>
        <div class="editor-container">
            <div class="editor-header">
                <h2>Редактирование: {doc.title}</h2>
            </div>
            <div class="status-bar">
                <strong>Версия:</strong> {doc.version} | 
                <strong>Статус:</strong> {doc.status} |
                <strong>Документ:</strong> {doc.title}
            </div>
            
            <div id="editor">{html_content}</div>
            
            <div class="toolbar-container">
                <button onclick="saveDocument()" class="btn-primary">Сохранить</button>
            </div>
        </div>
        
        <script src="https://cdn.quilljs.com/1.3.6/quill.js"></script>
        <script>
            const AUTH_TOKEN = '{editor_token}';
            const DOC_ID = {doc_id};
            const DOC_TITLE = '{doc.title}';
            
            // Настройка тулбара Quill
            var toolbarOptions = [
                ['bold', 'italic', 'underline', 'strike'],
                ['blockquote', 'code-block'],
                [{{ 'header': 1 }}, {{ 'header': 2 }}, {{ 'header': 3 }}],
                [{{ 'list': 'ordered' }}, {{ 'list': 'bullet' }}],
                [{{ 'align': [] }}],
                ['clean']
            ];
            
            var quill = new Quill('#editor', {{
                theme: 'snow',
                placeholder: 'Введите текст документа...',
                modules: {{
                    toolbar: toolbarOptions
                }}
            }});
            
            async function saveDocument() {{
                const content = quill.root.innerHTML;
                
                const response = await fetch('/api/documents/preview/' + DOC_ID + '/save_html', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                        'Authorization': 'Bearer ' + AUTH_TOKEN
                    }},
                    body: JSON.stringify({{ html_content: content, title: DOC_TITLE }})
                }});
                
                if (response.ok) {{
                    alert('✅ Документ сохранён как новая версия!');
                    window.close();
                }} else {{
                    const error = await response.json();
                    alert('❌ Ошибка сохранения: ' + (error.detail || 'Неизвестная ошибка'));
                }}
            }}
            
            async function downloadAsDocx() {{
                const content = quill.root.innerHTML;
                const response = await fetch('/api/documents/preview/' + DOC_ID + '/export_docx', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                        'Authorization': 'Bearer ' + AUTH_TOKEN
                    }},
                    body: JSON.stringify({{ html_content: content }})
                }});
                
                if (response.ok) {{
                    const blob = await response.blob();
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = DOC_TITLE + '.docx';
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    window.URL.revokeObjectURL(url);
                    alert('✅ Скачивание начато');
                }} else {{
                    alert('❌ Ошибка скачивания');
                }}
            }}
        </script>
    </body>
    </html>
    """)

def escape_html(text):
    """Экранирует HTML специальные символы"""
    if not text:
        return ""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;"))


@router.post("/preview/{doc_id}/export_docx")
def export_to_docx(
    doc_id: int,
    data: ExportDocxRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    html_content = data.html_content
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Конвертируем HTML в DOCX
    docx_file = DocxDocument()
    soup = BeautifulSoup(html_content, 'html.parser')
    
    for element in soup.find_all(['p', 'h1', 'h2', 'h3', 'ul', 'ol']):
        if element.name == 'p':
            docx_file.add_paragraph(element.get_text())
        elif element.name in ['h1', 'h2', 'h3']:
            level = int(element.name[1])
            docx_file.add_heading(element.get_text(), level=level)
        elif element.name == 'ul':
            for li in element.find_all('li'):
                docx_file.add_paragraph(li.get_text(), style='List Bullet')
        elif element.name == 'ol':
            for li in element.find_all('li'):
                docx_file.add_paragraph(li.get_text(), style='List Number')
    
    # Сохраняем в байты
    docx_bytes = io.BytesIO()
    docx_file.save(docx_bytes)
    docx_bytes.seek(0)
    
    return StreamingResponse(
        docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={doc.title}_export.docx"}
    )

@router.post("/preview/{doc_id}/save_html")
def save_html_document(
    doc_id: int,
    data: SaveHtmlRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    html_content = data.html_content
    title = data.title
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc or doc.owner != current_user.username:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Конвертируем HTML в DOCX
    docx_file = DocxDocument()
    soup = BeautifulSoup(html_content, 'html.parser')
    
    for element in soup.find_all(['p', 'h1', 'h2', 'h3', 'ul', 'ol']):
        if element.name == 'p':
            docx_file.add_paragraph(element.get_text())
        elif element.name in ['h1', 'h2', 'h3']:
            level = int(element.name[1])
            docx_file.add_heading(element.get_text(), level=level)
        elif element.name == 'ul':
            for li in element.find_all('li'):
                docx_file.add_paragraph(li.get_text(), style='List Bullet')
        elif element.name == 'ol':
            for li in element.find_all('li'):
                docx_file.add_paragraph(li.get_text(), style='List Number')
    
    # Сохраняем в байты
    docx_bytes = io.BytesIO()
    docx_file.save(docx_bytes)
    docx_bytes.seek(0)
    
    # Сохраняем старую версию
    old_version = DocumentVersion(
        document_id=doc.id,
        version=doc.version,
        encrypted_content=doc.encrypted_content,
        created_by=current_user.username
    )
    db.add(old_version)
    
    # Обновляем документ
    doc.encrypted_content = encrypt_file(docx_bytes.getvalue())
    doc.version += 1
    if title:
        doc.title = title
    
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="EDIT_DOCUMENT_HTML",
        details=f"Edited document {doc.title} to version {doc.version}"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "saved", "new_version": doc.version}

@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удалить документ (только владелец или админ)"""
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Проверка прав: владелец или админ
    if doc.owner != current_user.username and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Удаляем все версии документа
    versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc_id).all()
    for version in versions:
        db.delete(version)
    
    # Удаляем сам документ
    db.delete(doc)
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="DELETE_DOCUMENT",
        details=f"Deleted document: {doc.title} (id: {doc_id})"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "deleted", "message": f"Документ '{doc.title}' удалён"}