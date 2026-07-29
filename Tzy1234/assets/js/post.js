let currentPostId = null;
let currentComments = [];
let socraticMessages = [];

const AGENT_CONFIG = {
    student_participant: {
        buttonId: 'ai-student',
        badgeClass: 'bg-success',
        badgeText: 'STUDENT',
        label: '学生讨论智能体'
    },
    expert_evaluator: {
        buttonId: 'ai-expert',
        badgeClass: 'bg-warning text-dark',
        badgeText: 'EXPERT',
        label: '专家评估智能体'
    },
    qa_tutor: {
        buttonId: 'ai-qa',
        badgeClass: 'bg-info text-dark',
        badgeText: 'Q&A',
        label: '答疑智能体'
    },
    socratic_coach: {
        buttonId: 'ai-socratic',
        badgeClass: 'bg-success',
        badgeText: 'SOCRATIC',
        label: '苏格拉底提问智能体'
    }
};

const PARALLEL_AGENT_TYPES = ['student_participant', 'expert_evaluator', 'qa_tutor'];
const AI_REQUEST_GAP_MS = 900;

const MENTION_AGENT_MAP = [
    { pattern: /@(学生|学生智能体|student|STUDENT)/i, agentType: 'student_participant' },
    { pattern: /@(专家|专家智能体|expert|EXPERT)/i, agentType: 'expert_evaluator' },
    { pattern: /@(答疑|答疑智能体|助教|qa|QA|Q&A)/i, agentType: 'qa_tutor' }
];

document.addEventListener('DOMContentLoaded', () => {
    currentPostId = Common.getUrlParam('postId') || Common.getUrlParam('id');

    if (!currentPostId) {
        Common.showMessage('缺少帖子 ID，即将返回首页', 'warning');
        window.location.href = 'index.html';
        return;
    }

    Common.setActiveNav('index');
    bindWorkspaceControls();
    bindAIButtons();
    bindSocraticWindow();
    loadPostDetail();
    document.getElementById('comment-form').addEventListener('submit', handleCommentSubmit);
});

function escapeHtml(value) {
    return Common.escapeHtml(value);
}

function bindWorkspaceControls() {
    document.getElementById('assist-toggle').addEventListener('click', () => {
        setAssistMode(!document.body.classList.contains('assist-active'));
    });
    document.getElementById('assist-close').addEventListener('click', () => setAssistMode(false));
}

function setAssistMode(enabled) {
    document.body.classList.toggle('assist-active', enabled);

    const panel = document.getElementById('assist-panel');
    const toggle = document.getElementById('assist-toggle');
    const hint = document.getElementById('selection-hint');

    panel.setAttribute('aria-hidden', String(!enabled));
    toggle.setAttribute('aria-expanded', String(enabled));
    toggle.textContent = enabled ? '收起' : '打开';
    hint.classList.toggle('d-none', !enabled);
}

async function loadPostDetail() {
    try {
        const post = await API.getPostDetail(currentPostId);

        if (!post) {
            Common.showMessage('帖子不存在', 'danger');
            return;
        }

        const container = document.getElementById('post-detail');
        container.innerHTML = `
            <div class="card-header bg-white post-detail-header">
                <div>
                    <p class="section-kicker mb-1">${escapeHtml(post.boardName)}</p>
                    <h2 class="h3 mb-2">${escapeHtml(post.title)}</h2>
                    <div class="d-flex flex-wrap gap-3 text-sm text-muted">
                        <span>作者 ${escapeHtml(post.author)}</span>
                        <span>时间 ${escapeHtml(post.createdAt)}</span>
                        <a href="board.html?boardId=${encodeURIComponent(post.boardId)}" class="text-muted">返回板块</a>
                    </div>
                </div>
                <span class="post-count-chip">${Number(post.commentCount || 0)} 条回复</span>
            </div>
            <div class="card-body">
                <p class="card-text mb-0" style="white-space: pre-wrap;">${escapeHtml(post.content)}</p>
            </div>
        `;

        currentComments = post.comments || [];
        loadComments(currentComments);
    } catch (err) {
        console.error('加载帖子失败:', err);
        Common.handleRequestError(err, '加载帖子失败，请稍后重试');
    }
}

function getAIBadge(comment) {
    if (!comment.isAI) {
        return '';
    }

    const cfg = AGENT_CONFIG[comment.agentType];
    if (!cfg) {
        return '<span class="badge bg-primary ms-2">AI</span>';
    }
    return `<span class="badge ${cfg.badgeClass} ms-2">${cfg.badgeText}</span>`;
}

function loadComments(comments) {
    const container = document.getElementById('comments-list');
    const emptyState = document.getElementById('empty-comments');
    const countSpan = document.getElementById('comment-count');

    if (!comments || comments.length === 0) {
        container.style.display = 'none';
        emptyState.style.display = 'block';
        countSpan.textContent = '0';
        return;
    }

    container.style.display = 'block';
    emptyState.style.display = 'none';
    countSpan.textContent = comments.length;
    container.innerHTML = '';

    comments.forEach(comment => {
        const item = document.createElement('div');
        item.className = comment.isAI ? 'comment-item ai-reply mb-3' : 'comment-item mb-3';
        item.innerHTML = `
            <div class="comment-select">
                <input class="form-check-input comment-selector" type="checkbox" value="${escapeHtml(comment.id)}" title="选择这条评论作为 AI 定向上下文">
            </div>
            <div class="comment-content-box">
                <div class="d-flex justify-content-between align-items-start mb-2 gap-3">
                    <div>
                        <strong>${escapeHtml(comment.author)}</strong>
                        ${getAIBadge(comment)}
                    </div>
                    <small class="text-muted">${escapeHtml(comment.createdAt)}</small>
                </div>
                <p class="text-muted mb-0" style="white-space: pre-wrap;">${escapeHtml(comment.content)}</p>
            </div>
        `;
        container.appendChild(item);
    });
}

function getSelectedCommentIds() {
    return Array.from(document.querySelectorAll('.comment-selector:checked'))
        .map(item => Number(item.value))
        .filter(Number.isInteger);
}

function getAIQuestion(extraQuestion = '') {
    const questionInput = document.getElementById('ai-question');
    const manualQuestion = questionInput ? questionInput.value.trim() : '';
    return extraQuestion.trim() || manualQuestion;
}

function detectMentionAgent(content) {
    // 当前演示版本只触发第一个匹配到的 @ 智能体，避免一条评论重复生成多条 AI 回复。
    const matched = MENTION_AGENT_MAP.find(item => item.pattern.test(content));
    return matched ? matched.agentType : '';
}

function getLastHumanComment() {
    return [...currentComments].reverse().find(comment => !comment.isAI);
}

function shouldAutoInviteStudent(newComment) {
    const trigger = document.getElementById('auto-student-trigger');
    if (!trigger || !trigger.checked) {
        return false;
    }

    const lastComment = getLastHumanComment();
    if (!lastComment) {
        return false;
    }

    const lastAuthor = String(lastComment.author || '').trim();
    const newAuthor = String(newComment.author || '').trim();
    return Boolean(lastAuthor && newAuthor && lastAuthor !== newAuthor);
}

function buildStageQuestion(lastComment, newComment) {
    return [
        '阶段触发：刚刚有两位不同同学连续发言。',
        '请像真实同学一样自然加入讨论，语气活泼一点，但不要偏离上下文。',
        `上一位同学 ${lastComment.author} 说：${lastComment.content}`,
        `新发言同学 ${newComment.author} 说：${newComment.content}`
    ].join('\n');
}

function bindAIButtons() {
    document
        .getElementById(AGENT_CONFIG.student_participant.buttonId)
        .addEventListener('click', () => generateAIResponse('student_participant'));

    document
        .getElementById(AGENT_CONFIG.expert_evaluator.buttonId)
        .addEventListener('click', () => generateAIResponse('expert_evaluator'));

    document
        .getElementById(AGENT_CONFIG.qa_tutor.buttonId)
        .addEventListener('click', () => generateAIResponse('qa_tutor'));

    document
        .getElementById('ai-parallel')
        .addEventListener('click', generateParallelAIResponses);
}

async function generateAIResponse(agentType) {
    const cfg = AGENT_CONFIG[agentType];
    const btn = document.getElementById(cfg.buttonId);
    const originalText = btn.innerHTML;

    try {
        setAgentButtonsDisabled(true);
        btn.innerHTML = '<span class="loading me-2"></span>生成中...';
        await API.generateAI(currentPostId, agentType, {
            question: getAIQuestion(),
            selectedCommentIds: getSelectedCommentIds()
        });
        Common.showMessage(`${cfg.label}已生成回复`, 'success');
        clearAIQuestion();
        await loadPostDetail();
    } catch (err) {
        console.error('AI 生成失败:', err);
        Common.handleRequestError(err, 'AI 生成失败，请稍后重试');
    } finally {
        setAgentButtonsDisabled(false);
        btn.innerHTML = originalText;
    }
}

function clearAIQuestion() {
    const questionInput = document.getElementById('ai-question');
    if (questionInput) {
        questionInput.value = '';
    }
}

function setParallelStatus(message, type = 'muted') {
    const status = document.getElementById('parallel-status');
    if (!status) {
        return;
    }
    status.className = `small text-${type} mt-3`;
    status.textContent = message;
}

function setAgentButtonsDisabled(disabled) {
    [...PARALLEL_AGENT_TYPES, 'socratic_coach'].forEach(agentType => {
        const buttonId = AGENT_CONFIG[agentType].buttonId;
        const button = document.getElementById(buttonId);
        if (button) {
            button.disabled = disabled;
        }
    });

    const parallelButton = document.getElementById('ai-parallel');
    if (parallelButton) {
        parallelButton.disabled = disabled;
    }
}

function wait(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function generateParallelAIResponses() {
    const btn = document.getElementById('ai-parallel');
    const originalText = btn.innerHTML;

    try {
        setAgentButtonsDisabled(true);
        btn.innerHTML = '<span class="loading me-2"></span>排队生成中...';
        setParallelStatus('为保证内容稳定输出，三类智能体将按顺序生成，避免接口被连续并发请求打断。', 'muted');

        const options = {
            question: getAIQuestion('请让学生讨论、专家评估、答疑澄清三个智能体围绕当前讨论各自给出回应。'),
            selectedCommentIds: getSelectedCommentIds()
        };

        const results = [];
        for (const [index, agentType] of PARALLEL_AGENT_TYPES.entries()) {
            const label = AGENT_CONFIG[agentType].label;
            setParallelStatus(`正在生成 ${label} 回复（${index + 1}/${PARALLEL_AGENT_TYPES.length}）...`, 'muted');
            try {
                const data = await API.generateAI(currentPostId, agentType, options);
                results.push({ status: 'fulfilled', value: data });
                setParallelStatus(`${label} 已完成，准备处理下一位智能体...`, 'success');
            } catch (reason) {
                results.push({ status: 'rejected', reason });
                setParallelStatus(`${label} 生成失败，继续处理其他智能体...`, 'warning');
                console.error(`${label}生成失败:`, reason);
            }
            if (index < PARALLEL_AGENT_TYPES.length - 1) {
                await wait(AI_REQUEST_GAP_MS);
            }
        }

        const successLabels = [];
        const failedLabels = [];
        results.forEach((result, index) => {
            const agentType = PARALLEL_AGENT_TYPES[index];
            const label = AGENT_CONFIG[agentType].label;
            if (result.status === 'fulfilled') {
                successLabels.push(label);
            } else {
                failedLabels.push(label);
                console.error(`${label}生成失败:`, result.reason);
            }
        });

        if (successLabels.length > 0) {
            await loadPostDetail();
        }

        if (failedLabels.length === 0) {
            setParallelStatus('三类智能体已全部完成并写入公共评论区。', 'success');
            Common.showMessage('三类智能体已全部完成回复', 'success');
            clearAIQuestion();
        } else if (successLabels.length > 0) {
            setParallelStatus(`部分完成：${successLabels.join('、')} 成功；${failedLabels.join('、')} 失败。`, 'warning');
            Common.showMessage('三类协同部分完成，失败项可稍后重试', 'warning', 5000);
        } else {
            setParallelStatus('三类智能体均生成失败，请检查后端或 API Key。', 'danger');
            Common.showMessage('三类智能体均生成失败', 'danger', 5000);
        }
    } finally {
        setAgentButtonsDisabled(false);
        btn.innerHTML = originalText;
    }
}

function bindSocraticWindow() {
    const askButton = document.getElementById('ai-socratic');
    const clearButton = document.getElementById('socratic-clear');

    if (askButton) {
        askButton.addEventListener('click', generateSocraticResponse);
    }
    if (clearButton) {
        clearButton.addEventListener('click', clearSocraticThread);
    }
}

function renderSocraticThread() {
    const thread = document.getElementById('socratic-thread');
    if (!thread) {
        return;
    }

    if (socraticMessages.length === 0) {
        thread.innerHTML = `
            <div class="socratic-empty">
                <strong>还没有对话。</strong>
                <span>写下想法后点击“开始追问”，这里会保留本页中的多轮追问记录。</span>
            </div>
        `;
        return;
    }

    thread.innerHTML = socraticMessages.map(message => `
        <div class="socratic-message ${message.role === 'user' ? 'from-user' : 'from-ai'}">
            <div class="socratic-message-label">${message.role === 'user' ? '我的想法' : '苏格拉底追问'}</div>
            <div style="white-space: pre-wrap;">${escapeHtml(message.content)}</div>
        </div>
    `).join('');
    thread.scrollTop = thread.scrollHeight;
}

function clearSocraticThread() {
    socraticMessages = [];
    renderSocraticThread();
    Common.showMessage('想法打磨区已清空', 'info');
}

function buildSocraticQuestion(idea) {
    const history = socraticMessages
        .map(message => `${message.role === 'user' ? '学生' : '苏格拉底智能体'}：${message.content}`)
        .join('\n');

    return [
        '请用苏格拉底提问法帮助我继续打磨这个想法。',
        '要求：不要直接给最终答案；先复述核心，再提出层层递进的问题，最后给一个下一步改写提示。',
        history ? `已有对话：\n${history}` : '',
        `本轮想法：${idea}`
    ].filter(Boolean).join('\n\n');
}

async function generateSocraticResponse() {
    const btn = document.getElementById('ai-socratic');
    const ideaInput = document.getElementById('socratic-idea');
    const idea = ideaInput.value.trim();

    if (!idea) {
        Common.showMessage('请先写下想打磨的想法', 'warning');
        return;
    }

    const originalText = btn.innerHTML;
    socraticMessages.push({ role: 'user', content: idea });
    renderSocraticThread();

    try {
        btn.disabled = true;
        btn.innerHTML = '<span class="loading me-2"></span>追问中...';

        const result = await API.previewAI(currentPostId, 'socratic_coach', {
            question: buildSocraticQuestion(idea),
            selectedCommentIds: getSelectedCommentIds()
        });

        socraticMessages.push({ role: 'ai', content: result.content });
        ideaInput.value = '';
        renderSocraticThread();
        Common.showMessage('苏格拉底追问已生成', 'success');
    } catch (err) {
        socraticMessages.pop();
        renderSocraticThread();
        console.error('苏格拉底追问生成失败:', err);
        Common.handleRequestError(err, '苏格拉底追问生成失败，请稍后重试');
    } finally {
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}

async function handleCommentSubmit(event) {
    event.preventDefault();

    const submitButton = document.getElementById('comment-submit');
    const originalText = submitButton.innerHTML;
    const commentData = {
        author: document.getElementById('comment-author').value.trim(),
        content: document.getElementById('comment-content').value.trim()
    };
    const selectedCommentIds = getSelectedCommentIds();
    const lastHumanComment = getLastHumanComment();

    let createdComment;
    try {
        submitButton.disabled = true;
        submitButton.innerHTML = '<span class="loading me-2"></span>发布中...';
        createdComment = await API.createComment(currentPostId, commentData);
        Common.showMessage('回复发布成功', 'success');
        document.getElementById('comment-form').reset();
    } catch (err) {
        console.error('发布回复失败:', err);
        Common.handleRequestError(err, '发布回复失败，请稍后重试');
        submitButton.disabled = false;
        submitButton.innerHTML = originalText;
        return;
    }

    try {
        const mentionedAgentType = createdComment.mentionAgentType || detectMentionAgent(commentData.content);
        const newComment = { ...commentData, id: createdComment.id, isAI: false };

        if (mentionedAgentType) {
            await API.generateAI(currentPostId, mentionedAgentType, {
                question: getAIQuestion(commentData.content),
                selectedCommentIds
            });
            Common.showMessage('已根据 @ 内容生成智能体回复', 'success');
        } else if (lastHumanComment && shouldAutoInviteStudent(newComment)) {
            const stageCommentIds = [lastHumanComment.id, createdComment.id].filter(Number.isInteger);
            await API.generateAI(currentPostId, 'student_participant', {
                question: buildStageQuestion(lastHumanComment, newComment),
                selectedCommentIds: stageCommentIds
            });
            Common.showMessage('学生讨论智能体已自然加入讨论', 'success');
        }
    } catch (err) {
        console.error('评论已保存，但智能体触发失败:', err);
        Common.handleRequestError(err, '评论已保存，但智能体触发失败，可稍后手动点击智能体');
    } finally {
        submitButton.disabled = false;
        submitButton.innerHTML = originalText;
        await loadPostDetail();
    }
}
