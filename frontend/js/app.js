// Инициализация приложения
document.addEventListener('DOMContentLoaded', () => {
    checkAuth();
    
    // Навигация по сайдбару
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const tabName = item.dataset.tab;
            showTab(tabName);
            
            // Обновляем активный пункт меню
            document.querySelectorAll('.nav-item').forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
        });
    });
    
});

function showTab(tabName) {
    // Скрываем все табы
    const panes = document.querySelectorAll('.tab-pane');
    panes.forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Показываем выбранный таб
    const activeTab = document.getElementById(`${tabName}-tab`);
    if (activeTab) {
        activeTab.classList.add('active');
    } else {
        console.warn('Tab not found:', `${tabName}-tab`);
    }
    
    // Обновляем активный пункт меню
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(nav => {
        nav.classList.remove('active');
        if (nav.getAttribute('data-tab') === tabName) {
            nav.classList.add('active');
        }
    });
    
    // Заголовки страниц
    const titles = {
        'documents': 'Мои документы',
        'templates': 'Шаблоны',
        'approvals': 'На согласование',
        'upload': 'Загрузить документ',
        'upload-template': 'Загрузить шаблон',
        'create-from-template': 'Создание из шаблона'
    };
    
    const pageTitle = document.getElementById('page-title');
    if (pageTitle) {
        pageTitle.textContent = titles[tabName] || 'Документы';
    }
    
    // Загружаем данные для таба
    if (tabName === 'documents') {
        if (typeof refreshDocuments === 'function') refreshDocuments();
    } else if (tabName === 'templates') {
        if (typeof refreshTemplates === 'function') refreshTemplates();
    } else if (tabName === 'approvals') {
        if (typeof refreshApprovals === 'function') refreshApprovals();
    } else if (tabName === 'create-from-template') {
        if (typeof loadTemplatesForSelect === 'function') loadTemplatesForSelect();
    } else if (tabName === 'upload-template') {
        if (typeof setupTemplateUpload === 'function') {
            setupTemplateUpload();
        }
    }
}

// Обработка клика вне модального окна
window.onclick = function(event) {
    const modal = document.getElementById('approval-modal');
    if (event.target === modal) {
        closeModal();
    }
}