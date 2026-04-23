// Переменные
let currentViewDocId = null;
let currentViewDocTitle = null;

// ==================== ОСНОВНЫЕ ФУНКЦИИ ====================

async function refreshDocuments() {
    const container = document.getElementById('documents-list');
    container.innerHTML = '<div class="loading-state"><i class="fas fa-spinner fa-spin"></i><p>Загрузка документов...</p></div>';
    
    if (!authToken) {
        container.innerHTML = '<div class="empty-state">Нет авторизации</div>';
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/documents/`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const documents = await response.json();
        
        if (documents.length === 0) {
            container.innerHTML = `<div class="empty-state">
                <i class="fas fa-inbox"></i>
                <h3>Нет документов</h3>
                <p>У вас пока нет загруженных документов</p>
                <button onclick="showTab('upload')" class="btn-primary">Загрузить первый документ</button>
            </div>`;
            return;
        }
        
        container.innerHTML = documents.map(doc => renderDocumentCard(doc)).join('');
        
        const docsCount = document.getElementById('docs-count');
        if (docsCount) docsCount.textContent = documents.length;
        
    } catch (error) {
        console.error('Error loading documents:', error);
        container.innerHTML = `<div class="empty-state">
            <i class="fas fa-exclamation-triangle"></i>
            <p>Ошибка загрузки документов</p>
        </div>`;
    }
}

// ==================== КАРТОЧКА ДОКУМЕНТА ====================

function renderDocumentCard(doc) {
    const userRole = getUserRole();
    let statusButtons = '';
    
    // Логика для СОТРУДНИКА (employee)
    if (userRole === 'employee') {
        if (doc.status === 'draft') {
            statusButtons = `<button onclick="sendForApproval(${doc.id})" class="btn-primary"><i class="fas fa-paper-plane"></i> Отправить</button>`;
        } 
        else if (doc.status === 'pending') {
            statusButtons = `<button disabled class="btn-disabled"><i class="fas fa-hourglass-half"></i> На согласовании</button>`;
        } 
        else if (doc.status === 'rework') {
            // На доработке → можно отправить повторно
            statusButtons = `<button onclick="sendForApproval(${doc.id})" class="btn-warning"><i class="fas fa-redo"></i> Отправить повторно</button>`;
        } 
        else if (doc.status === 'rejected') {
            // Отклонён → можно отправить повторно
            statusButtons = `<button onclick="sendForApproval(${doc.id})" class="btn-warning"><i class="fas fa-redo"></i> Отправить повторно</button>`;
        } 
        else if (doc.status === 'approved_by_manager') {
            statusButtons = `<button onclick="sendToChief(${doc.id})" class="btn-success"><i class="fas fa-paper-plane"></i> Отправить начальнику</button>`;
        } 
        else if (doc.status === 'pending_chief') {
            statusButtons = `<button disabled class="btn-disabled"><i class="fas fa-hourglass-half"></i> На подписи у начальника</button>`;
        } 
        else if (doc.status === 'signed') {
            statusButtons = `<button disabled class="btn-disabled"><i class="fas fa-check-circle"></i> Подписан ЭЦП</button>`;
        }
    }
    
    // Логика для РУКОВОДИТЕЛЯ (manager) - только просмотр
    else if (userRole === 'manager') {
        statusButtons = `<button disabled class="btn-disabled"><i class="fas fa-eye"></i> Только просмотр</button>`;
    }
    
    // Логика для НАЧАЛЬНИКА (chief) - только просмотр
    else if (userRole === 'chief') {
        statusButtons = `<button disabled class="btn-disabled"><i class="fas fa-eye"></i> Только просмотр</button>`;
    }
    
    return `
        <div class="document-card">
            <h4>${escapeHtml(doc.title)}</h4>
            <div class="document-meta">
                <span><i class="fas fa-code-branch"></i> Версия: v${doc.version}</span>
                <span class="status-badge status-${doc.status}">${getStatusText(doc.status)}</span>
            </div>
            <div class="document-meta">
                <i class="fas fa-calendar"></i> Создан: ${new Date(doc.created_at).toLocaleDateString()}
            </div>
            
            <div class="card-actions-row">
                <button onclick="viewDocument(${doc.id})" class="btn-outline">
                    <i class="fas fa-eye"></i> Просмотр
                </button>
                <button onclick="openEditor(${doc.id})" class="btn-outline">
                    <i class="fas fa-edit"></i> Редактировать
                </button>
                <button onclick="downloadDocument(${doc.id})" class="btn-outline">
                    <i class="fas fa-download"></i> Скачать
                </button>
            </div>
            
            <div class="card-actions-row">
                <button onclick="deleteDocument(${doc.id}, '${escapeHtml(doc.title)}')" class="btn-danger">
                    <i class="fas fa-trash"></i> Удалить
                </button>
                ${statusButtons}
            </div>
        </div>
    `;
}


async function sendToChief(docId) {
    try {
        const response = await fetch(`${API_BASE}/approvals/${docId}/send_to_chief`, {
            method: 'POST',
            headers: { 
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            showToast('Документ отправлен начальнику на подпись', 'success');
            refreshDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка отправки', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}
// ==================== ПРОСМОТР ДОКУМЕНТА (МОДАЛЬНОЕ ОКНО) ====================

async function viewDocument(docId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    
    currentViewDocId = docId;
    
    try {
        const response = await fetch(`${API_BASE}/documents/preview/${docId}`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            const doc = await response.json();
            currentViewDocTitle = doc.title;
            
            document.getElementById('view-doc-title').textContent = doc.title;
            document.getElementById('view-doc-version').textContent = doc.version;
            document.getElementById('view-doc-status').textContent = getStatusText(doc.status);
            
            // Отображаем содержимое (поддерживает HTML)
            const contentDiv = document.getElementById('view-doc-content');
            // Вместо этого:
            if (doc.content && (doc.content.includes('<p>') || doc.content.includes('<div>'))) {
                contentDiv.innerHTML = doc.content;
            } else {
                contentDiv.innerHTML = `<pre>${escapeHtml(doc.content)}</pre>`;
            }

            // Используйте это (всегда как HTML):
            contentDiv.innerHTML = doc.content || '<p>Нет содержимого</p>';
            
            document.getElementById('view-modal').style.display = 'flex';
        } else {
            showToast('Ошибка загрузки документа', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

function closeViewModal() {
    document.getElementById('view-modal').style.display = 'none';
    currentViewDocId = null;
}

function downloadFromView() {
    if (currentViewDocId) {
        downloadDocument(currentViewDocId);
    }
}

// ==================== РЕДАКТИРОВАНИЕ ДОКУМЕНТА (НОВОЕ ОКНО) ====================

function openEditor(docId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    const url = `${API_BASE}/documents/edit/${docId}?token=${authToken}`;
    window.open(url, '_blank', 'width=1200,height=800');
}

// ==================== СКАЧИВАНИЕ ====================

async function downloadDocument(docId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    window.open(`${API_BASE}/documents/download/${docId}?token=${authToken}`, '_blank');
    showToast('Скачивание начато', 'success');
}

// ==================== ОТПРАВКА НА СОГЛАСОВАНИЕ ====================

async function sendForApproval(docId) {
    try {
        const response = await fetch(`${API_BASE}/approvals/${docId}/send?approver_username=manager`, {
            method: 'POST',
            headers: { 
                'Authorization': `Bearer ${authToken}`
                // НЕ ставьте Content-Type
            }
            // НЕ ставьте body
        });
        
        if (response.ok) {
            showToast('Документ отправлен руководителю', 'success');
            refreshDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка отправки', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

// ==================== ПОДПИСЬ ====================

async function signDocument(docId) {
    showToast('Функция ЭЦП в разработке', 'info');
}

// ==================== ЗАГРУЗКА ДОКУМЕНТА ====================

document.getElementById('upload-doc-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const title = document.getElementById('doc-title').value;
    const file = document.getElementById('doc-file').files[0];
    
    if (!title || !file) {
        showToast('Заполните все поля', 'error');
        return;
    }
    
    if (!file.name.endsWith('.docx')) {
        showToast('Можно загружать только DOCX файлы', 'error');
        return;
    }

    if (!authToken) {
        showToast('Нет авторизации', 'error');
        logout();
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    // Показываем индикатор загрузки
    const uploadBtn = document.getElementById('upload-btn');
    const originalText = uploadBtn.innerHTML;
    uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Загрузка...';
    uploadBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_BASE}/documents/upload?title=${encodeURIComponent(title)}`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${authToken}` },
            body: formData
        });
        
        if (response.ok) {
            showToast('Документ успешно загружен', 'success');
            document.getElementById('upload-doc-form').reset();
            clearSelectedFile();
            refreshDocuments();
            // Переключаемся на вкладку "Мои документы"
            setTimeout(() => showTab('documents'), 1000);
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка загрузки', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    } finally {
        uploadBtn.innerHTML = originalText;
        uploadBtn.disabled = false;
    }
});
// ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

function getStatusText(status) {
    const statuses = {
        'draft': 'Черновик',
        'pending': 'На согласовании у руководителя',
        'rework': 'На доработке (от руководителя)',
        'rework_chief': 'На доработке (от начальника)',
        'approved_by_manager': 'Согласован руководителем',
        'pending_chief': 'На подписи у начальника',
        'rejected': 'Отклонён',
        'signed': 'Подписан ЭЦП'
    };
    return statuses[status] || status;
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
// Удалить документ
async function deleteDocument(docId, docTitle) {
    const confirmed = confirm(`Вы уверены, что хотите удалить документ "${docTitle}"?\n\nЭто действие нельзя отменить.`);
    
    if (!confirmed) return;
    
    try {
        const response = await fetch(`${API_BASE}/documents/${docId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            showToast(`Документ "${docTitle}" удалён`, 'success');
            // Принудительно обновляем список
            await refreshDocuments();
            // И обновляем счётчик в сайдбаре
            const docsCount = document.getElementById('docs-count');
            if (docsCount) {
                const count = await getDocumentsCount();
                docsCount.textContent = count;
            }
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

// Функция для отображения выбранного файла
function displaySelectedFile(file) {
    const fileInfo = document.getElementById('selected-file-info');
    const fileName = document.getElementById('selected-file-name');
    const fileSize = document.getElementById('selected-file-size');
    const uploadBtn = document.getElementById('upload-btn');
    
    if (file) {
        // Форматируем размер файла
        let sizeText = '';
        if (file.size < 1024) {
            sizeText = `${file.size} Б`;
        } else if (file.size < 1024 * 1024) {
            sizeText = `${(file.size / 1024).toFixed(1)} КБ`;
        } else {
            sizeText = `${(file.size / (1024 * 1024)).toFixed(1)} МБ`;
        }
        
        fileName.textContent = file.name;
        fileSize.textContent = sizeText;
        fileInfo.style.display = 'flex';
        uploadBtn.disabled = false;
    } else {
        fileInfo.style.display = 'none';
        uploadBtn.disabled = true;
    }
}

// Очистить выбранный файл
function clearSelectedFile() {
    const fileInput = document.getElementById('doc-file');
    fileInput.value = '';
    displaySelectedFile(null);
    const uploadArea = document.getElementById('file-upload-area');
    if (uploadArea) uploadArea.style.display = 'flex';
}

// Инициализация загрузки файлов (drag & drop + выбор)
function initFileUpload() {
    const dropZone = document.getElementById('file-upload-area');
    const fileInput = document.getElementById('doc-file');
    const titleInput = document.getElementById('doc-title');
    const uploadBtn = document.getElementById('upload-btn');
    
    if (!dropZone) return;
    
    // Клик по области для выбора файла
    dropZone.addEventListener('click', () => {
        fileInput.click();
    });
    
    // Выбор файла через диалог
    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file && file.name.endsWith('.docx')) {
            validateDocumentFile(file);
            // Автоматически заполняем название из имени файла (без расширения)
            if (!titleInput.value) {
                titleInput.value = file.name.replace('.docx', '');
            }
        } else if (file) {
            showToast('Можно загружать только DOCX файлы', 'error');
            fileInput.value = '';
        }
    });
    
    // Drag & drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#1a56db';
        dropZone.style.background = '#eff6ff';
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.style.borderColor = '#d1d5db';
        dropZone.style.background = '';
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#d1d5db';
        dropZone.style.background = '';
        
        const file = e.dataTransfer.files[0];
        if (file && file.name.endsWith('.docx')) {
            fileInput.files = e.dataTransfer.files;
            validateDocumentFile(file);
            if (!titleInput.value) {
                titleInput.value = file.name.replace('.docx', '');
            }
        } else if (file) {
            showToast('Можно загружать только DOCX файлы', 'error');
        }
    });
}

// Вызываем инициализацию после загрузки страницы
document.addEventListener('DOMContentLoaded', () => {
    initFileUpload();
});

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' Б';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ';
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ';
}

function validateDocumentFile(file) {
    if (!file.name.endsWith('.docx')) {
        showToast('Можно загружать только DOCX файлы', 'error');
        return false;
    }
    
    const fileInfo = document.getElementById('selected-file-info');
    const fileName = document.getElementById('selected-file-name');
    const fileSize = document.getElementById('selected-file-size');
    const uploadArea = document.getElementById('file-upload-area');
    const titleInput = document.getElementById('doc-title');
    const uploadBtn = document.getElementById('upload-btn');
    
    if (fileName) fileName.textContent = file.name;
    if (fileSize) fileSize.textContent = formatFileSize(file.size);
    
    if (fileInfo) fileInfo.style.display = 'flex';
    if (uploadArea) uploadArea.style.display = 'none';
    
    // Автоматически заполняем название из имени файла (без расширения)
    if (titleInput && !titleInput.value) {
        titleInput.value = file.name.replace('.docx', '');
    }
    
    // Активируем кнопку загрузки
    if (uploadBtn) uploadBtn.disabled = false;
    
    return true;
}