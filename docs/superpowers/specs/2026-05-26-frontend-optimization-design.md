# 前端优化设计文档

**版本**: v0.6-frontend-optimization  
**日期**: 2026-05-26  
**基于**: v0.5-multi-tenant-saas

---

## 功能范围

### 价格走势图（Dashboard）

- 位置：Dashboard底部新增区块
- 类型：Chart.js简单折线图
- 数据：展示所有商品近30天价格变化
- 交互：点击折线点显示具体价格和时间

### 商品详情Modal

点击商品表格任意行弹出Modal，包含4个Tab：

| Tab | 功能 |
|------|------|
| **基本信息** | 编辑商品名称、目标价格、监控状态 |
| **价格走势** | Chart.js折线图，该商品历史价格 |
| **告警规则** | 查看/添加/删除该商品的告警规则 |
| **价格历史** | DataTables表格，每次抓取记录 |

---

## 架构设计

```
Dashboard页面
├── 顶部导航（现有）
├── 统计卡片（现有）
├── 商品表格（改造）
│   └── 操作列：[详情按钮] [删除按钮]
│   └── 点击行：打开详情Modal
└── 价格走势图区块（新增）
    └── Chart.js多商品折线图

商品详情Modal（新增）
├── Modal Header：商品名称 + 平台标签
├── Tab Navigation：基本信息 | 价格走势 | 告警规则 | 价格历史
├── Tab Content
│   ├── 基本信息：编辑表单 + 保存按钮
│   ├── 价格走势：Chart.js单商品折线图
│   ├── 告警规则：规则列表 + 添加按钮 + 删除按钮
│   └── 价格历史：DataTables表格（日期、价格、状态）
└── Modal Footer：关闭按钮
```

---

## API端点

### 新增端点

| 端点 | 方法 | 功能 | 认证 |
|------|------|------|------|
| `/api/products/{id}` | PATCH | 更新商品信息 | Bearer Token |
| `/api/products/{id}/history` | GET | 获取价格历史 | Bearer Token |
| `/api/products/{id}/alerts` | GET | 获取商品告警规则 | Bearer Token |

### 端点详情

**PATCH /api/products/{id}**
```json
// Request
{
  "product_name": "新名称",
  "target_price": 99.00,
  "is_active": true
}
// Response
{
  "id": 1,
  "product_name": "新名称",
  "target_price": 99.00,
  "is_active": true
}
```

**GET /api/products/{id}/history**
```json
// Response
[
  {
    "crawl_time": "2026-05-26T10:00:00",
    "price": 88.50,
    "crawl_status": "success"
  },
  ...
]
```

**GET /api/products/{id}/alerts**
```json
// Response
[
  {
    "id": 1,
    "rule_type": "price_drop",
    "threshold": 0.05,
    "is_active": true
  },
  ...
]
```

---

## 技术栈

### 图表库

**Chart.js 4.x** - CDN加载

```html
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
```

选择理由：
- 轻量（~60KB）
- Bootstrap风格兼容
- 简单折线图足够满足需求
- CDN加载无需npm

### UI组件

- **Bootstrap 5 Tabs** - Modal内Tab切换
- **Bootstrap 5 Modal** - 商品详情弹窗
- **DataTables** - 价格历史表格（现有）

---

## 文件改动清单

### 新增文件

| 文件 | 功能 |
|------|------|
| `web/js/charts.js` | Chart.js封装（Dashboard走势图 + Modal走势图） |

### 修改文件

| 文件 | 改动 |
|------|------|
| `web/dashboard.html` | 添加价格走势图区块、商品详情Modal |
| `web/js/dashboard.js` | Modal交互逻辑、行点击事件 |
| `web/js/api.js` | 添加updateProduct、getHistory、getAlerts方法 |
| `web/css/custom.css` | Modal样式、图表区块样式 |
| `src/api/routers/products.py` | 添加PATCH端点、history和alerts路由 |
| `src/domain/schemas.py` | 添加ProductUpdate schema |

---

## 数据流

### Dashboard价格走势图

```
页面加载 → api.getProducts() → 获取商品列表
         → api.getPrices() → 获取最新价格
         → charts.renderDashboardTrend() → Chart.js渲染
```

### 商品详情Modal

```
点击商品行 → 获取product_id
           → api.getProduct(id) → 基本信息
           → api.getHistory(id) → 价格历史数据
           → api.getAlerts(id) → 告警规则
           → Modal.show() → 渲染各Tab内容
```

### 编辑保存

```
编辑表单 → 修改字段 → 点击保存
         → api.updateProduct(id, data) → PATCH请求
         → 成功 → 刷新商品表格
         → 失败 → 显示错误提示
```

---

## 样式规范

### 颜色方案（延续现有）

| 元素 | 颜色 |
|------|------|
| 主色调 | #2563eb (Bootstrap primary) |
| 成功/上涨 | #28a745 |
| 下跌 | #dc3545 |
| 图表线条 | #2563eb |
| 图表网格 | #e2e8f0 |

### Modal尺寸

- 宽度：modal-lg (800px)
- Tab高度：自适应，最大400px滚动

---

## 实现优先级

| 优先级 | 功能 | 原因 |
|--------|------|------|
| P0 | 商品详情Modal框架 | 基础容器 |
| P0 | 基本信息Tab + 编辑API | 核心功能 |
| P1 | 价格走势Tab + Chart.js | 用户最关注 |
| P1 | Dashboard走势图 | 全局概览 |
| P2 | 告警规则Tab | 可后续添加 |
| P2 | 价格历史Tab | 可后续添加 |

---

## 验收标准

1. Dashboard底部显示价格走势图，至少显示5个商品的价格曲线
2. 点击商品表格行，弹出详情Modal
3. Modal内可切换4个Tab
4. 基本信息Tab可编辑并保存商品信息
5. 价格走势Tab显示Chart.js折线图
6. 告警规则Tab显示该商品所有规则
7. 价格历史Tab显示DataTables表格

---

**设计完成**: 2026-05-26