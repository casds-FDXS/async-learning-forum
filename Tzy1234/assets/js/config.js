const currentHost = window.location.hostname || '127.0.0.1';
const localHosts = new Set(['127.0.0.1', 'localhost', '']);
const apiHost = localHosts.has(currentHost) ? '127.0.0.1' : currentHost;
const queryParams = new URLSearchParams(window.location.search);

function readPersistentConfig(key) {
    try {
        return window.localStorage.getItem(key) || '';
    } catch (err) {
        return '';
    }
}

function writePersistentConfig(key, value) {
    try {
        if (value) window.localStorage.setItem(key, value);
    } catch (err) {
        // Ignore private-mode storage failures; query params still work.
    }
}

const queryApiPort = queryParams.get('apiPort') || '';
const queryApiBaseUrl = queryParams.get('apiBaseUrl') || '';
writePersistentConfig('apiPort', queryApiPort);
writePersistentConfig('apiBaseUrl', queryApiBaseUrl);

const apiPort = queryApiPort || readPersistentConfig('apiPort') || '8080';
const defaultApiBaseUrl = localHosts.has(currentHost) ? `http://${apiHost}:${apiPort}/api` : '/api';
const apiBaseUrl = queryApiBaseUrl || readPersistentConfig('apiBaseUrl') || defaultApiBaseUrl;

const Config = {
    apiBaseUrl,
    apiFallbackBaseUrls: localHosts.has(currentHost) ? ['http://localhost:8080/api'] : [],
    useMock: false,
    paths: {
        index: 'index.html',
        boards: 'boards.html',
        board: 'board.html',
        create: 'create.html',
        post: 'post.html'
    }
};
