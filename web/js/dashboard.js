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
    try {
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
        const prices = await api.getPrices();

        if (!products || !Array.isArray(products)) return;

        // 使用columns对象格式以保留product.id
        productsTable = $('#productsTable').DataTable({
            data: products,
            columns: [
                {data: 'platform'},
                {data: 'product_name', defaultContent: '-'},
                {data: 'current_price', defaultContent: '-'},
                {data: 'target_price', defaultContent: '-'},
                {data: 'last_crawled', defaultContent: '-'},
                {data: 'is_active', render: function(data) {
                    return data ? '<span class="badge bg-success">活跃</span>' : '<span class="badge bg-secondary">暂停</span>';
                }},
                {data: null, orderable: false, render: function(data) {
                    const btn = document.createElement('button');
                    btn.className = 'btn btn-sm btn-outline-danger delete-btn';
                    btn.textContent = '删除';
                    btn.dataset.id = data.id;
                    return btn.outerHTML;
                }}
            ],
            pageLength: 10,
            language: {
                url: '//cdn.datatables.net/plug-ins/1.13.6/i18n/zh.json'
            }
        });

        // 渲染走势图
        Charts.renderDashboardTrend(products, prices || []);
    } catch (error) {
        console.error('加载Dashboard失败:', error);
        alert('加载失败，请刷新页面重试');
    }
}

// 行点击事件 - 打开详情Modal
$('#productsTable tbody').on('click', 'tr', function(e) {
    if ($(e.target).hasClass('delete-btn') || $(e.target).closest('.delete-btn').length) return;
    const data = productsTable.row(this).data();
    if (data && data.id) {
        showProductModal(data.id);
    }
});

// 委托删除按钮事件（使用事件委托避免重新绑定）
$('#productsTable tbody').on('click', '.delete-btn', function(e) {
    e.stopPropagation();
    const id = $(this).data('id');
    deleteProduct(id);
});

async function showProductModal(productId) {
    try {
        const modal = new bootstrap.Modal(document.getElementById('productModal'));

        // 获取商品详情
        const products = await api.getProducts();
        if (!products || !Array.isArray(products)) {
            alert('加载商品详情失败');
            return;
        }
        const productData = products.find(p => p.id === productId);

        if (!productData) {
            alert('商品不存在');
            return;
        }

        // 基本信息
        document.getElementById('modalProductName').textContent = productData.product_name || productData.product_id;
        document.getElementById('modalPlatform').textContent = productData.platform;
        document.getElementById('editProductName').value = productData.product_name || '';
        document.getElementById('editTargetPrice').value = productData.target_price || '';
        document.getElementById('editIsActive').value = productData.is_active ? 'true' : 'false';

        // 价格历史
        const history = await api.getHistory(productId);
        Charts.renderModalTrend(history);

        // 告警规则
        const alerts = await api.getProductAlerts(productId);
        const alertList = document.getElementById('alertRulesList');
        alertList.innerHTML = '';
        if (alerts && Array.isArray(alerts)) {
            alerts.forEach(alert => {
                const li = document.createElement('li');
                li.className = 'list-group-item';
                li.textContent = alert.rule_type + ': 阈值 ' + alert.threshold + ' (' + (alert.is_active ? '启用' : '禁用') + ')';
                alertList.appendChild(li);
            });
        }

        // 价格历史表格 - 使用textContent防止XSS
        const historyBody = document.querySelector('#historyTable tbody');
        historyBody.innerHTML = '';
        if (history && Array.isArray(history)) {
            history.slice(0, 20).forEach(h => {
                const tr = document.createElement('tr');
                const td1 = document.createElement('td');
                td1.textContent = h.crawl_time ? h.crawl_time.slice(0, 19) : '-';
                const td2 = document.createElement('td');
                td2.textContent = h.price || '-';
                const td3 = document.createElement('td');
                td3.textContent = h.crawl_status || '-';
                tr.appendChild(td1);
                tr.appendChild(td2);
                tr.appendChild(td3);
                historyBody.appendChild(tr);
            });
        }

        // 保存productId用于编辑
        document.getElementById('productForm').dataset.productId = productId;

        modal.show();
    } catch (error) {
        console.error('加载商品详情失败:', error);
        alert('加载商品详情失败');
    }
}

// 编辑保存
document.getElementById('productForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    try {
        const productId = this.dataset.productId;
        const updates = {
            product_name: document.getElementById('editProductName').value,
            target_price: parseFloat(document.getElementById('editTargetPrice').value) || null,
            is_active: document.getElementById('editIsActive').value === 'true'
        };
        await api.updateProduct(productId, updates);
        bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
        // 重新加载表格数据
        productsTable.destroy();
        loadDashboard();
    } catch (error) {
        console.error('更新商品失败:', error);
        alert('更新失败，请重试');
    }
});

async function deleteProduct(id) {
    if (confirm('确定删除此商品？')) {
        try {
            await api.deleteProduct(id);
            productsTable.destroy();
            loadDashboard();
        } catch (error) {
            console.error('删除商品失败:', error);
            alert('删除失败，请重试');
        }
    }
}

async function addProduct() {
    try {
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
            // 重新加载表格数据
            if (productsTable) {
                productsTable.destroy();
            }
            loadDashboard();
        }
    } catch (error) {
        console.error('添加商品失败:', error);
        alert('添加失败，请重试');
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
