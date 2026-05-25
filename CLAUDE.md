# 价格监控MVP

**项目**: ~/price-monitor/ | **技术栈**: Python/Playwright/FastAPI/PostgreSQL
**当前版本**: v0.5-multi-tenant-saas | **归档**: ~/price-monitor/.archive/

---

## 多租户SaaS架构（v0.5）

### 认证流程

| 端点 | 功能 | 认证 |
|------|------|------|
| `/api/auth/register` | 注册新用户+创建租户 | 无需认证 |
| `/api/auth/login` | 登录获取JWT Token | 无需认证 |
| `/api/products/*` | 商品管理（租户隔离） | Bearer Token |
| `/api/prices/*` | 价格查询（租户隔离） | Bearer Token |
| `/api/alerts/*` | 告警规则（租户隔离） | Bearer Token |

### 租户隔离机制

```
JWT Token → payload.tenant_id → ContextVar → Repository层filter(tenant_id)
```

所有业务表（products/price_history/alert_rules）添加 `tenant_id` 字段。

### 前端页面

| 页面 | 路径 | 技术栈 |
|------|------|--------|
| 登录 | `/login` | Bootstrap 5 |
| 注册 | `/register` | Bootstrap 5 |
| Dashboard | `/` | Bootstrap 5 + DataTables |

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
│  API层: FastAPI (auth/products/prices/alerts)       │
│  认证层: JWT Token + TenantContext (ContextVar)     │
│  数据层: PostgreSQL (tenant_id隔离)                 │
│  爬虫层: Taobao/JD/1688/Doudian → Playwright       │
│  告警层: PriceAlertEngine → WeCom/Feishu/DingTalk   │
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
| `/api/prices/latest` | GET | 最新价格列表 |
| `/api/alerts/` | GET/POST/DELETE | 告警规则 |
| `/api/monitor/run` | POST | 触发监控 |
| `/api/stats` | GET | 统计信息 |
| `/login` | GET | 登录页面 |
| `/register` | GET | 注册页面 |
| `/` | GET | Dashboard页面 |

---

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | PostgreSQL连接 | ✅ 必需 |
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
| **v0.5** | **多租户SaaS架构** | **13KB** |

---

## 访问地址

启动后访问：
- Dashboard: http://127.0.0.1:8001/
- 登录: http://127.0.0.1:8001/login
- 注册: http://127.0.0.1:8001/register
- API文档: http://127.0.0.1:8001/docs

---

**最后更新**: 2026-05-26 | **版本**: v0.5-multi-tenant-saas | **状态**: 开发完成