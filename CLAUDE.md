# 价格监控MVP

**项目**: ~/price-monitor/ | **技术栈**: Python/Playwright/FastAPI/PostgreSQL
**当前版本**: v0.7-phase0-complete | **归档**: ~/price-monitor/.archive/

---

## 多租户SaaS架构（v0.7）

### 认证流程

| 端点 | 功能 | 认证 |
|------|------|------|
| `/api/auth/register` | 注册新用户+创建租户 | 无需认证 |
| `/api/auth/login` | 登录获取JWT Token | 无需认证 |
| `/api/products/*` | 商品管理（租户隔离） | Bearer Token |
| `/api/prices/*` | 价格查询（租户隔离） | Bearer Token |
| `/api/alerts/*` | 告警规则（租户隔离） | Bearer Token |
| `/api/monitor/*` | 监控任务（租户隔离） | Bearer Token |
| `/api/stats` | 统计信息（租户隔离） | Bearer Token |

### 租户隔离机制

```
JWT Token → payload.tenant_id → ContextVar → Repository层filter(tenant_id)
```

**全路由租户隔离（v0.7完成）**:
- ✅ products: ProductRepository + Depends(get_current_tenant)
- ✅ prices: PriceRepository + Depends(get_current_tenant)
- ✅ alerts: AlertRepository + Depends(get_current_tenant)
- ✅ monitor: tenant_id参数传递 + Depends(get_current_tenant)
- ✅ stats: tenant_id过滤 + Depends(get_current_tenant)

### API限流（v0.7完成）

| 端点 | 限制 | 说明 |
|------|------|------|
| `/api/monitor/run` | 10次/小时/租户 | 防止滥用监控触发 |
| `/api/products` | 60次/分钟/租户 | 商品操作限流 |
| `/api/prices` | 100次/分钟/租户 | 价格查询限流 |
| `/api/alerts` | 30次/分钟/租户 | 告警配置限流 |

### 前端页面

| 页面 | 路径 | 技术栈 |
|------|------|--------|
| 登录 | `/login` | Bootstrap 5 |
| 注册 | `/register` | Bootstrap 5 |
| Dashboard | `/` | Bootstrap 5 + DataTables + Chart.js |

---

## 前端优化（v0.6）

### 新增功能

| 功能 | 说明 |
|------|------|
| 价格走势图 | Dashboard底部Chart.js折线图，展示5个商品近30天价格 |
| 商品详情Modal | 点击商品行弹出，含4个Tab |
| 商品编辑 | 基本信息Tab可编辑名称、目标价格、监控状态 |
| 价格走势Tab | Modal内单商品价格历史图表 |
| 告警规则Tab | 显示该商品的告警规则列表 |
| 价格历史Tab | DataTables表格显示每次抓取记录 |

### 新增API端点

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/products/{id}` | PATCH | 更新商品信息 |
| `/api/products/{id}/history` | GET | 获取价格历史 |
| `/api/products/{id}/alerts` | GET | 获取商品告警规则 |

---

## 爬虫验证状态（v0.4）

| 平台 | 状态 | 验证结果 | 说明 |
|------|------|---------|------|
| 天猫/淘宝 | ✅ 已验证 | ¥8.78爬取成功 | JavaScript提取动态CSS Modules |
| JD京东 | ⏸️ 暂时跳过 | 需特殊权限商品 | h5st签名反爬，普通商品待验证 |
| 1688 | ⏸️ 暂时跳过 | 待验证 | 用户决定暂不监控 |
| 抖店 | ⏳ 待验证 | 待测试 | 需用户提供URL |

---

## 架构概览

```
┌─────────────────────────────────────────────────────┐
│  Web层: Bootstrap Dashboard → http://127.0.0.1:8001 │
│  API层: FastAPI (auth/products/prices/alerts/stats) │
│  认证层: JWT Token + TenantContext (ContextVar)     │
│  数据层: PostgreSQL (tenant_id隔离)                 │
│  爬虫层: Taobao/JD/1688/Doudian → Playwright       │
│  告警层: PriceAlertEngine → WeCom/Feishu/DingTalk   │
│  限流层: TenantRateLimitMiddleware (租户级)         │
└─────────────────────────────────────────────────────┘
```

---

## 核心命令

```bash
# 启动API服务（多租户）
.venv/bin/python scripts/start_api.py

# 运行数据库迁移（首次部署必需）
.venv/bin/python scripts/run_migrations.py
.venv/bin/python scripts/create_default_tenant.py

# 测试爬虫（显示浏览器窗口便于登录）
.venv/bin/python scripts/test_crawler.py --platform taobao --url "商品URL" --no-headless

# 运行租户隔离测试
.venv/bin/python -m pytest tests/test_tenant_isolation.py -v
```

---

## API路由

| 路径 | 方法 | 功能 |
|------|------|------|
| `/api/auth/register` | POST | 注册（创建租户+用户） |
| `/api/auth/login` | POST | 登录（返回JWT） |
| `/api/products/` | GET/POST/DELETE | 商品管理（租户隔离） |
| `/api/products/{id}` | PATCH | 更新商品信息 |
| `/api/products/{id}/history` | GET | 价格历史 |
| `/api/products/{id}/alerts` | GET | 商品告警规则 |
| `/api/prices/latest` | GET | 最新价格列表 |
| `/api/alerts/` | GET/POST/DELETE | 告警规则 |
| `/api/monitor/run` | POST | 触发监控 |
| `/api/monitor/status` | GET | 监控状态 |
| `/api/stats` | GET | 统计信息 |
| `/login` | GET | 登录页面 |
| `/register` | GET | 注册页面 |
| `/` | GET | Dashboard页面 |

---

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | PostgreSQL连接 | ✅ 必需 |
| `JWT_SECRET` | JWT密钥（至少32字符） | ✅ 必需 |
| `WECOM_WEBHOOK_URL` | 企业微信推送 | 预留 |
| `FEISHU_WEBHOOK_URL` | 飞书推送 | 预留 |
| `DINGTALK_WEBHOOK_URL` | 钉钉推送 | 预留 |
| `CRAWL_HEADLESS` | 无头模式 | true |

---

## 归档版本

| 版本 | 功能 | 压缩包 |
|------|------|--------|
| v0.1 | 爬虫+入库+推送 | 49KB |
| v0.2 | 告警引擎+规则管理 | 59KB |
| v0.3 | RESTful API+Dashboard | 77KB |
| v0.4 | 爬虫验证状态记录 | - |
| v0.5 | 多租户SaaS架构 | 13KB |
| v0.6 | 前端优化 | - |
| **v0.7** | **Phase 0完成（全路由租户隔离+限流）** | **-** |

---

## 访问地址

启动后访问：
- Dashboard: http://127.0.0.1:8001/
- 登录: http://127.0.0.1:8001/login
- 注册: http://127.0.0.1:8001/register
- API文档: http://127.0.0.1:8001/docs

---

**最后更新**: 2026-05-29 | **版本**: v0.7-phase0-complete | **状态**: Phase 0完成