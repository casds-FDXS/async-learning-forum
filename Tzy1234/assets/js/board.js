let currentBoardId = null;

document.addEventListener('DOMContentLoaded', () => {
    currentBoardId = Common.getUrlParam('boardId');

    if (!currentBoardId) {
        window.location.href = 'boards.html';
        return;
    }

    Common.setActiveNav('boards');
    loadBoardInfo();
    loadPosts();
});

async function loadBoardInfo() {
    try {
        const boards = await API.getBoards();
        const board = boards.find(item => item.id === parseInt(currentBoardId, 10));

        if (!board) {
            Common.showMessage('板块不存在', 'danger');
            return;
        }

        document.getElementById('board-name').textContent = `${board.icon || '📎'} ${board.name}`;
        document.getElementById('board-desc').textContent = board.description;

        const createBtn = document.getElementById('create-btn');
        const emptyCreateBtn = document.getElementById('empty-create-btn');
        createBtn.href = `create.html?boardId=${currentBoardId}`;
        emptyCreateBtn.href = `create.html?boardId=${currentBoardId}`;
    } catch (err) {
        console.error('加载板块信息失败:', err);
        Common.handleRequestError(err, '加载板块信息失败，请稍后重试');
    }
}

async function loadPosts() {
    try {
        const posts = await API.getPostsByBoard(currentBoardId);
        const container = document.getElementById('posts-container');
        const emptyState = document.getElementById('empty-state');

        if (!posts || posts.length === 0) {
            container.style.display = 'none';
            emptyState.style.display = 'block';
            return;
        }

        container.style.display = 'block';
        emptyState.style.display = 'none';
        container.innerHTML = '';

        posts.forEach(post => {
            const hasAiSummary = !!post.hasAiSummary;
            const card = document.createElement('div');
            card.className = 'card mb-3 post-card';
            const postId = encodeURIComponent(post.id);
            const title = Common.escapeHtml(post.title);
            const content = String(post.content ?? '');
            const excerpt = Common.escapeHtml(`${content.substring(0, 100)}${content.length > 100 ? '...' : ''}`);
            const author = Common.escapeHtml(post.author);
            const createdAt = Common.escapeHtml(post.createdAt);
            const commentCount = Common.escapeHtml(post.commentCount ?? 0);
            card.innerHTML = `
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <h5 class="card-title mb-0">
                            <a href="post.html?postId=${postId}" class="text-decoration-none text-dark">${title}</a>
                        </h5>
                        ${hasAiSummary ? '<span class="badge bg-success">AI 已参与</span>' : ''}
                    </div>
                    <p class="text-muted text-sm mb-2">${excerpt}</p>
                    <div class="d-flex justify-content-between align-items-center text-sm text-muted">
                        <span>👤 ${author}</span>
                        <span>🕒 ${createdAt}</span>
                        <span>💬 ${commentCount}</span>
                        <a href="post.html?postId=${postId}" class="btn btn-sm btn-primary">查看讨论</a>
                    </div>
                </div>
            `;
            container.appendChild(card);
        });
    } catch (err) {
        console.error('加载帖子失败:', err);
        Common.handleRequestError(err, '加载帖子失败，请稍后重试');
    }
}
