# 前端优化实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 添加价格走势图和商品详情Modal（4个Tab：基本信息编辑、价格走势、告警规则、价格历史）

**Architecture:** 前端Chart.js渲染 + 后端新增PATCH/GET端点 + Modal交互逻辑

**Tech Stack:** Chart.js 4.x CDN, Bootstrap 5 Modal/Tabs, DataTables, FastAPI PATCH

---

### Task 1: Pydantic Schema扩展

**Files:**
- Modify: `src/domain/schemas.py`

- [ ] **Step 1: 添加ProductUpdate schema**

```python
from typing import Optional

class ProductUpdate(BaseModel):
    product_name: Optional[str] = None
    target_price: Optional[float] = None
    is_active: Optional[bool] = None
```

- [ ] **Step 2: 添加PriceHistoryResponse schema**

```python
class PriceHistoryResponse(BaseModel):
    crawl_time: datetime
    price: float
    crawl_status: str
```

- [ ] **Step 3: 添加ProductAlertResponse schema**

```python
class ProductAlertResponse(BaseModel):
    id: int
    rule_type: str
    threshold: float
    is_active: bool
```

- [ ] **Step 4: 验证schema导入**

Run: `cd ~/price-monitor && .venv/bin/python -c "from src.domain.schemas import ProductUpdate, PriceHistoryResponse, ProductAlertResponse; print('OK')"`

Expected: `OK`

- [ ] **Step 5: Commit**

```bash
cd ~/price-monitor && git add src/domain/schemas.py && git commit -m "feat: add ProductUpdate, PriceHistoryResponse, ProductAlertResponse schemas"
```

---

### Task 2: ProductRepository扩展

**Files:**
- Modify: `src/infrastructure/repositories/product_repository.py`

- [ ] **Step 1: 添加update方法**

```python
def update(self, product_id: int, tenant_id: int, updates: dict) -> Optional[Product]:
    product = self.db.query(Product).filter(
        Product.id == product_id,
        Product.tenant_id == tenant_id
    ).first()
    if not product:
        return None
    for key, value in updates.items():
        if hasattr(product, key) and value is not None:
            setattr(product, key, value)
    self.db.commit()
    self.db.refresh(product)
    return product
```

- [ ] **Step 2: 添加get_history方法**

```python
def get_history(self, product_id: int, tenant_id: int, limit: int = 30) -> List[PriceHistory]:
    return self.db.query(PriceHistory).filter(
        PriceHistory.product_id == product_id,
        Product.id == product_id,
        Product.tenant_id == tenant_id
    ).join(Product).order_by(PriceHistory.crawl_time.desc()).limit(limit).all()
```

- [ ] **Step 3: 验证方法存在**

Run: `cd ~/price-monitor && .venv/bin/python -c "from src.infrastructure.repositories.product_repository import ProductRepository; print('OK')"`

Expected: `OK`

- [ ] **Step 4: Commit**

```bash
cd ~/price-monitor && git add src/infrastructure/repositories/product_repository.py && git commit -m "feat: add update and get_history methods to ProductRepository"
```

---

### Task 3: Products路由扩展

**Files:**
- Modify: `src/api/routers/products.py`

- [ ] **Step 1: 添加PATCH端点**

```python
@router.patch("/{product_id}")
def update_product(
    product_id: int,
    updates: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    tenant_id = current_user["tenant_id"]
    repo = ProductRepository(db)
    product = repo.update(product_id, tenant_id, updates.dict(exclude_unset=True))
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
```

- [ ] **Step 2: 添加history端点**

```python
@router.get("/{product_id}/history")
def get_product_history(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    tenant_id = current_user["tenant_id"]
    repo = ProductRepository(db)
    history = repo.get_history(product_id, tenant_id)
    return [{"crawl_time": h.crawl_time, "price": h.price, "crawl_status": h.crawl_status} for h in history]
```

- [ ] **Step 3: 添加alerts端点**

```python
@router.get("/{product_id}/alerts")
def get_product_alerts(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    tenant_id = current_user["tenant_id"]
    from src.infrastructure.repositories.alert_repository import AlertRepository
    repo = AlertRepository(db)
    alerts = repo.get_by_product(product_id, tenant_id)
    return [{"id": a.id, "rule_type": a.rule_type, "threshold": a.threshold, "is_active": a.is_active} for a in alerts]
```

- [ ] **Step 4: 验证路由注册**

Run: `cd ~/price-monitor && .venv/bin/python -c "from src.api.routers.products import router; print(len([r for r in router.routes]))"`

Expected: 应显示路由数量增加

- [ ] **Step 5: Commit**

```bash
cd ~/price-monitor && git add src/api/routers/products.py && git commit -m "feat: add PATCH, history, alerts endpoints to products router"
```

---

### Task 4: api.js扩展

**Files:**
- Modify: `web/js/api.js`

- [ ] **Step 1: 添加updateProduct方法**

```javascript
async updateProduct(id, data) {
    return this.request(`/products/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(data)
    });
}
```

- [ ] **Step 2: 添加getHistory方法**

```javascript
async getHistory(id) {
    return this.request(`/products/${id}/history`);
}
```

- [ ] **Step 3: 添加getAlerts方法**

```javascript
async getAlerts(id) {
    return this.request(`/products/${id}/alerts`);
}
```

- [ ] **Step 4: 验证语法**

Run: `cd ~/price-monitor && node -c web/js/api.js`

Expected: 无语法错误

- [ ] **Step 5: Commit**

```bash
cd ~/price-monitor && git add web/js/api.js && git commit -m "feat: add updateProduct, getHistory, getAlerts to api.js"
```

---

### Task 5: charts.js创建

**Files:**
- Create: `web/js/charts.js`

- [ ] **Step 1: 创建Dashboard走势图渲染函数**

```javascript
const Charts = {
    dashboardChart: null,

    renderDashboardTrend(products, pricesData) {
        const ctx = document.getElementById('dashboardTrendChart');
        if (!ctx) return;

        if (this.dashboardChart) {
            this.dashboardChart.destroy();
        }

        const datasets = products.slice(0, 5).map((product, index) => {
            const prices = pricesData.filter(p => p.product_id === product.id)
                .sort((a, b) => new Date(a.crawl_time) - new Date(b.crawl_time));
            return {
                label: product.product_name || product.product_id,
                data: prices.map(p => ({x: p.crawl_time, y: p.price})),
                borderColor: this.getColor(index),
                tension: 0.1,
                fill: false
            };
        });

        this.dashboardChart = new Chart(ctx, {
            type: 'line',
            data: {datasets},
            options: {
                responsive: true,
                scales: {
                    x: {type: 'time', time: {unit: 'day'}},
                    y: {title: {display: true, text: '价格'}}
                }
            }
        });
    },

    getColor(index) {
        const colors = ['#2563eb', '#28a745', '#dc3545', '#ffc107', '#17a2b8'];
        return colors[index % colors.length];
    }
};
```

- [ ] **Step 2: 创建Modal走势图渲染函数**

```javascript
renderModalTrend(historyData) {
    const ctx = document.getElementById('modalTrendChart');
    if (!ctx) return;

    if (this.modalChart) {
        this.modalChart.destroy();
    }

    const sortedData = historyData.sort((a, b) => new Date(a.crawl_time) - new Date(b.crawl_time));

    this.modalChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: sortedData.map(h => h.crawl_time.slice(0, 10)),
            datasets: [{
                label: '价格',
                data: sortedData.map(h => h.price),
                borderColor: '#2563eb',
                tension: 0.1,
                fill: false
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {title: {display: true, text: '价格'}}
            }
        }
    });
}
```

- [ ] **Step 3: 验证语法**

Run: `cd ~/price-monitor && node -c web/js/charts.js`

Expected: 无语法错误

- [ ] **Step 4: Commit**

```bash
cd ~/price-monitor && git add web/js/charts.js && git commit -m "feat: create charts.js with dashboard and modal trend renderers"
```

---

### Task 6: dashboard.html添加走势图和Modal

**Files:**
- Modify: `web/dashboard.html`

- [ ] **Step 1: 添加Chart.js CDN**

在`</head>`前添加：
```html
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns@3.0.0/dist/chartjs-adapter-date-fns.bundle.min.js"></script>
```

- [ ] **Step 2: 添加charts.js引用**

在现有js引用后添加：
```html
<script src="/js/charts.js"></script>
```

- [ ] **Step 3: 添加价格走势图区块**

在商品表格后添加：
```html
<div class="card mt-4">
    <div class="card-header">
        <h5 class="card-title">价格走势图</h5>
    </div>
    <div class="card-body">
        <canvas id="dashboardTrendChart" height="200"></canvas>
    </div>
</div>
```

- [ ] **Step 4: 添加商品详情Modal**

在`</body>`前添加完整Modal结构（见下方）

Modal完整代码：
```html
<div class="modal fade" id="productModal" tabindex="-1">
    <div class="modal-dialog modal-lg">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title" id="modalProductName">商品详情</h5>
                <span class="badge bg-primary ms-2" id="modalPlatform"></span>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <ul class="nav nav-tabs" id="productTab">
                <li class="nav-item">
                    <button class="nav-link active" data-bs-toggle="tab" data-bs-target="#basicInfo">基本信息</button>
                </li>
                <li class="nav-item">
                    <button class="nav-link" data-bs-toggle="tab" data-bs-target="#priceTrend">价格走势</button>
                </li>
                <li class="nav-item">
                    <button class="nav-link" data-bs-toggle="tab" data-bs-target="#alertRules">告警规则</button>
                </li>
                <li class="nav-item">
                    <button class="nav-link" data-bs-toggle="tab" data-bs-target="#priceHistory">价格历史</button>
                </li>
            </ul>
            <div class="tab-content p-3">
                <div class="tab-pane fade show active" id="basicInfo">
                    <form id="productForm">
                        <div class="mb-3">
                            <label class="form-label">商品名称</label>
                            <input type="text" class="form-control" id="editProductName">
                        </div>
                        <div class="mb-3">
                            <label class="form-label">目标价格</label>
                            <input type="number" class="form-control" id="editTargetPrice" step="0.01">
                        </div>
                        <div class="mb-3">
                            <label class="form-label">监控状态</label>
                            <select class="form-select" id="editIsActive">
                                <option value="true">启用</option>
                                <option value="false">禁用</option>
                            </select>
                        </div>
                        <button type="submit" class="btn btn-primary">保存</button>
                    </form>
                </div>
                <div class="tab-pane fade" id="priceTrend">
                    <canvas id="modalTrendChart" height="300"></canvas>
                </div>
                <div class="tab-pane fade" id="alertRules">
                    <ul class="list-group" id="alertRulesList"></ul>
                </div>
                <div class="tab-pane fade" id="priceHistory">
                    <table class="table table-striped" id="historyTable">
                        <thead>
                            <tr><th>时间</th><th>价格</th><th>状态</th></tr>
                        </thead>
                        <tbody></tbody>
                    </table>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">关闭</button>
            </div>
        </div>
    </div>
</div>
```

- [ ] **Step 5: 验证HTML语法**

Run: `cd ~/price-monitor && python -c "from html.parser import HTMLParser; HTMLParser().feed(open('web/dashboard.html').read()); print('OK')"`

Expected: `OK`

- [ ] **Step 6: Commit**

```bash
cd ~/price-monitor && git add web/dashboard.html && git commit -m "feat: add dashboard trend chart and product detail modal"
```

---

### Task 7: dashboard.js改造

**Files:**
- Modify: `web/js/dashboard.js`

- [ ] **Step 1: 添加行点击事件**

在DataTable初始化后添加：
```javascript
$('#productsTable tbody').on('click', 'tr', function(e) {
    if ($(e.target).hasClass('btn-delete')) return;
    const data = table.row(this).data();
    if (data) {
        showProductModal(data.id);
    }
});
```

- [ ] **Step 2: 添加showProductModal函数**

```javascript
async function showProductModal(productId) {
    const modal = new bootstrap.Modal(document.getElementById('productModal'));
    const product = await api.getProduct(productId);
    const history = await api.getHistory(productId);
    const alerts = await api.getAlerts(productId);

    // 基本信息
    document.getElementById('modalProductName').textContent = product.product_name || product.product_id;
    document.getElementById('modalPlatform').textContent = product.platform;
    document.getElementById('editProductName').value = product.product_name || '';
    document.getElementById('editTargetPrice').value = product.target_price || '';
    document.getElementById('editIsActive').value = product.is_active ? 'true' : 'false';

    // 价格走势
    Charts.renderModalTrend(history);

    // 告警规则 - 使用textContent避免XSS
    const alertList = document.getElementById('alertRulesList');
    alertList.textContent = '';
    alerts.forEach(alert => {
        const li = document.createElement('li');
        li.className = 'list-group-item';
        li.textContent = `${alert.rule_type}: 阈值 ${alert.threshold} (${alert.is_active ? '启用' : '禁用'})`;
        alertList.appendChild(li);
    });

    // 价格历史
    const historyBody = document.querySelector('#historyTable tbody');
    historyBody.textContent = '';
    history.slice(0, 20).forEach(h => {
        const tr = document.createElement('tr');
        tr.appendChild(Object.assign(document.createElement('td'), {textContent: h.crawl_time.slice(0, 19)}));
        tr.appendChild(Object.assign(document.createElement('td'), {textContent: h.price}));
        tr.appendChild(Object.assign(document.createElement('td'), {textContent: h.crawl_status}));
        historyBody.appendChild(tr);
    });

    // 保存productId用于编辑
    document.getElementById('productForm').dataset.productId = productId;

    modal.show();
}
```

- [ ] **Step 3: 添加编辑保存事件**

```javascript
document.getElementById('productForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    const productId = this.dataset.productId;
    const updates = {
        product_name: document.getElementById('editProductName').value,
        target_price: parseFloat(document.getElementById('editTargetPrice').value) || null,
        is_active: document.getElementById('editIsActive').value === 'true'
    };
    await api.updateProduct(productId, updates);
    bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
    loadProducts();
});
```

- [ ] **Step 4: 添加Dashboard走势图渲染**

在loadProducts函数中添加：
```javascript
async function loadProducts() {
    const products = await api.getProducts();
    // ... 现有表格渲染逻辑 ...

    // 渲染走势图
    const pricesData = await api.getPrices();
    Charts.renderDashboardTrend(products, pricesData);
}
```

- [ ] **Step 5: 验证语法**

Run: `cd ~/price-monitor && node -c web/js/dashboard.js`

Expected: 无语法错误

- [ ] **Step 6: Commit**

```bash
cd ~/price-monitor && git add web/js/dashboard.js && git commit -m "feat: add row click modal, edit save, dashboard trend chart"
```

---

### Task 8: custom.css样式扩展

**Files:**
- Modify: `web/css/custom.css`

- [ ] **Step 1: 添加Modal Tab样式**

```css
#productModal .nav-tabs {
    border-bottom: 1px solid #dee2e6;
}

#productModal .tab-content {
    max-height: 400px;
    overflow-y: auto;
}
```

- [ ] **Step 2: 添加图表区块样式**

```css
#dashboardTrendChart {
    max-height: 200px;
}

#modalTrendChart {
    max-height: 300px;
}
```

- [ ] **Step 3: 添加表格行hover样式**

```css
#productsTable tbody tr:hover {
    cursor: pointer;
    background-color: #f8f9fa;
}
```

- [ ] **Step 4: Commit**

```bash
cd ~/price-monitor && git add web/css/custom.css && git commit -m "feat: add modal tab and chart styles"
```

---

### Task 9: API端点测试

**Files:**
- Create: `tests/test_frontend_api.py`

- [ ] **Step 1: 编写PATCH测试**

```python
def test_update_product(client):
    # 注册并登录
    resp = client.post("/api/auth/register", json={"tenant_name": "T", "email": "t@test.com", "password": "123"})
    token = resp.json()["token"]

    # 创建商品
    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token}"}, json={"platform": "taobao", "product_id": "test", "product_url": "https://t.com"})
    product_id = resp.json()["id"]

    # 更新商品
    resp = client.patch(f"/api/products/{product_id}", headers={"Authorization": f"Bearer {token}"}, json={"product_name": "新名称", "target_price": 99.0})
    assert resp.status_code == 200
    assert resp.json()["product_name"] == "新名称"
```

- [ ] **Step 2: 编写history测试**

```python
def test_get_product_history(client):
    resp = client.post("/api/auth/register", json={"tenant_name": "T", "email": "h@test.com", "password": "123"})
    token = resp.json()["token"]

    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token}"}, json={"platform": "taobao", "product_id": "hist", "product_url": "https://h.com"})
    product_id = resp.json()["id"]

    resp = client.get(f"/api/products/{product_id}/history", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
```

- [ ] **Step 3: 编写alerts测试**

```python
def test_get_product_alerts(client):
    resp = client.post("/api/auth/register", json={"tenant_name": "T", "email": "a@test.com", "password": "123"})
    token = resp.json()["token"]

    resp = client.post("/api/products", headers={"Authorization": f"Bearer {token}"}, json={"platform": "taobao", "product_id": "alert", "product_url": "https://a.com"})
    product_id = resp.json()["id"]

    resp = client.get(f"/api/products/{product_id}/alerts", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
```

- [ ] **Step 4: 运行测试**

Run: `cd ~/price-monitor && .venv/bin/python -m pytest tests/test_frontend_api.py -v`

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
cd ~/price-monitor && git add tests/test_frontend_api.py && git commit -m "test: add frontend api endpoint tests"
```

---

### Task 10: 前端验证

**Files:**
- 无新增文件

- [ ] **Step 1: 启动API服务**

Run: `cd ~/price-monitor && .venv/bin/python scripts/start_api.py`

Expected: 服务启动成功

- [ ] **Step 2: 登录测试**

浏览器打开 http://127.0.0.1:8001/login 并登录

Expected: 成功跳转到Dashboard

- [ ] **Step 3: 验证走势图**

检查Dashboard底部是否显示价格走势图

Expected: Chart.js折线图正常渲染

- [ ] **Step 4: 验证Modal**

点击商品表格任意行

Expected: 弹出Modal，4个Tab可切换

- [ ] **Step 5: 验证编辑**

在基本信息Tab修改商品名称并保存

Expected: 保存成功，表格刷新

- [ ] **Step 6: 更新CLAUDE.md**

添加v0.6版本信息到CLAUDE.md

- [ ] **Step 7: Commit**

```bash
cd ~/price-monitor && git add CLAUDE.md && git commit -m "docs: update to v0.6-frontend-optimization"
```

---

**Plan Created**: 2026-05-26