let currentApprovalId = null;
let currentApprovalType = null; // 'manager' или 'chief'

async function refreshApprovals() {
    const container = document.getElementById('approvals-list');
    container.innerHTML = '<div class="loading-state"><i class="fas fa-spinner fa-spin"></i><p>Загрузка...</p></div>';
    
    try {
        const response = await fetch(`${API_BASE}/approvals/pending`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        const data = await response.json();
        
        const pendingCount = document.getElementById('pending-count');
        if (pendingCount) {
            pendingCount.textContent = data.length;
        }
        
        if (data.length === 0) {
            container.innerHTML = '<div class="empty-state"><i class="fas fa-inbox"></i><p>Нет документов</p></div>';
            return;
        }
        
        container.innerHTML = data.map(item => renderApprovalCard(item)).join('');
        
    } catch (error) {
        console.error('Error loading approvals:', error);
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><p>Ошибка загрузки</p></div>';
    }
}

function renderApprovalCard(item) {
    const userRole = getUserRole();
    const isManager = userRole === 'manager';
    const isChief = userRole === 'chief';
    const isEmployee = userRole === 'employee';
    const statusText = getApprovalStatusText(item.status);
    
    // Для сотрудника - карточка с комментарием
    if (isEmployee) {
        return `
            <div class="document-card">
                <h4><i class="fas fa-file-alt"></i> ${escapeHtml(item.document_title)}</h4>
                <div class="document-meta">
                    <span><i class="fas fa-paper-plane"></i> Отправлен: ${item.owner || 'руководителю'}</span>
                    <span class="status-badge status-${item.status}">${statusText}</span>
                </div>
                <div class="document-meta">
                    <i class="fas fa-calendar"></i> Дата: ${new Date(item.created_at).toLocaleDateString()}
                </div>
                ${item.comment ? `<div class="document-meta comment-text"><i class="fas fa-comment"></i> Комментарий: ${escapeHtml(item.comment)}</div>` : ''}
                <div class="card-actions-row">
                    <button onclick="viewApprovalDocument(${item.document_id})" class="btn-outline">
                        <i class="fas fa-eye"></i> Просмотр
                    </button>
                </div>
            </div>
        `;
    }
    
    // Для руководителя и начальника
    const actionButton = isManager ? 
        `<button onclick="openApprovalModal(${item.approval_id}, '${escapeHtml(item.document_title)}', 'manager')" class="btn-primary">
            <i class="fas fa-check-circle"></i> Рассмотреть
        </button>` :
        `<button onclick="openApprovalModal(${item.approval_id}, '${escapeHtml(item.document_title)}', 'chief')" class="btn-success">
            <i class="fas fa-signature"></i> Подписать
        </button>`;
    
    return `
        <div class="document-card">
            <h4><i class="fas fa-file-alt"></i> ${escapeHtml(item.document_title)}</h4>
            <div class="document-meta">
                <span><i class="fas fa-user"></i> Автор: ${escapeHtml(item.owner)}</span>
                <span class="status-badge status-${item.status}">${statusText}</span>
            </div>
            <div class="document-meta">
                <i class="fas fa-calendar"></i> Создан: ${new Date(item.created_at).toLocaleDateString()}
            </div>
            ${item.comment ? `<div class="document-meta comment-text"><i class="fas fa-comment"></i> Комментарий: ${escapeHtml(item.comment)}</div>` : ''}
            <div class="card-actions-row">
                <button onclick="viewApprovalDocument(${item.document_id})" class="btn-outline">
                    <i class="fas fa-eye"></i> Просмотр
                </button>
                ${actionButton}
            </div>
        </div>
    `;
}

function getApprovalStatusText(status) {
    const statuses = {
        'draft': 'Черновик',
        'pending': 'На рассмотрении у руководителя',
        'rework': 'На доработке (от руководителя)',
        'rework_chief': 'На доработке (от начальника)',
        'approved_by_manager': 'Согласован руководителем',
        'pending_chief': 'На подписи у начальника',
        'approved': 'Согласован',
        'rejected': 'Отклонён',
        'signed': 'Подписан ЭЦП'
    };
    return statuses[status] || status;
}


async function viewApprovalDocument(docId) {
    console.log('viewApprovalDocument вызвана, ID:', docId);
    
    if (!authToken) {
        showToast('Нет авторизации', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/documents/preview/${docId}`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        console.log('Response status:', response.status);
        
        if (response.ok) {
            const doc = await response.json();
            console.log('Документ получен:', doc);
            
            // Создаём модальное окно
            const modalHtml = `
                <div id="view-approval-modal" class="modal" style="display:flex">
                    <div class="modal-container modal-large">
                        <div class="modal-header">
                            <h3><i class="fas fa-file-alt"></i> ${escapeHtml(doc.title)}</h3>
                            <button class="modal-close" onclick="closeApprovalViewModal()">&times;</button>
                        </div>
                        <div class="modal-body">
                            <div class="doc-info">
                                <span>Версия: v${doc.version}</span>
                                <span>Статус: ${doc.status}</span>
                                <span>Автор: ${doc.owner || '—'}</span>
                            </div>
                            <div class="document-viewer docx-viewer">
                                ${doc.content || '<p>Нет содержимого</p>'}
                            </div>
                        </div>
                        <div class="modal-footer">
                            <button onclick="closeApprovalViewModal()" class="btn-outline">Закрыть</button>
                        </div>
                    </div>
                </div>
            `;
            
            const oldModal = document.getElementById('view-approval-modal');
            if (oldModal) oldModal.remove();
            document.body.insertAdjacentHTML('beforeend', modalHtml);
            
        } else {
            const error = await response.json();
            console.error('Error:', error);
            showToast(error.detail || 'Ошибка загрузки документа', 'error');
        }
    } catch (error) {
        console.error('Network error:', error);
        showToast('Ошибка соединения', 'error');
    }
}

function closeApprovalViewModal() {
    const modal = document.getElementById('view-approval-modal');
    if (modal) modal.remove();
}



function openApprovalModal(approvalId, docTitle, type) {
    currentApprovalId = approvalId;
    currentApprovalType = type;
    document.getElementById('modal-doc-title').textContent = docTitle;
    document.getElementById('approval-comment').value = '';
    document.getElementById('approval-modal').style.display = 'flex';
    
    const approveBtn = document.querySelector('#approval-modal .btn-approve');
    const rejectBtn = document.querySelector('#approval-modal .btn-reject');
    const reworkBtn = document.querySelector('#approval-modal .btn-rework');
    
    if (type === 'chief') {
        if (approveBtn) approveBtn.innerHTML = '<i class="fas fa-signature"></i> Подписать ЭЦП';
        if (rejectBtn) rejectBtn.innerHTML = '<i class="fas fa-times"></i> Отказать';
        if (reworkBtn) reworkBtn.style.display = 'inline-block';
    } else {
        if (approveBtn) approveBtn.innerHTML = '<i class="fas fa-check"></i> Согласовать';
        if (rejectBtn) rejectBtn.innerHTML = '<i class="fas fa-times"></i> Отказать';
        if (reworkBtn) reworkBtn.style.display = 'inline-block';
    }
}

async function submitReworkChief() {
    if (!currentApprovalId) return;
    
    const comment = document.getElementById('approval-comment').value;
    
    try {
        const response = await fetch(`${API_BASE}/approvals/${currentApprovalId}/rework_chief`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ comment })
        });
        
        if (response.ok) {
            showToast('📝 Документ отправлен на доработку начальником', 'success');
            closeModal();
            refreshApprovals();
            refreshDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

function closeModal() {
    document.getElementById('approval-modal').style.display = 'none';
    currentApprovalId = null;
    currentApprovalType = null;
}

async function submitApproval(isApproved) {
    if (!currentApprovalId) return;
    
    const comment = document.getElementById('approval-comment').value;
    
    let endpoint = '';
    if (currentApprovalType === 'chief') {
        endpoint = isApproved ? 'sign' : 'reject_sign';
    } else {
        endpoint = isApproved ? 'approve' : 'reject';
    }
    
    try {
        const response = await fetch(`${API_BASE}/approvals/${currentApprovalId}/${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ comment })
        });
        
        if (response.ok) {
            let message = '';
            if (currentApprovalType === 'chief') {
                message = isApproved ? '✅ Документ подписан ЭЦП' : '❌ В подписи отказано';
            } else {
                message = isApproved ? '✅ Документ согласован' : '❌ Документ отклонён';
            }
            showToast(message, 'success');
            closeModal();
            refreshApprovals();
            refreshDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}

async function submitRework() {
    if (!currentApprovalId) return;
    
    const comment = document.getElementById('approval-comment').value;
    
    try {
        const response = await fetch(`${API_BASE}/approvals/${currentApprovalId}/rework`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ comment })
        });
        
        if (response.ok) {
            showToast('📝 Документ отправлен на доработку', 'success');
            closeModal();
            refreshApprovals();
            refreshDocuments();
        } else {
            const error = await response.json();
            showToast(error.detail || 'Ошибка', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения', 'error');
    }
}


function getUserRole() {
    return localStorage.getItem('userRole') || 'employee';
}

