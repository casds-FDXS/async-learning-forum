let adminToken = '';
let adminUsers = [];
let adminRecords = [];

const ADMIN_TOKEN_KEY = 'ai_forum_admin_token';

document.addEventListener('DOMContentLoaded', () => {
    Common.setActiveNav('admin');
    adminToken = sessionStorage.getItem(ADMIN_TOKEN_KEY) || '';
    document.getElementById('admin-token').value = adminToken;
    bindAdminEvents();
    if (adminToken) {
        loadAdminConsole();
    }
});

function bindAdminEvents() {
    document.getElementById('admin-login').addEventListener('click', handleAdminLogin);
    document.getElementById('admin-logout').addEventListener('click', handleAdminLogout);
    document.getElementById('refresh-users').addEventListener('click', loadUsers);
    document.getElementById('refresh-records').addEventListener('click', loadRecords);
    document.getElementById('record-keyword').addEventListener('input', renderRecords);
    document.getElementById('record-type-filter').addEventListener('change', renderRecords);
    document.getElementById('record-state-filter').addEventListener('change', renderRecords);
}

async function handleAdminLogin() {
    const tokenInput = document.getElementById('admin-token');
    adminToken = tokenInput.value.trim();
    if (!adminToken) {
        Common.showMessage('请输入管理员口令', 'warning');
        return;
    }

    sessionStorage.setItem(ADMIN_TOKEN_KEY, adminToken);
    await loadAdminConsole();
}

function handleAdminLogout() {
    adminToken = '';
    sessionStorage.removeItem(ADMIN_TOKEN_KEY);
    document.getElementById('admin-token').value = '';
    document.getElementById('admin-console').classList.add('d-none');
    Common.showMessage('管理员口令已清除', 'info');
}

async function loadAdminConsole() {
    try {
        await API.getAdminOverview(adminToken);
        await Promise.all([loadOverview(), loadUsers(), loadRecords()]);
        document.getElementById('admin-console').classList.remove('d-none');
        Common.showMessage('管理系统已载入', 'success');
    } catch (err) {
        sessionStorage.removeItem(ADMIN_TOKEN_KEY);
        document.getElementById('admin-console').classList.add('d-none');
        Common.handleRequestError(err, '管理员验证失败，请检查口令');
    }
}

async function loadOverview() {
    const overview = await API.getAdminOverview(adminToken);
    renderOverview(overview);
}

async function loadUsers() {
    adminUsers = await API.getAdminUsers(adminToken);
    renderUsers();
    await loadOverview();
}

async function loadRecords() {
    adminRecords = await API.getAdminRecords(adminToken);
    renderRecords();
    await loadOverview();
}

function renderOverview(overview) {
    const items = [
        ['公开帖子', overview.postCount],
        ['公开评论', overview.commentCount],
        ['AI 回复', overview.aiCommentCount],
        ['用户数', overview.userCount],
        ['封禁用户', overview.blockedUserCount],
        ['隐藏内容', Number(overview.hiddenPostCount || 0) + Number(overview.hiddenCommentCount || 0)]
    ];

    document.getElementById('admin-stats').innerHTML = items.map(([label, value]) => `
        <div class="col-6 col-lg-2">
            <div class="admin-stat-card">
                <span>${Common.escapeHtml(label)}</span>
                <strong>${Common.escapeHtml(value)}</strong>
            </div>
        </div>
    `).join('');
}

function renderUsers() {
    const tbody = document.getElementById('admin-users-body');
    if (!adminUsers.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">暂无用户记录</td></tr>';
        return;
    }

    tbody.innerHTML = adminUsers.map(user => {
        const blocked = !!user.blocked;
        return `
            <tr>
                <td><strong>${Common.escapeHtml(user.name)}</strong></td>
                <td>${Common.escapeHtml(user.postCount)}</td>
                <td>${Common.escapeHtml(user.commentCount)}</td>
                <td>${Common.escapeHtml(user.hiddenRecordCount)}</td>
                <td>${Common.escapeHtml(user.latestAt || '暂无')}</td>
                <td>${blocked ? '<span class="badge bg-danger">已限制</span>' : '<span class="badge bg-success">正常</span>'}</td>
                <td class="text-end">
                    <button class="btn btn-sm ${blocked ? 'btn-outline-success' : 'btn-outline-danger'}" data-admin-action="toggle-user" data-author="${Common.escapeHtml(user.name)}" data-blocked="${blocked ? 'false' : 'true'}">
                        ${blocked ? '解除限制' : '限制发言'}
                    </button>
                </td>
            </tr>
        `;
    }).join('');

    tbody.querySelectorAll('[data-admin-action="toggle-user"]').forEach(button => {
        button.addEventListener('click', () => toggleUserBlocked(button));
    });
}

function getFilteredRecords() {
    const keyword = document.getElementById('record-keyword').value.trim().toLowerCase();
    const type = document.getElementById('record-type-filter').value;
    const state = document.getElementById('record-state-filter').value;

    return adminRecords.filter(record => {
        if (type !== 'all' && record.recordType !== type) return false;
        if (state === 'visible' && record.hidden) return false;
        if (state === 'hidden' && !record.hidden) return false;
        if (!keyword) return true;
        const haystack = [record.author, record.title, record.content, record.boardName]
            .map(value => String(value || '').toLowerCase())
            .join(' ');
        return haystack.includes(keyword);
    });
}

function renderRecords() {
    const tbody = document.getElementById('admin-records-body');
    const records = getFilteredRecords();
    if (!records.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">暂无匹配记录</td></tr>';
        return;
    }

    tbody.innerHTML = records.map(record => {
        const hidden = !!record.hidden;
        const isComment = record.recordType === 'comment';
        const typeLabel = isComment ? (record.isAI ? 'AI 回复' : '评论') : '帖子';
        const content = String(record.content || '');
        const excerpt = content.length > 72 ? `${content.slice(0, 72)}...` : content;
        const viewUrl = `post.html?postId=${encodeURIComponent(record.postId)}`;
        return `
            <tr class="${hidden ? 'admin-row-muted' : ''}">
                <td><span class="badge ${isComment ? 'bg-secondary' : 'bg-primary'}">${typeLabel}</span></td>
                <td>${Common.escapeHtml(record.author)}</td>
                <td>
                    <a href="${viewUrl}" target="_blank" rel="noopener" class="text-decoration-none">${Common.escapeHtml(record.title || `帖子 ${record.postId}`)}</a>
                    <div class="small text-muted">${Common.escapeHtml(record.boardName || '')}</div>
                </td>
                <td class="admin-record-content">${Common.escapeHtml(excerpt)}</td>
                <td>${Common.escapeHtml(record.createdAt || '')}</td>
                <td>${hidden ? '<span class="badge bg-warning text-dark">已隐藏</span>' : '<span class="badge bg-success">公开</span>'}</td>
                <td class="text-end">
                    <button class="btn btn-sm ${hidden ? 'btn-outline-success' : 'btn-outline-warning'}" data-admin-action="toggle-record" data-type="${record.recordType}" data-id="${record.id}" data-hidden="${hidden ? 'false' : 'true'}">
                        ${hidden ? '恢复' : '隐藏'}
                    </button>
                </td>
            </tr>
        `;
    }).join('');

    tbody.querySelectorAll('[data-admin-action="toggle-record"]').forEach(button => {
        button.addEventListener('click', () => toggleRecordHidden(button));
    });
}

async function toggleUserBlocked(button) {
    const author = button.dataset.author;
    const blocked = button.dataset.blocked === 'true';
    const actionText = blocked ? '限制' : '解除限制';
    if (!window.confirm(`确认${actionText}用户“${author}”吗？`)) {
        return;
    }

    try {
        button.disabled = true;
        await API.setAdminUserBlocked(adminToken, author, blocked);
        Common.showMessage(`已${actionText}用户`, 'success');
        await loadUsers();
    } catch (err) {
        Common.handleRequestError(err, '用户状态更新失败');
    } finally {
        button.disabled = false;
    }
}

async function toggleRecordHidden(button) {
    const type = button.dataset.type;
    const id = Number(button.dataset.id);
    const hidden = button.dataset.hidden === 'true';
    const actionText = hidden ? '隐藏' : '恢复';
    if (!window.confirm(`确认${actionText}这条${type === 'post' ? '帖子' : '评论'}吗？`)) {
        return;
    }

    try {
        button.disabled = true;
        if (type === 'post') {
            await API.setAdminPostHidden(adminToken, id, hidden);
        } else {
            await API.setAdminCommentHidden(adminToken, id, hidden);
        }
        Common.showMessage(`内容已${actionText}`, 'success');
        await Promise.all([loadRecords(), loadUsers()]);
    } catch (err) {
        Common.handleRequestError(err, '内容状态更新失败');
    } finally {
        button.disabled = false;
    }
}
