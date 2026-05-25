/** Dashboard业务逻辑 */

// 认证检查
checkAuth();

// 显示租户名称
const tenant = TokenStorage.getTenant();
if (tenant) {
    document.getElementById('tenantName').textContent = tenant.name;
}

// 退出按钮
document.getElementById('logoutBtn').addEventListener('click', handleLogout);

// DataTable初始化
let productsTable;

async function loadDashboard() {
    // 加载统计
    const stats = await api.getStats();
    if (stats) {
        document.getElementById('statProducts').textContent = stats.total_products || 0;
        document.getElementById('statCrawls').textContent = stats.today_crawls || 0;
        document.getElementById('statChanges').textContent = stats.price_changes || 0;
        document.getElementById('statAlerts').textContent = stats.pending_alerts || 0;
    }

    // 加载商品列表
    const products = await api.getProducts();
    if (products) {
        productsTable = $('#productsTable').DataTable({
            data: products.map(p => [
                p.platform,
                p.product_name || '-',
                p.current_price || '-',
                p.target_price || '-',
                p.last_crawled || '-',
                p.is_active ? '<span class="badge bg-success">活跃</span>' : '<span class="badge bg-secondary">暂停</span>',
                `<button class="btn btn-sm btn-outline-danger" onclick="deleteProduct(${p.id})">删除</button>`
            ]),
            pageLength: 10,
            language: {
                url: '//cdn.datatables.net/plug-ins/1.13.6/i18n/zh.json'
            }
        });
    }
}

async function deleteProduct(id) {
    if (confirm('确定删除此商品？')) {
        await api.deleteProduct(id);
        productsTable.clear().draw();
        loadDashboard();
    }
}

async function addProduct() {
    const platform = document.getElementById('platform').value;
    const url = document.getElementById('productUrl').value;
    const targetPrice = document.getElementById('targetPrice').value;

    // 从URL解析product_id
    const productId = extractProductId(url, platform);

    const data = {
        platform,
        product_id: productId,
        product_url: url,
        target_price: targetPrice ? parseFloat(targetPrice) : null
    };

    const result = await api.createProduct(data);
    if (result) {
        bootstrap.Modal.getInstance(document.getElementById('addProductModal')).hide();
        loadDashboard();
    }
}

function extractProductId(url, platform) {
    // 简化版URL解析
    const match = url.match(/id=(\d+)/) || url.match(/\/(\d+)\.html/);
    return match ? match[1] : url;
}

document.getElementById('submitProductBtn').addEventListener('click', addProduct);

// 初始化加载
loadDashboard();