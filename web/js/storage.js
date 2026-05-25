/** Token存储管理 */

const TokenStorage = {
    TOKEN_KEY: 'pm_token',
    USER_KEY: 'pm_user',
    TENANT_KEY: 'pm_tenant',

    set(token, user, tenant) {
        localStorage.setItem(this.TOKEN_KEY, token);
        localStorage.setItem(this.USER_KEY, JSON.stringify(user));
        localStorage.setItem(this.TENANT_KEY, JSON.stringify(tenant));
    },

    get() {
        return localStorage.getItem(this.TOKEN_KEY);
    },

    getUser() {
        const user = localStorage.getItem(this.USER_KEY);
        return user ? JSON.parse(user) : null;
    },

    getTenant() {
        const tenant = localStorage.getItem(this.TENANT_KEY);
        return tenant ? JSON.parse(tenant) : null;
    },

    clear() {
        localStorage.removeItem(this.TOKEN_KEY);
        localStorage.removeItem(this.USER_KEY);
        localStorage.removeItem(this.TENANT_KEY);
    },

    isValid() {
        const token = this.get();
        return token && token.length > 0;
    }
};