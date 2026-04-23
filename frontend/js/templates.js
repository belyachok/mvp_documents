// ==================== ЗАГРУЗКА ШАБЛОНОВ ====================

async function refreshTemplates() {
    const container = document.getElementById('templates-list');
    container.innerHTML = '<div class="loading-state"><i class="fas fa-spinner fa-spin"></i><p>Загрузка шаблонов...</p></div>';
    
    if (!authToken) {
        container.innerHTML = '<div class="empty-state">Нет авторизации</div>';
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/templates/`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        const templates = await response.json();
        
        if (templates.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-copy"></i>
                    <h3>Нет шаблонов</h3>
                    <p>Шаблоны документов пока не добавлены</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = templates.map(tpl => renderTemplateCard(tpl)).join('');
        
    } catch (error) {
        console.error('Error loading templates:', error);
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><p>Ошибка загрузки шаблонов</p></div>';
    }
}

// ==================== КАРТОЧКА ШАБЛОНА ====================

function renderTemplateCard(tpl) {
    return `
        <div class="document-card">
            <h4><i class="fas fa-file-word"></i> ${escapeHtml(tpl.name)}</h4>
            <div class="document-meta">
                <span><i class="fas fa-user"></i> ${escapeHtml(tpl.created_by)}</span>
                <span><i class="fas fa-calendar"></i> ${new Date(tpl.created_at).toLocaleDateString()}</span>
            </div>
            <div class="document-meta">
                <i class="fas fa-file"></i> ${escapeHtml(tpl.filename)}
            </div>
            
            <!-- Первый ряд: основные действия -->
            <div class="card-actions-row">
                <button onclick="viewTemplate(${tpl.id})" class="btn-outline" title="Просмотр">
                    <i class="fas fa-eye"></i> Просмотр
                </button>
                <button onclick="editTemplate(${tpl.id})" class="btn-outline" title="Редактировать">
                    <i class="fas fa-edit"></i> Редактировать
                </button>
                <button onclick="downloadTemplate(${tpl.id})" class="btn-outline" title="Скачать">
                    <i class="fas fa-download"></i> Скачать
                </button>
            </div>
            
            <!-- Второй ряд: дополнительные действия -->
            <div class="card-actions-row">
                <button onclick="deleteTemplate(${tpl.id}, '${escapeHtml(tpl.name)}')" class="btn-danger" title="Удалить">
                    <i class="fas fa-trash"></i> Удалить
                </button>
            </div>
        </div>
    `;
}

// ==================== ПРОСМОТР ШАБЛОНА ====================

async function viewTemplate(templateId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/templates/preview/${templateId}?token=${authToken}`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            const template = await response.json();
            
            // Создаём модальное окно для просмотра
            const modalHtml = `
                <div id="view-template-modal" class="modal" style="display:flex">
                    <div class="modal-container modal-large">
                        <div class="modal-header">
                            <h3><i class="fas fa-copy"></i> ${escapeHtml(template.name)}</h3>
                            <button class="modal-close" onclick="closeViewTemplateModal()">&times;</button>
                        </div>
                        <div class="modal-body">
                            <div class="doc-info">
                                <span>Автор: ${escapeHtml(template.created_by)}</span>
                                <span>Файл: ${escapeHtml(template.filename)}</span>
                            </div>
                            <div class="document-viewer docx-viewer">
                                ${template.content || '<p>Нет содержимого</p>'}
                            </div>
                        </div>
                        <div class="modal-footer">
                            <button onclick="closeViewTemplateModal()" class="btn-outline">Закрыть</button>
                            <button onclick="downloadTemplate(${templateId}); closeViewTemplateModal()" class="btn-primary"> Скачать</button>
                        </div>
                    </div>
                </div>
            `;
            
            // Удаляем старый модал если есть
            const oldModal = document.getElementById('view-template-modal');
            if (oldModal) oldModal.remove();
            
            // Добавляем новый
            document.body.insertAdjacentHTML('beforeend', modalHtml);
            
        } else {
            showToast('Ошибка загрузки шаблона', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

function closeViewTemplateModal() {
    const modal = document.getElementById('view-template-modal');
    if (modal) modal.remove();
}

// ==================== РЕДАКТИРОВАНИЕ ШАБЛОНА ====================

function editTemplate(templateId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    const url = `${API_BASE}/templates/edit/${templateId}?token=${authToken}`;
    window.open(url, '_blank', 'width=1200,height=800');
}

// ==================== СКАЧИВАНИЕ ШАБЛОНА ====================

async function downloadTemplate(templateId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    window.open(`${API_BASE}/templates/download/${templateId}?token=${authToken}`, '_blank');
    showToast('Скачивание начато', 'success');
}

// ==================== УДАЛЕНИЕ ШАБЛОНА ====================

async function deleteTemplate(templateId, templateName) {
    const confirmed = confirm(`Вы уверены, что хотите удалить шаблон "${templateName}"?\n\nЭто действие нельзя отменить.`);
    
    if (!confirmed) return;
    
    try {
        const response = await fetch(`${API_BASE}/templates/${templateId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            showToast(`Шаблон "${templateName}" удалён`, 'success');
            refreshTemplates();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка удаления', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

// ==================== СОЗДАТЬ ДОКУМЕНТ ИЗ ШАБЛОНА ====================

async function createDocumentFromTemplate(templateId) {
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    
    // Открываем редактор шаблона с возможностью сохранить как документ
    const url = `${API_BASE}/templates/edit/${templateId}?token=${authToken}&mode=document`;
    window.open(url, '_blank', 'width=1200,height=800');
}

// ==================== ВСПОМОГАТЕЛЬНЫЕ ====================

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Настройка загрузки шаблона
function setupTemplateUpload() {
    const uploadArea = document.getElementById('template-file-upload-area');
    const fileInput = document.getElementById('template-file');
    const uploadBtn = document.getElementById('upload-template-btn');
    const titleInput = document.getElementById('template-title');
    
    if (!uploadArea || !fileInput) return;
    
    // Клик по области загрузки
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });
    
    // Обработка выбора файла
    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            validateTemplateFile(file);
            checkTemplateForm();
        } else {
            if (uploadBtn) uploadBtn.disabled = true;
        }
    });
    
    // Проверка формы (название + файл)
    function checkTemplateForm() {
        const title = titleInput.value.trim();
        const hasFile = fileInput.files && fileInput.files[0];
        if (uploadBtn) {
            uploadBtn.disabled = !(title && hasFile);
        }
    }
    
    titleInput.addEventListener('input', checkTemplateForm);
    
    // Drag & drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file && file.name.endsWith('.docx')) {
            fileInput.files = e.dataTransfer.files;
            validateTemplateFile(file);
            checkTemplateForm();
        } else {
            showToast('Пожалуйста, выберите файл в формате .docx', 'error');
        }
    });
}

function validateTemplateFile(file) {
    if (!file.name.endsWith('.docx')) {
        showToast('Пожалуйста, выберите файл в формате .docx', 'error');
        return false;
    }
    
    const fileInfo = document.getElementById('template-selected-file-info');
    const fileName = document.getElementById('template-selected-file-name');
    const fileSize = document.getElementById('template-selected-file-size');
    const uploadArea = document.getElementById('template-file-upload-area');
    const titleInput = document.getElementById('template-title');
    
    if (fileName) fileName.textContent = file.name;
    if (fileSize) fileSize.textContent = formatFileSize(file.size);
    
    if (fileInfo) fileInfo.style.display = 'flex';
    if (uploadArea) uploadArea.style.display = 'none';
    
    // ДОБАВЬТЕ ЭТОТ БЛОК - автоматическое заполнение названия
    if (titleInput && !titleInput.value) {
        let nameWithoutExt = file.name.replace('.docx', '');
        nameWithoutExt = nameWithoutExt.replace(/_/g, ' ');
        titleInput.value = nameWithoutExt;
        // Триггерим событие input для проверки формы
        titleInput.dispatchEvent(new Event('input'));
    }
    
    return true;
}

function clearTemplateSelectedFile() {
    const fileInput = document.getElementById('template-file');
    const fileInfo = document.getElementById('template-selected-file-info');
    const uploadArea = document.getElementById('template-file-upload-area');
    const uploadBtn = document.getElementById('upload-template-btn');
    const titleInput = document.getElementById('template-title');
    
    if (fileInput) fileInput.value = '';
    if (fileInfo) fileInfo.style.display = 'none';
    if (uploadArea) uploadArea.style.display = 'flex';
    if (uploadBtn) uploadBtn.disabled = true;
    if (titleInput) titleInput.value = '';  // Очищаем название
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' Б';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ';
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ';
}

async function uploadTemplate() {
    const title = document.getElementById('template-title').value.trim();
    const fileInput = document.getElementById('template-file');
    const uploadBtn = document.getElementById('upload-template-btn');
    
    if (!title) {
        showToast('Введите название шаблона', 'error');
        return;
    }
    
    if (!fileInput.files || !fileInput.files[0]) {
        showToast('Выберите файл для загрузки', 'error');
        return;
    }
    
    const file = fileInput.files[0];
    if (!file.name.endsWith('.docx')) {
        showToast('Файл должен быть в формате .docx', 'error');
        return;
    }
    
    // Блокируем кнопку на время загрузки
    if (uploadBtn) {
        uploadBtn.disabled = true;
        uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Загрузка...';
    }
    
    const formData = new FormData();
    formData.append('name', title);
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/templates/upload`, {
            method: 'POST',
            headers: { 
                'Authorization': `Bearer ${authToken}`
            },
            body: formData
        });
        
        if (response.ok) {
            // Очищаем форму
            document.getElementById('template-title').value = '';
            clearTemplateSelectedFile();
            
            // Показываем сообщение об успехе
            showToast(' Шаблон успешно загружен!', 'success');
            
            // Обновляем список шаблонов
            await refreshTemplates();
            
            // Переключаемся на вкладку со списком шаблонов через 1 секунду
            setTimeout(() => {
                if (typeof showTab === 'function') {
                    showTab('templates');
                }
            }, 1000);
            
        } else {
            const error = await response.json();
            console.error('Upload error:', error);
            showToast(error.detail || '❌ Ошибка загрузки', 'error');
        }
    } catch (error) {
        console.error('Network error:', error);
        showToast('❌ Ошибка соединения с сервером', 'error');
    } finally {
        // Разблокируем кнопку
        if (uploadBtn) {
            uploadBtn.disabled = false;
            uploadBtn.innerHTML = '<i class="fas fa-check"></i> Загрузить шаблон';
        }
    }
}

// Обработчик отправки формы
document.getElementById('upload-template-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    uploadTemplate();
});

