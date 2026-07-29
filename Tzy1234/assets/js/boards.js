document.addEventListener('DOMContentLoaded', () => {
    Common.setActiveNav('boards');
    loadBoards();
});

async function loadBoards() {
    try {
        const boards = await API.getBoards();
        const container = document.getElementById('boards-container');
        container.innerHTML = '';

        boards.forEach(board => {
            const col = document.createElement('div');
            col.className = 'col-md-4 mb-4';
            const boardId = encodeURIComponent(board.id);
            const icon = Common.escapeHtml(board.icon || '📎');
            const name = Common.escapeHtml(board.name);
            const description = Common.escapeHtml(board.description);
            const postCount = Common.escapeHtml(board.postCount ?? 0);
            const commentCount = Common.escapeHtml(board.commentCount ?? 0);
            col.innerHTML = `
                <div class="card board-card h-100">
                    <div class="card-body text-center">
                        <div class="text-4xl mb-3">${icon}</div>
                        <h5 class="card-title">${name}</h5>
                        <p class="card-text text-muted">${description}</p>
                        <div class="mb-3 text-sm text-muted">
                            <span>帖子 ${postCount}</span> | <span>评论 ${commentCount}</span>
                        </div>
                        <a href="board.html?boardId=${boardId}" class="btn btn-primary">进入板块</a>
                    </div>
                </div>
            `;
            container.appendChild(col);
        });
    } catch (err) {
        console.error('加载板块失败:', err);
        Common.handleRequestError(err, '加载板块失败，请稍后重试');
    }
}
