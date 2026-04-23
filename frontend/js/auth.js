const API_BASE = 'http://127.0.0.1:8000/api';

let currentUser = null;
let authToken = null;

function showRegister() {
    document.getElementById('login-panel').style.display = 'none';
    document.getElementById('register-panel').style.display = 'block';
}

function showLogin() {
    document.getElementById('register-panel').style.display = 'none';
    document.getElementById('login-panel').style.display = 'block';
}

document.querySelectorAll('.auth-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        const type = tab.dataset.auth;
        
        document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        
        document.querySelectorAll('.auth-panel').forEach(p => p.classList.remove('active'));
        document.getElementById(`${type}-panel`).classList.add('active');
    });
});

// Регистрация
document.getElementById('register-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('reg-username').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    const password2 = document.getElementById('reg-password2').value;
    if (password !== password2) {
        showToast('Пароли не совпадают', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast('Регистрация успешна! Теперь войдите в систему', 'success');
            showLogin();
            document.getElementById('register-form').reset();
        } else {
            showToast(data.detail || 'Ошибка регистрации', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения с сервером', 'error');
    }
});

// Логин
document.getElementById('login-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('login-username').value;
    const password = document.getElementById('login-password').value;
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            authToken = data.access_token;
            localStorage.setItem('token', authToken);
            
            // Получаем информацию о пользователе
            await loadCurrentUser();
            
            // Показываем главный интерфейс
            document.getElementById('auth-section').style.display = 'none';
            document.getElementById('main-section').style.display = 'block';
            
            // Загружаем данные
            refreshDocuments();
            refreshTemplates();
            refreshApprovals();
            loadTemplatesForSelect();
            
            showToast('Добро пожаловать!', 'success');
        } else {
            showToast(data.detail || 'Неверное имя пользователя или пароль', 'error');
        }
    } catch (error) {
        showToast('Ошибка соединения с сервером', 'error');
    }
});

async function loadCurrentUser() {
    try {
        const response = await fetch(`${API_BASE}/auth/me`, {
            headers: { 'Authorization': `Bearer ${authToken}` }
        });
        
        if (response.ok) {
            currentUser = await response.json();
            document.getElementById('sidebar-username').textContent = currentUser.username;
            document.getElementById('sidebar-role').textContent = 
                currentUser.role === 'engineer' ? 'Инженер' :
                currentUser.role === 'manager' ? 'Руководитель' :
                currentUser.role === 'admin' ? 'Администратор' : 'Пользователь';
            
            // ДОБАВЬТЕ ЭТУ СТРОКУ ↓
            localStorage.setItem('userRole', currentUser.role);
        }
    } catch (error) {
        console.error('Error loading user:', error);
    }
}

function logout() {
    authToken = null;
    localStorage.removeItem('token');
    localStorage.removeItem('userRole');  // ← ДОБАВИТЬ
    currentUser = null;
    document.getElementById('main-section').style.display = 'none';
    document.getElementById('auth-section').style.display = 'flex';
    document.getElementById('login-form').reset();
}

async function checkAuth() {
    const token = localStorage.getItem('token');
    
    if (token) {
        authToken = token;
        await loadCurrentUser();  // Добавьте await
        document.getElementById('auth-section').style.display = 'none';
        document.getElementById('main-section').style.display = 'block';
        refreshDocuments();
        refreshTemplates();
        refreshApprovals();
        loadTemplatesForSelect();
    }
}
// ==================== УВЕДОМЛЕНИЯ (TOAST) ====================

function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    if (!container) {
        // Создаём контейнер если его нет
        const newContainer = document.createElement('div');
        newContainer.id = 'toast-container';
        newContainer.style.position = 'fixed';
        newContainer.style.bottom = '20px';
        newContainer.style.right = '20px';
        newContainer.style.zIndex = '9999';
        document.body.appendChild(newContainer);
    }
    
    const toastContainer = document.getElementById('toast-container');
    
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="toast-icon">${type === 'success' ? '✅' : '❌'}</div>
        <div class="toast-message">${message}</div>
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    // Стили для уведомления
    toast.style.cssText = `
        display: flex;
        align-items: center;
        gap: 12px;
        background: ${type === 'success' ? '#10b981' : '#ef4444'};
        color: white;
        padding: 12px 20px;
        border-radius: 8px;
        margin-bottom: 10px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        animation: slideIn 0.3s ease;
        font-family: Arial, sans-serif;
        font-size: 14px;
        min-width: 250px;
    `;
    
    toastContainer.appendChild(toast);
    
    // Автоматическое удаление через 3 секунды
    setTimeout(() => {
        if (toast && toast.parentElement) {
            toast.remove();
        }
    }, 3000);
}

// Добавьте CSS анимацию в style.css или в head
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);