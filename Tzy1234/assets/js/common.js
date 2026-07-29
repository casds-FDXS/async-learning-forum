const Common = {
    getUrlParam(name) {
        const urlParams = new URLSearchParams(window.location.search);
        return urlParams.get(name);
    },

    setActiveNav(currentPage) {
        const navLinks = document.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            if (link.getAttribute('data-page') === currentPage) {
                link.classList.add('active');
            } else {
                link.classList.remove('active');
            }
        });
    },

    normalizeAlertType(type = 'info') {
        const map = {
            error: 'danger',
            warning: 'warning',
            success: 'success',
            info: 'info',
            danger: 'danger'
        };
        return map[type] || 'info';
    },

    escapeHtml(value) {
        return String(value ?? '')
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#039;');
    },

    showMessage(message, type = 'info', duration = 3000) {
        const normalizedType = this.normalizeAlertType(type);
        const messageDiv = document.createElement('div');
        messageDiv.className = `alert alert-${normalizedType} alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x`;
        messageDiv.style.cssText = 'top: 20px; z-index: 9999; min-width: 260px; max-width: 90vw;';
        messageDiv.innerHTML = `
            <span>${this.escapeHtml(message)}</span>
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;

        document.body.appendChild(messageDiv);
        setTimeout(() => {
            if (messageDiv.parentNode) {
                messageDiv.remove();
            }
        }, duration);
    },

    resolveErrorMessage(err, fallback = '请求失败，请稍后重试') {
        if (!err) return fallback;
        if (typeof err === 'string' && err.trim()) return err.trim();
        if (err instanceof Error && err.message && err.message.trim()) return err.message.trim();
        return fallback;
    },

    handleRequestError(err, fallback = '请求失败，请稍后重试') {
        const message = this.resolveErrorMessage(err, fallback);
        this.showMessage(message, 'danger');
        return message;
    }
};
