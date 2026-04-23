from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request, Form
from fastapi.responses import StreamingResponse, HTMLResponse
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import User, Template, AuditLog, Document as DB_Document, DocumentVersion
from backend.auth import get_current_user
from backend.crypto_utils import encrypt_file, decrypt_file
import io
import mammoth
from docx import Document as DocxDocument
from bs4 import BeautifulSoup

router = APIRouter()
def escape_html(text):
    """Экранирует HTML специальные символы"""
    if not text:
        return ""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;"))

# ==================== ГЛАВНЫЕ МАРШРУТЫ ====================

@router.get("/")
def get_templates(
    db: Session = Depends(get_db)
):
    """Получить список всех шаблонов"""
    templates = db.query(Template).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "filename": t.filename,
            "created_by": t.created_by,
            "created_at": t.created_at.isoformat()
        }
        for t in templates
    ]


@router.post("/upload")
def upload_template(
    name: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Загрузить новый шаблон"""
    if not file.filename.endswith('.docx'):
        raise HTTPException(status_code=400, detail="Только DOCX файлы разрешены")
    
    file_bytes = file.file.read()
    encrypted = encrypt_file(file_bytes)
    
    template = Template(
        name=name,
        filename=file.filename,
        encrypted_content=encrypted,
        created_by=current_user.username
    )
    db.add(template)
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="UPLOAD_TEMPLATE",
        details=f"Uploaded template: {name}"
    )
    db.add(audit)
    db.commit()
    
    return {"id": template.id, "status": "template created"}



@router.get("/download/{template_id}")
def download_template(
    template_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Скачать шаблон (поддерживает токен в URL)"""
    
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
        from backend.auth import get_current_user
        try:
            current_user = get_current_user(db=db)
        except:
            raise HTTPException(status_code=401, detail="Not authenticated")
    
    template = db.query(Template).filter(Template.id == template_id).first()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    decrypted = decrypt_file(template.encrypted_content)
    
    audit = AuditLog(
        username=current_user.username,
        action="DOWNLOAD_TEMPLATE",
        details=f"Downloaded template: {template.name}"
    )
    db.add(audit)
    db.commit()
    
    # Правильное формирование имени файла с поддержкой UTF-8
    from urllib.parse import quote
    encoded_filename = quote(template.filename, encoding='utf-8')
    
    return StreamingResponse(
        io.BytesIO(decrypted),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"}
    )


@router.get("/preview/{template_id}")
def preview_template(
    template_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Просмотр шаблона в браузере (как у документов)"""
    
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
        from backend.auth import get_current_user
        try:
            current_user = get_current_user(db=db)
        except:
            raise HTTPException(status_code=401, detail="Not authenticated")
    
    template = db.query(Template).filter(Template.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    decrypted = decrypt_file(template.encrypted_content)
    
    # Конвертируем DOCX в HTML с помощью python-docx
    try:
        docx_file = io.BytesIO(decrypted)
        document = DocxDocument(docx_file)
        
        html_parts = ['<div class="docx-viewer">']
        
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                html_parts.append('<p style="height: 10px;"></p>')
                continue
            
            style = paragraph.style.name.lower() if paragraph.style else ''
            
            if 'heading 1' in style or 'заголовок 1' in style:
                html_parts.append(f'<h1 style="text-align: center;">{escape_html(text)}</h1>')
            elif 'heading 2' in style or 'заголовок 2' in style:
                html_parts.append(f'<h2>{escape_html(text)}</h2>')
            elif text.isupper() and len(text) > 3:
                html_parts.append(f'<h3 style="text-align: center;">{escape_html(text)}</h3>')
            else:
                html_parts.append(f'<p>{escape_html(text)}</p>')
        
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
        html_content = "<p>Не удалось преобразовать шаблон для просмотра</p>"
    
    return {
        "id": template.id,
        "name": template.name,
        "content": html_content,
        "filename": template.filename,
        "created_by": template.created_by
    }

@router.get("/edit/{template_id}")
def edit_template_form(
    template_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Открыть шаблон в HTML-редакторе (как у документов)"""
    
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
    
    template = db.query(Template).filter(Template.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    decrypted = decrypt_file(template.encrypted_content)
    
    # Конвертируем DOCX в HTML с помощью python-docx (как в документах)
    try:
        docx_file = io.BytesIO(decrypted)
        document = DocxDocument(docx_file)
        
        html_parts = ['<div class="docx-editor">']
        
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                html_parts.append('<p style="height: 10px;"></p>')
                continue
            
            style = paragraph.style.name.lower() if paragraph.style else ''
            
            if 'heading 1' in style or 'заголовок 1' in style:
                html_parts.append(f'<h1 style="text-align: center;">{escape_html(text)}</h1>')
            elif 'heading 2' in style or 'заголовок 2' in style:
                html_parts.append(f'<h2>{escape_html(text)}</h2>')
            elif text.isupper() and len(text) > 3 and len(text) < 50:
                html_parts.append(f'<h3 style="text-align: center;">{escape_html(text)}</h3>')
            else:
                html_parts.append(f'<p>{escape_html(text)}</p>')
        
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
        html_content = "<p>Не удалось преобразовать шаблон для редактирования</p>"
    
    from backend.auth import create_token
    editor_token = create_token(current_user.username, current_user.role)
    
    return HTMLResponse(content=f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Редактор шаблона: {template.name}</title>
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
                justify-content: center;
            }}
            button {{
                padding: 10px 24px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
                font-weight: 500;
                transition: all 0.2s;
                font-family: Arial, sans-serif;
            }}
            .btn-primary {{
                background: #9ca3af;
                color: white;
            }}
            .btn-primary:hover {{
                background: #6b7280;
            }}
            .btn-success {{
                background: #0e9f6e;
                color: white;
            }}
            .btn-success:hover {{
                background: #0a7a55;
            }}
            .ql-container {{
                font-family: 'Times New Roman', 'Georgia', serif;
                font-size: 14px;
            }}
            .ql-editor {{
                padding: 30px;
                min-height: 400px;
            }}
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
                <h2>Редактирование шаблона: {template.name}</h2>
            </div>
            <div class="status-bar">
                <strong>Автор:</strong> {template.created_by} | 
                <strong>Файл:</strong> {template.filename}
            </div>
            
            <div id="editor">{html_content}</div>
            
            <div class="toolbar-container">
                <button onclick="saveAsNewTemplate()" class="btn-primary">💾 Сохранить как новый шаблон</button>
                <button onclick="saveAsDocument()" class="btn-success">📄 Сохранить в документы</button>
            </div>
        </div>
        
        <script src="https://cdn.quilljs.com/1.3.6/quill.js"></script>
        <script>
            const AUTH_TOKEN = '{editor_token}';
            const TEMPLATE_ID = {template_id};
            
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
                placeholder: 'Введите текст шаблона...',
                modules: {{ toolbar: toolbarOptions }}
            }});
            
            async function saveAsNewTemplate() {{
                const content = quill.root.innerHTML;
                const name = prompt('Введите название нового шаблона:', 'Мой шаблон');
                if (!name) return;
                
                const response = await fetch('/api/templates/preview/' + TEMPLATE_ID + '/save_as_template', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                        'Authorization': 'Bearer ' + AUTH_TOKEN
                    }},
                    body: JSON.stringify({{ html_content: content, name: name }})
                }});
                
                if (response.ok) {{
                    alert('✅ Шаблон сохранён!');
                    window.close();
                }} else {{
                    const err = await response.json();
                    alert('❌ Ошибка: ' + (err.detail || 'Неизвестная ошибка'));
                }}
            }}
            
            async function saveAsDocument() {{
                const content = quill.root.innerHTML;
                const title = prompt('Введите название документа:', 'Документ из шаблона');
                if (!title) return;
                
                const response = await fetch('/api/templates/preview/' + TEMPLATE_ID + '/save_as_document', {{
                    method: 'POST',
                    headers: {{
                        'Content-Type': 'application/json',
                        'Authorization': 'Bearer ' + AUTH_TOKEN
                    }},
                    body: JSON.stringify({{ html_content: content, title: title }})
                }});
                
                if (response.ok) {{
                    alert('✅ Документ создан!');
                    window.close();
                }} else {{
                    const err = await response.json();
                    alert('❌ Ошибка: ' + (err.detail || 'Неизвестная ошибка'));
                }}
            }}
        </script>
    </body>
    </html>
    """)
@router.post("/preview/{template_id}/save_as_template")
async def save_as_new_template(
    template_id: int,
    request_data: dict,
    request: Request,
    db: Session = Depends(get_db)
):
    """Сохранить отредактированный шаблон как новый шаблон"""
    
    # Получаем токен из заголовка Authorization
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.replace("Bearer ", "")
    
    # Авторизация через токен
    current_user = None
    if token:
        from backend.auth import decode_token
        try:
            payload = decode_token(token)
            username = payload.get("sub")
            current_user = db.query(User).filter(User.username == username).first()
        except Exception as e:
            print(f"Token error: {e}")
    
    if not current_user:
        raise HTTPException(status_code=401, detail="User not found")
    
    html_content = request_data.get("html_content", "")
    new_name = request_data.get("name", "")
    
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
    
    docx_bytes = io.BytesIO()
    docx_file.save(docx_bytes)
    docx_bytes.seek(0)
    
    # Создаём новый шаблон
    new_template = Template(
        name=new_name or f"Копия шаблона",
        filename=f"{new_name or 'template'}.docx",
        encrypted_content=encrypt_file(docx_bytes.getvalue()),
        created_by=current_user.username
    )
    db.add(new_template)
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="CREATE_TEMPLATE_FROM_TEMPLATE",
        details=f"Created new template '{new_template.name}'"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "created", "id": new_template.id, "name": new_template.name}


@router.post("/preview/{template_id}/save_as_document")
async def save_template_as_document(
    template_id: int,
    request_data: dict,
    request: Request,
    db: Session = Depends(get_db)
):
    """Сохранить отредактированный шаблон как документ"""
    
    # Получаем токен из заголовка Authorization
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.replace("Bearer ", "")
    
    # Авторизация через токен
    current_user = None
    if token:
        from backend.auth import decode_token
        try:
            payload = decode_token(token)
            username = payload.get("sub")
            current_user = db.query(User).filter(User.username == username).first()
        except Exception as e:
            print(f"Token error: {e}")
    
    if not current_user:
        raise HTTPException(status_code=401, detail="User not found")
    
    html_content = request_data.get("html_content", "")
    doc_title = request_data.get("title", "")
    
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
    
    docx_bytes = io.BytesIO()
    docx_file.save(docx_bytes)
    docx_bytes.seek(0)
    
    # Создаём новый документ
    new_doc = DB_Document(
        title=doc_title or f"Документ из шаблона",
        owner=current_user.username,
        version=1,
        status="draft",
        encrypted_content=encrypt_file(docx_bytes.getvalue())
    )
    db.add(new_doc)
    db.commit()
    
    audit = AuditLog(
        username=current_user.username,
        action="CREATE_DOCUMENT_FROM_TEMPLATE",
        details=f"Created document '{new_doc.title}'"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "created", "id": new_doc.id, "title": new_doc.title}


# ==================== ДОЛЖЕН БЫТЬ ПОСЛЕДНИМ ====================
@router.get("/{template_id}")
def get_template(
    template_id: int,
    token: str = None,
    db: Session = Depends(get_db)
):
    """Получить информацию о шаблоне"""
    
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
        from backend.auth import get_current_user
        try:
            current_user = get_current_user(db=db)
        except:
            raise HTTPException(status_code=401, detail="Not authenticated")
    
    template = db.query(Template).filter(Template.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    return {
        "id": template.id,
        "name": template.name,
        "filename": template.filename,
        "created_by": template.created_by,
        "created_at": template.created_at.isoformat()
    }

@router.delete("/{template_id}")
def delete_template(  
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Удалить шаблон (только создатель или админ)"""
    
    template = db.query(Template).filter(Template.id == template_id).first()
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Проверка прав
    if template.created_by != current_user.username and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    db.delete(template)
    db.commit()
    
    # Логирование
    audit = AuditLog(
        username=current_user.username,
        action="DELETE_TEMPLATE",
        details=f"Deleted template: {template.name} (id: {template_id})"
    )
    db.add(audit)
    db.commit()
    
    return {"status": "deleted", "message": f"Шаблон '{template.name}' удалён"}



