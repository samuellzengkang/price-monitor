/** 认证逻辑 */

function showError(elementId, message) {
    const el = document.getElementById(elementId);
    if (el) {
        el.textContent = message;
        el.classList.remove('d-none');
    }
}

function hideError(elementId) {
    const el = document.getElementById(elementId);
    if (el) {
        el.classList.add('d-none');
    }
}

async function handleRegister(event) {
    event.preventDefault();
    hideError('errorAlert');

    const tenantName = document.getElementById('tenant_name').value;
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;

    try {
        const data = await api.register(tenantName, email, password);
        if (data && data.token) {
            TokenStorage.set(data.token, {id: data.user_id, email: data.email}, {id: data.tenant_id, name: data.tenant_name});
            window.location.href = '/';
        } else if (data && data.detail) {
            showError('errorAlert', data.detail);
        }
    } catch (err) {
        showError('errorAlert', '网络错误，请稍后再试');
    }
}

async function handleLogin(event) {
    event.preventDefault();
    hideError('errorAlert');

    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;

    try {
        const data = await api.login(email, password);
        if (data && data.token) {
            TokenStorage.set(data.token, {id: data.user_id, email: data.email}, {id: data.tenant_id, name: data.tenant_name});
            window.location.href = '/';
        } else if (data && data.detail) {
            showError('errorAlert', data.detail);
        }
    } catch (err) {
        showError('errorAlert', '网络错误，请稍后再试');
    }
}

function handleLogout() {
    TokenStorage.clear();
    window.location.href = '/login';
}

function checkAuth() {
    if (!TokenStorage.isValid()) {
        window.location.href = '/login';
    }
}