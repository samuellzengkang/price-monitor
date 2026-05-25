/** API调用封装 */

class ApiClient {
    constructor() {
        this.baseURL = '/api';
    }

    getHeaders() {
        const token = TokenStorage.get();
        const headers = {
            'Content-Type': 'application/json'
        };
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        return headers;
    }

    async request(method, path, data = null) {
        const options = {
            method,
            headers: this.getHeaders()
        };

        if (data && method !== 'GET') {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(`${this.baseURL}${path}`, options);

        // 401: Token过期，跳转登录
        if (response.status === 401) {
            TokenStorage.clear();
            window.location.href = '/login';
            return null;
        }

        // 429: 限流提示
        if (response.status === 429) {
            alert('操作过于频繁，请稍后再试');
            return null;
        }

        return response.json();
    }

    // 认证API
    async register(tenantName, email, password) {
        return this.request('POST', '/auth/register', {
            tenant_name: tenantName,
            email,
            password
        });
    }

    async login(email, password) {
        return this.request('POST', '/auth/login', {
            email,
            password
        });
    }

    // 商品API
    async getProducts() {
        return this.request('GET', '/products');
    }

    async createProduct(data) {
        return this.request('POST', '/products', data);
    }

    async deleteProduct(id) {
        return this.request('DELETE', `/products/${id}`);
    }

    async updateProduct(id, data) {
        return this.request('PATCH', `/products/${id}`, data);
    }

    async getHistory(id) {
        return this.request('GET', `/products/${id}/history`);
    }

    async getProductAlerts(id) {
        return this.request('GET', `/products/${id}/alerts`);
    }

    // 价格API
    async getPrices() {
        return this.request('GET', '/prices/latest');
    }

    // 告警API
    async getAlerts() {
        return this.request('GET', '/alerts');
    }

    async createAlert(data) {
        return this.request('POST', '/alerts', data);
    }

    // 监控API
    async runMonitor() {
        return this.request('POST', '/monitor/run');
    }

    async getStats() {
        return this.request('GET', '/stats');
    }
}

const api = new ApiClient();