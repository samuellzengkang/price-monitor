# v0.5-multi-tenant-saas

**版本**: v0.5-multi-tenant-saas  
**日期**: 2026-05-26  
**状态**: 开发完成，测试通过

## 功能概述

多租户SaaS架构实现，支持：
- JWT认证（邮箱+密码注册/登录）
- 租户数据隔离（tenant_id字段）
- Bootstrap 5专业前端UI
- 租户级API限流中间件

## 架构改动

### 新增文件
- `src/core/` - 核心模块（models/security/context）
- `src/domain/schemas.py` - Pydantic请求/响应模型
- `src/api/deps.py` - FastAPI依赖注入
- `src/api/routers/auth.py` - 认证路由
- `src/api/middleware.py` - 限流中间件
- `web/js/storage.js` - Token存储管理
- `web/js/api.js` - API封装
- `web/js/auth.js` - 认证逻辑
- `web/js/dashboard.js` - Dashboard业务
- `web/login.html` - Bootstrap登录页
- `web/register.html` - Bootstrap注册页
- `web/css/custom.css` - 自定义样式
- `migrations/*.sql` - DDL迁移脚本
- `tests/test_tenant_isolation.py` - 租户隔离测试

### 修改文件
- `src/models/product.py` - 添加tenant_id字段
- `src/api/app.py` - 新入口（多租户路由）
- `src/api/routers/products.py` - 租户隔离查询
- `web/dashboard.html` - Bootstrap+认证检查

## 测试结果

```
tests/test_tenant_isolation.py::test_tenant_isolation_products PASSED
tests/test_tenant_isolation.py::test_tenant_isolation_delete PASSED
tests/test_tenant_isolation.py::test_unauthorized_access PASSED
======================= 10 passed in 1.55s ========================
```

## 关键技术点

1. **租户隔离** - Repository层所有查询filter by tenant_id
2. **ContextVar** - 请求级租户上下文，无全局污染
3. **JWT认证** - jose库，24小时过期
4. **bcrypt兼容** - bcrypt 4.0.1配合passlib 1.7.4

## 启动命令

```bash
.venv/bin/python scripts/start_api.py
```

访问:
- Dashboard: http://127.0.0.1:8001/
- 登录: http://127.0.0.1:8001/login
- 注册: http://127.0.0.1:8001/register
## 文件清单

src/api/deps.py
src/api/routers/auth.py
src/api/middleware.py
web/login.html
web/register.html
tests/test_tenant_isolation.py
src/core/models.py
src/core/security.py
src/core/__init__.py
src/core/models_base.py
src/core/context.py
src/domain/schemas.py
migrations/001_create_tenants.sql
migrations/003_add_tenant_id.sql
migrations/002_create_users.sql
web/js/auth.js
web/js/dashboard.js
web/js/api.js
web/js/storage.js
web/css/custom.css
src/core/__pycache__/security.cpython-314.pyc
src/core/__pycache__/models_base.cpython-314.pyc
src/core/__pycache__/context.cpython-314.pyc
src/core/__pycache__/models.cpython-314.pyc
src/core/__pycache__/__init__.cpython-314.pyc
src/domain/__pycache__/schemas.cpython-314.pyc
