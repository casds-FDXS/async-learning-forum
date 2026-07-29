const mockBoards = [
    { id: 1, name: '课程讨论区', description: '围绕课程学习问题开展延时讨论', icon: '📎', postCount: 1, commentCount: 3 },
    { id: 2, name: '资料分享区', description: '分享学习资料、案例、链接与方法', icon: '📚', postCount: 1, commentCount: 2 },
    { id: 3, name: '小组协作区', description: '围绕共同任务进行协作与分工复盘', icon: '👥', postCount: 1, commentCount: 2 },
    { id: 4, name: '成果沉淀区', description: '沉淀阶段成果、报告与反思', icon: '🧩', postCount: 0, commentCount: 0 }
];

const mockPosts = [
    {
        id: 101,
        title: '如何理解协作学习中的知识建构？',
        author: '学生A',
        boardId: 1,
        boardName: '课程讨论区',
        content: '我认为协作学习不是简单分工，而是在讨论中不断交换观点、提出问题与修正理解，从而逐步形成共同认识。',
        createdAt: '2026-05-19 20:30',
        commentCount: 3
    },
    {
        id: 102,
        title: '请推荐 AI 产品开发的高质量学习资料',
        author: '学生D',
        boardId: 2,
        boardName: '资料分享区',
        content: '我想系统学习 AI 产品开发与提示词工程，最好是有路线、案例和实践模板的资料。',
        createdAt: '2026-05-20 10:15',
        commentCount: 2
    },
    {
        id: 103,
        title: '小组任务怎么分工才不会失衡？',
        author: '学生G',
        boardId: 3,
        boardName: '小组协作区',
        content: '我们组里经常出现有人很忙、有人很闲的情况，想讨论更公平且高效的协作方式。',
        createdAt: '2026-05-21 14:20',
        commentCount: 2
    }
];

const mockComments = {
    101: [
        {
            id: 201,
            author: '学生B',
            content: '我同意。小组成员之间的观点碰撞，往往比最后答案更重要。',
            createdAt: '2026-05-19 20:40',
            isAI: false,
            agentType: ''
        },
        {
            id: 202,
            author: '学生C',
            content: '可以再讨论“共同认识”如何形成，比如通过提问、反驳和证据补充。',
            createdAt: '2026-05-19 20:45',
            isAI: false,
            agentType: ''
        },
        {
            id: 203,
            author: '专家评估智能体（EXPERT）',
            content: '当前讨论方向清晰，建议补充具体案例作为证据，让结论更有可验证性。',
            createdAt: '2026-05-19 21:00',
            isAI: true,
            agentType: 'expert_evaluator'
        }
    ],
    102: [
        {
            id: 204,
            author: '学生E',
            content: '可以先从官方文档入手，再配合小项目练习，先跑通再优化。',
            createdAt: '2026-05-20 10:30',
            isAI: false,
            agentType: ''
        },
        {
            id: 205,
            author: '学生F',
            content: '建议建立自己的提示词库，每次实验记录输入、输出和改进点。',
            createdAt: '2026-05-20 10:40',
            isAI: false,
            agentType: ''
        }
    ],
    103: [
        {
            id: 206,
            author: '学生H',
            content: '可以先把任务拆成颗粒度一致的小块，再按能力和时间来匹配。',
            createdAt: '2026-05-21 14:35',
            isAI: false,
            agentType: ''
        },
        {
            id: 207,
            author: '学生I',
            content: '每次站会同步进度并及时调整分工，能减少“隐形负担”。',
            createdAt: '2026-05-21 14:45',
            isAI: false,
            agentType: ''
        }
    ]
};

const aiResponses = {
    student_participant: {
        author: '学生讨论智能体（STUDENT）',
        content: '我想补一句：大家可以先把关键概念说清楚，再比较不同方案的优缺点。要是每个人都能带一个具体例子，讨论会更容易落到实处。'
    },
    expert_evaluator: {
        author: '专家评估智能体（EXPERT）',
        content: '优点是问题聚焦且观点多样；不足是证据链偏弱。建议按“观点-证据-结论”重构回复，并补充至少一个真实案例。'
    },
    qa_tutor: {
        author: '答疑智能体（Q&A）',
        content: '你可以先把最卡的那个概念挑出来。比如先说明它是什么意思，再配一个小例子，最后补一句最容易误解的地方。这样别人也更容易接着帮你改。'
    },
    socratic_coach: {
        author: '苏格拉底提问智能体（SOCRATIC）',
        content: '我先确认一下你的核心想法：你似乎已经有一个方向，但还需要把依据说清楚。可以追问自己：这个判断基于什么现象？有没有反例？如果要说服别人，最关键的证据是哪一个？下一步可以先把想法改写成“我认为……因为……”的句式。'
    }
};

const Mock = {
    getBoards: () => Promise.resolve(mockBoards),

    getLatestPosts: () => {
        const sorted = [...mockPosts].sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt));
        return Promise.resolve(sorted);
    },

    getPostsByBoard: (boardId) => {
        const boardPosts = mockPosts.filter(post => post.boardId === parseInt(boardId, 10));
        return Promise.resolve(boardPosts);
    },

    getPostDetail: (postId) => {
        const post = mockPosts.find(p => p.id === parseInt(postId, 10));
        const comments = mockComments[postId] || [];
        return Promise.resolve({ ...post, comments, commentCount: comments.length });
    },

    createPost: (postData) => {
        const newPost = {
            id: Date.now(),
            ...postData,
            createdAt: new Date().toLocaleString('zh-CN'),
            commentCount: 0
        };
        mockPosts.unshift(newPost);
        return Promise.resolve(newPost);
    },

    createComment: (postId, commentData) => {
        const content = String(commentData.content || '');
        let mentionAgentType = '';
        if (/@(学生|学生智能体|student|STUDENT)/i.test(content)) {
            mentionAgentType = 'student_participant';
        } else if (/@(专家|专家智能体|expert|EXPERT)/i.test(content)) {
            mentionAgentType = 'expert_evaluator';
        } else if (/@(答疑|答疑智能体|助教|qa|QA|Q&A)/i.test(content)) {
            mentionAgentType = 'qa_tutor';
        }
        const newComment = {
            id: Date.now(),
            ...commentData,
            createdAt: new Date().toLocaleString('zh-CN'),
            isAI: false,
            agentType: '',
            mentionAgentType
        };
        if (!mockComments[postId]) {
            mockComments[postId] = [];
        }
        mockComments[postId].push(newComment);
        return Promise.resolve(newComment);
    },

    generateAI: (postId, agentType, options = {}) => {
        const response = aiResponses[agentType] || aiResponses.student_participant;
        const question = options.question ? `\n\n针对你的问题：“${options.question}”` : '';
        const selected = options.selectedCommentIds && options.selectedCommentIds.length
            ? `\n\n已优先参考你选择的评论：${options.selectedCommentIds.join(', ')}`
            : '';
        const aiComment = {
            id: Date.now(),
            author: response.author,
            content: `${response.content}${question}${selected}`,
            createdAt: new Date().toLocaleString('zh-CN'),
            isAI: true,
            agentType
        };
        if (!mockComments[postId]) {
            mockComments[postId] = [];
        }
        mockComments[postId].push(aiComment);
        return Promise.resolve(aiComment);
    },

    previewAI: (_postId, agentType, options = {}) => {
        const response = aiResponses[agentType] || aiResponses.student_participant;
        const question = options.question ? `\n\n针对你的问题：“${options.question}”` : '';
        const selected = options.selectedCommentIds && options.selectedCommentIds.length
            ? `\n\n已优先参考你选择的评论：${options.selectedCommentIds.join(', ')}`
            : '';
        return Promise.resolve({
            author: response.author,
            content: `${response.content}${question}${selected}`,
            agentType
        });
    }
};
