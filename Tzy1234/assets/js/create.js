document.addEventListener('DOMContentLoaded', () => {
    Common.setActiveNav('create');
    loadBoards();
    document.getElementById('create-form').addEventListener('submit', handleSubmit);
});

async function loadBoards() {
    try {
        const boards = await API.getBoards();
        const select = document.getElementById('board');
        const defaultBoardId = Common.getUrlParam('boardId');

        boards.forEach(board => {
            const option = document.createElement('option');
            option.value = board.id;
            option.textContent = `${board.icon || '📎'} ${board.name}`;

            if (defaultBoardId && board.id === parseInt(defaultBoardId, 10)) {
                option.selected = true;
            }

            select.appendChild(option);
        });
    } catch (err) {
        console.error('加载板块失败:', err);
        Common.handleRequestError(err, '加载板块失败，请稍后重试');
    }
}

async function handleSubmit(event) {
    event.preventDefault();

    const postData = {
        title: document.getElementById('title').value.trim(),
        author: document.getElementById('author').value.trim(),
        boardId: parseInt(document.getElementById('board').value, 10),
        content: document.getElementById('content').value.trim()
    };

    try {
        const newPost = await API.createPost(postData);
        Common.showMessage('帖子发布成功', 'success');
        setTimeout(() => {
            window.location.href = `post.html?postId=${encodeURIComponent(newPost.id)}`;
        }, 1000);
    } catch (err) {
        console.error('发布帖子失败:', err);
        Common.handleRequestError(err, '发布帖子失败，请稍后重试');
    }
}
