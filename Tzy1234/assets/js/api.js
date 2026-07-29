const API = (() => {
    const useMock = !!Config.useMock;

    async function request(path, options = {}) {
        const baseUrls = [Config.apiBaseUrl, ...(Config.apiFallbackBaseUrls || [])]
            .filter(Boolean)
            .filter((url, index, list) => list.indexOf(url) === index);
        let lastNetworkError = null;

        for (const baseUrl of baseUrls) {
            try {
                return await requestWithBase(baseUrl, path, options);
            } catch (err) {
                if (!err || err.isNetworkError !== true) {
                    throw err;
                }
                lastNetworkError = err;
            }
        }

        throw lastNetworkError || new Error('网络异常，请检查服务地址或网络连接');
    }

    async function requestWithBase(baseUrl, path, options = {}) {
        const controller = new AbortController();
        const timeoutMs = Number(options.timeoutMs || 15000);
        const timeout = setTimeout(() => controller.abort(), timeoutMs);
        const { timeoutMs: _timeoutMs, ...fetchOptions } = options;

        let response;
        try {
            response = await fetch(`${baseUrl}${path}`, {
                headers: {
                    'Content-Type': 'application/json',
                    ...(fetchOptions.headers || {})
                },
                signal: controller.signal,
                ...fetchOptions
            });
        } catch (networkError) {
            clearTimeout(timeout);
            if (networkError && networkError.name === 'AbortError') {
                const timeoutError = new Error('请求超时，请检查后端服务是否启动');
                timeoutError.isNetworkError = true;
                throw timeoutError;
            }
            const err = new Error('网络异常，请检查服务地址或网络连接');
            err.isNetworkError = true;
            throw err;
        }

        clearTimeout(timeout);

        let payload;
        try {
            payload = await response.json();
        } catch (parseError) {
            throw new Error(`后端返回了非 JSON 数据（HTTP ${response.status}）`);
        }

        if (!response.ok || !payload || payload.success !== true) {
            const backendMessage = payload && typeof payload.message === 'string' ? payload.message : '';
            throw new Error(backendMessage || `请求失败（HTTP ${response.status}）`);
        }

        return payload;
    }

    return {
        getBoards: async () => {
            if (useMock) return Mock.getBoards();
            const payload = await request('/boards');
            return payload.data;
        },

        getLatestPosts: async (limit = 20) => {
            if (useMock) return Mock.getLatestPosts();
            const payload = await request(`/posts/latest?limit=${encodeURIComponent(limit)}`);
            return payload.data;
        },

        getPostsByBoard: async boardId => {
            if (useMock) return Mock.getPostsByBoard(boardId);
            const payload = await request(`/boards/${encodeURIComponent(boardId)}/posts`);
            const data = payload.data;
            return Array.isArray(data) ? data : (data.posts || []);
        },

        getPostDetail: async postId => {
            if (useMock) return Mock.getPostDetail(postId);
            const payload = await request(`/posts/${encodeURIComponent(postId)}`);
            return payload.data;
        },

        createPost: async postData => {
            if (useMock) return Mock.createPost(postData);
            const payload = await request('/posts', {
                method: 'POST',
                body: JSON.stringify(postData)
            });
            return payload.data;
        },

        createComment: async (postId, commentData) => {
            if (useMock) return Mock.createComment(postId, commentData);
            const payload = await request(`/posts/${encodeURIComponent(postId)}/comments`, {
                method: 'POST',
                body: JSON.stringify(commentData)
            });
            return payload.data;
        },

        generateAI: async (postId, agentType, options = {}) => {
            if (useMock) return Mock.generateAI(postId, agentType, options);
            const payload = await request('/ai/generate', {
                method: 'POST',
                timeoutMs: 75000,
                body: JSON.stringify({
                    postId: Number(postId),
                    agentType,
                    question: options.question || '',
                    selectedCommentIds: options.selectedCommentIds || []
                })
            });
            return payload.data;
        },

        previewAI: async (postId, agentType, options = {}) => {
            if (useMock) return Mock.previewAI(postId, agentType, options);
            const payload = await request('/ai/preview', {
                method: 'POST',
                timeoutMs: 75000,
                body: JSON.stringify({
                    postId: Number(postId),
                    agentType,
                    question: options.question || '',
                    selectedCommentIds: options.selectedCommentIds || []
                })
            });
            return payload.data;
        },

        getAdminOverview: async token => {
            const payload = await request('/admin/overview', {
                headers: { 'X-Admin-Token': token }
            });
            return payload.data;
        },

        getAdminUsers: async token => {
            const payload = await request('/admin/users', {
                headers: { 'X-Admin-Token': token }
            });
            return payload.data;
        },

        getAdminRecords: async token => {
            const payload = await request('/admin/records', {
                headers: { 'X-Admin-Token': token }
            });
            return payload.data;
        },

        setAdminUserBlocked: async (token, author, blocked) => {
            const payload = await request('/admin/users/block', {
                method: 'POST',
                headers: { 'X-Admin-Token': token },
                body: JSON.stringify({ author, blocked })
            });
            return payload.data;
        },

        setAdminPostHidden: async (token, postId, hidden) => {
            const payload = await request(`/admin/posts/${encodeURIComponent(postId)}/hide`, {
                method: 'POST',
                headers: { 'X-Admin-Token': token },
                body: JSON.stringify({ hidden })
            });
            return payload.data;
        },

        setAdminCommentHidden: async (token, commentId, hidden) => {
            const payload = await request(`/admin/comments/${encodeURIComponent(commentId)}/hide`, {
                method: 'POST',
                headers: { 'X-Admin-Token': token },
                body: JSON.stringify({ hidden })
            });
            return payload.data;
        }
    };
})();
