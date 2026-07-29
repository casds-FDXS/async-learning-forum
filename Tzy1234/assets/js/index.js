document.addEventListener('DOMContentLoaded', () => {
    Common.setActiveNav('index');
    loadHotBoards();
    loadLatestPosts();
});

async function loadHotBoards() {
    try {
        const boards = await API.getBoards();
        const container = document.getElementById('hot-boards');
        container.innerHTML = '';

        boards.slice(0, 4).forEach(board => {
            const card = document.createElement('a');
            card.href = `board.html?boardId=${encodeURIComponent(board.id)}`;
            card.className = 'card board-card text-decoration-none';
            const icon = Common.escapeHtml(board.icon || '📎');
            const name = Common.escapeHtml(board.name);
            const postCount = Common.escapeHtml(board.postCount ?? 0);
            card.innerHTML = `
                <div class="card-body d-flex align-items-center">
                    <div class="text-3xl me-3">${icon}</div>
                    <div>
                        <h6 class="mb-1">${name}</h6>
                        <small class="text-muted">帖子 ${postCount}</small>
                    </div>
                </div>
            `;
            container.appendChild(card);
        });
    } catch (err) {
        console.error('加载热门板块失败:', err);
        Common.handleRequestError(err, '加载热门板块失败，请稍后重试');
    }
}

async function loadLatestPosts() {
    try {
        const posts = await API.getLatestPosts();
        const container = document.getElementById('latest-posts');
        container.innerHTML = '';

        posts.forEach(post => {
            const card = document.createElement('div');
            card.className = 'card mb-3 post-card';
            const postId = encodeURIComponent(post.id);
            const title = Common.escapeHtml(post.title);
            const boardName = Common.escapeHtml(post.boardName);
            const content = String(post.content ?? '');
            const excerpt = Common.escapeHtml(`${content.substring(0, 80)}${content.length > 80 ? '...' : ''}`);
            const author = Common.escapeHtml(post.author);
            const createdAt = Common.escapeHtml(post.createdAt);
            const commentCount = Common.escapeHtml(post.commentCount ?? 0);
            card.innerHTML = `
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <h5 class="card-title mb-0">
                            <a href="post.html?postId=${postId}" class="text-decoration-none text-dark">${title}</a>
                        </h5>
                        <span class="badge bg-primary">${boardName}</span>
                    </div>
                    <p class="text-muted text-sm mb-2">${excerpt}</p>
                    <div class="d-flex justify-content-between align-items-center text-sm text-muted">
                        <span>👤 ${author}</span>
                        <span>🕒 ${createdAt}</span>
                        <span>💬 ${commentCount}</span>
                        <a href="post.html?postId=${postId}" class="btn btn-sm btn-outline-primary">查看详情</a>
                    </div>
                </div>
            `;
            container.appendChild(card);
        });
    } catch (err) {
        console.error('加载最新帖子失败:', err);
        Common.handleRequestError(err, '加载最新帖子失败，请稍后重试');
    }
}
