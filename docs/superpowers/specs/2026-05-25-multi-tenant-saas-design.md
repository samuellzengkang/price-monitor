# 价格监控SaaS多租户架构设计文档

**设计日期**: 2026-05-25
**项目**: price-monitor
**目标**: 将单租户MVP改造为多租户SaaS架构

---

## 一、设计决策汇总

| 决策点 | 选择 | 理由 |
|--------|------|------|
| **定价方案** | MVP阶段暂不设计 | 先验证技术架构，商业模式后续细化 |
| **多租户隔离** | 共享表+tenant_id字段 | 最简单，适合快速启动，PostgreSQL原生支持 |
| **认证方式** | 组合方案，MVP先邮箱+密码 | 最快上线验证，后续扩展微信OAuth等 |
| **API限流** | FastAPI中间件（内存计数器） | 无外部依赖，MVP阶段足够 |
| **前端UI** | Bootstrap 5专业框架 | 避免AI化设计，成熟稳定 |

---

## 二、整体架构

### 2.1 目录结构

```
price-monitor/
├── src/
│   ├── core/                    # 核心模块（新增）
│   │   ├── __init__.py
│   │   ├── tenant.py           # Tenant模型+上下文管理
│   │   ├── auth.py             # JWT认证+邮箱注册
│   │   ├── security.py         # 密码哈希+Token生成
│   │   └── context.py          # 租户上下文（request级）
│   │
│   ├── domain/                  # 业务领域模型（重构）
│   │   ├── __init__.py
│   │   ├── product.py          # Product + tenant_id
│   │   ├── price_history.py    # PriceHistory + tenant_id
│   │   ├── alert_rule.py       # AlertRule + tenant_id
│   │   ├── tenant_config.py    # 租户配置（套餐/限制）
│   │   └── schemas.py          # Pydantic请求/响应模型
│   │
│   ├── api/                     # API层（重构）
│   │   ├── __init__.py
│   │   ├── app.py              # FastAPI应用入口
│   │   ├── deps.py             # 依赖注入（get_tenant/get_user）
│   │   ├── middleware.py       # 限流中间件
│   │   └── routers/
│   │       ├── auth.py         # 注册/登录/登出
│   │       ├── products.py     # 商品管理（租户隔离）
│   │       ├── prices.py       # 价格查询（租户隔离）
│   │       ├── alerts.py       # 告警规则（租户隔离）
│   │       ├── monitor.py      # 监控触发
│   │       └── tenant.py       # 租户管理（预留）
│   │
│   ├── infrastructure/          # 基础设施层（重构）
│   │   ├── __init__.py
│   │   ├── db/
│   │   │   ├── session.py      # 数据库会话管理
│   │   │   ├── repositories/   # 数据仓库（租户隔离）
│   │   │   │   ├── product_repo.py
│   │   │   │   ├── price_repo.py
│   │   │   │   ├── alert_repo.py
│   │   │   │   └── tenant_repo.py
│   │   │   └── migrations/     # DDL迁移脚本
│   │   ├── crawler/
│   │   │   ├── base.py         # 爬虫基类
│   │   │   ├── taobao.py
│   │   │   ├── jd.py
│   │   │   └── ...
│   │   └── notifier/
│   │       ├── base.py         # 推送基类
│   │       ├── wecom.py
│   │       ├── feishu.py
│   │       └── dingtalk.py
│   │
│   └── config.py               # 全局配置（保留）
│
├── web/                        # Dashboard前端（改造）
│   ├── index.html              # 入口页（品牌展示）
│   ├── login.html              # 登录页（Bootstrap）
│   ├── register.html           # 注册页（Bootstrap）
│   ├── dashboard.html          # 主Dashboard（Bootstrap+DataTables）
│   ├── css/
│   │   └ custom.css            # 自定义样式
│   └── js/
│       ├── auth.js             # 认证逻辑
│       ├── api.js              # API调用（带Token）
│       ├── storage.js          # Token存储管理
│       └── dashboard.js        # 业务逻辑
│
├── migrations/                 # DDL迁移
│   ├── 001_create_tenants.sql
│   ├── 002_create_users.sql
│   └── 003_add_tenant_id.sql
│
├── tests/
│   ├── test_auth.py
│   ├── test_tenant_isolation.py
│   └── test_api.py
│
└── docs/
    └── architecture.md         # 架构文档
```

---

## 三、核心模块设计

### 3.1 Tenant模型

```python
# src/core/tenant.py

class Tenant(Base):
    """租户模型"""
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)        # 租户名称/公司名
    slug = Column(String(50), unique=True)            # 租户标识（URL用）
    config = Column(JSON, default={})                 # 套餐配置（预留）
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # 关联
    users = relationship("User", back_populates="tenant")
    products = relationship("Product", back_populates="tenant")
```

### 3.2 User模型

```python
# src/core/auth.py

class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    role = Column(String(20), default="member")       # admin/member（预留）
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    last_login = Column(DateTime)

    tenant = relationship("Tenant", back_populates="users")
```

### 3.3 租户上下文管理

```python
# src/core/context.py

from contextvars import ContextVar

_current_tenant: ContextVar[Tenant] = ContextVar("current_tenant")
_current_user: ContextVar[User] = ContextVar("current_user")

def get_current_tenant() -> Tenant:
    return _current_tenant.get()

def get_current_user() -> User:
    return _current_user.get()

def set_tenant_context(tenant: Tenant, user: User):
    _current_tenant.set(tenant)
    _current_user.set(user)
```

### 3.4 JWT认证流程

```
注册: POST /api/auth/register
  → 验证邮箱唯一性
  → 创建Tenant（自动生成slug）
  → 创建User（密码哈希）
  → 返回JWT Token

登录: POST /api/auth/login
  → 验证邮箱+密码
  → 生成JWT Token（含user_id + tenant_id）
  → 返回Token + User信息

认证: 每个API请求
  → Header: Authorization: Bearer <token>
  → 中间件解析Token
  → 设置租户上下文
```

---

## 四、数据库改造设计

### 4.1 DDL迁移脚本

```sql
-- migrations/001_create_tenants.sql
CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL,
    config JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- migrations/002_create_users.sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id),
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(200) NOT NULL,
    role VARCHAR(20) DEFAULT 'member',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP
);

CREATE INDEX idx_users_tenant_id ON users(tenant_id);
CREATE INDEX idx_users_email ON users(email);

-- migrations/003_add_tenant_id.sql
-- 商品表
ALTER TABLE products ADD COLUMN tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX idx_products_tenant_id ON products(tenant_id);
ALTER TABLE products DROP CONSTRAINT IF EXISTS uq_product_platform_sku;
ALTER TABLE products ADD CONSTRAINT uq_product_tenant_platform_sku
    UNIQUE (tenant_id, platform, product_id, sku_id);

-- 价格历史表
ALTER TABLE price_history ADD COLUMN tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX idx_price_history_tenant_id ON price_history(tenant_id);

-- 告警规则表
ALTER TABLE alert_rules ADD COLUMN tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX idx_alert_rules_tenant_id ON alert_rules(tenant_id);
```

### 4.2 业务模型改造

所有业务表添加`tenant_id`字段，并修改唯一约束为租户内唯一：

- Product: `tenant_id + platform + product_id + sku_id` 唯一
- PriceHistory: 添加tenant_id，按租户查询
- AlertRule: 添加tenant_id，按租户查询

### 4.3 数据仓库模式

```python
# src/infrastructure/db/repositories/product_repo.py

class ProductRepository:
    def get_by_tenant(self, tenant_id: int) -> List[Product]:
        return self.session.query(Product).filter(Product.tenant_id == tenant_id).all()

    def get_by_id(self, tenant_id: int, product_id: int) -> Optional[Product]:
        return self.session.query(Product).filter(
            Product.id == product_id,
            Product.tenant_id == tenant_id  # 强制租户隔离
        ).first()

    def create(self, tenant_id: int, data: dict) -> Product:
        product = Product(tenant_id=tenant_id, **data)
        self.session.add(product)
        self.session.commit()
        return product

    def count_by_tenant(self, tenant_id: int) -> int:
        return self.session.query(Product).filter(
            Product.tenant_id == tenant_id,
            Product.is_active == True
        ).count()
```

---

## 五、API层设计

### 5.1 FastAPI应用入口

```python
# src/api/app.py

app = FastAPI(title="价格监控SaaS API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"])
app.add_middleware(TenantRateLimitMiddleware)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(products.router, prefix="/api/products", tags=["商品"])
app.include_router(prices.router, prefix="/api/prices", tags=["价格"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["告警"])
app.include_router(monitor.router, prefix="/api/monitor", tags=["监控"])
```

### 5.2 依赖注入

```python
# src/api/deps.py

async def get_current_user(token: str = Depends(HTTPBearer()), db: Session = Depends(get_db)) -> User:
    payload = verify_token(token.credentials)
    if not payload:
        raise HTTPException(401, "Invalid token")

    user = get_user_by_id(db, payload["user_id"])
    if not user or not user.is_active:
        raise HTTPException(401, "User inactive")

    set_tenant_context(user.tenant, user)
    return user

async def get_current_tenant(user: User = Depends(get_current_user)) -> Tenant:
    return user.tenant
```

### 5.3 API路由示例

```python
# src/api/routers/products.py

@router.get("/", response_model=List[ProductResponse])
async def list_products(tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    repo = ProductRepository(db)
    return repo.get_by_tenant(tenant.id)

@router.post("/", response_model=ProductResponse)
async def create_product(data: ProductCreate, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    repo = ProductRepository(db)
    return repo.create(tenant.id, data.dict())

@router.delete("/{product_id}")
async def delete_product(product_id: int, tenant: Tenant = Depends(get_current_tenant), db: Session = Depends(get_db)):
    repo = ProductRepository(db)
    product = repo.get_by_id(tenant.id, product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    repo.delete(product)
    return {"message": "Deleted"}
```

---

## 六、限流中间件设计

### 6.1 FastAPI中间件

```python
# src/api/middleware.py

class TenantRateLimitMiddleware(BaseHTTPMiddleware):
    RATE_LIMITS = {
        "/api/products": 60,    # 商品操作：60次/分钟
        "/api/prices": 100,     # 价格查询：100次/分钟
        "/api/alerts": 30,      # 告警配置：30次/分钟
        "/api/monitor": 10,     # 监控触发：10次/分钟
        "default": 120,
    }

    _counters = defaultdict(dict)  # 内存计数器
    _lock = threading.Lock()

    def check_rate_limit(self, tenant_id: int, path: str) -> bool:
        # 检查1分钟窗口内请求量
        now = datetime.now()
        window_start = now - timedelta(minutes=1)

        with self._lock:
            # 清理过期记录
            self._counters[tenant_id][path] = [
                ts for ts in self._counters[tenant_id].get(path, [])
                if ts > window_start
            ]

            current_count = len(self._counters[tenant_id].get(path, []))
            limit = self.get_limit(path)

            if current_count >= limit:
                return False

            self._counters[tenant_id][path].append(now)
            return True

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/auth"):
            return await call_next(request)

        tenant_id = request.headers.get("X-Tenant-ID")
        if tenant_id and not self.check_rate_limit(int(tenant_id), request.url.path):
            raise HTTPException(429, "Rate limit exceeded")

        return await call_next(request)
```

---

## 七、前端设计（Bootstrap 5）

### 7.1 UI框架

- **Bootstrap 5**: CDN引入，MIT许可，成熟稳定
- **DataTables**: 专业表格组件，支持排序/分页/搜索
- **自定义CSS**: 覆盖Bootstrap默认色，调整阴影和交互

### 7.2 页面清单

| 页面 | 功能 | 组件 |
|------|------|------|
| `login.html` | 邮箱+密码登录 | Bootstrap表单、错误提示 |
| `register.html` | 注册（创建租户+用户） | Bootstrap表单、验证提示 |
| `dashboard.html` | 商品列表、统计卡片、添加Modal | DataTables、Bootstrap卡片、Modal |

### 7.3 认证流程

```javascript
// web/js/storage.js
const TokenStorage = {
    TOKEN_KEY: 'pm_token',
    USER_KEY: 'pm_user',
    set(token, user) { localStorage.setItem(this.TOKEN_KEY, token); localStorage.setItem(this.USER_KEY, JSON.stringify(user)); },
    get() { return localStorage.getItem(this.TOKEN_KEY); },
    getUser() { const u = localStorage.getItem(this.USER_KEY); return u ? JSON.parse(u) : null; },
    clear() { localStorage.removeItem(this.TOKEN_KEY); localStorage.removeItem(this.USER_KEY); },
    isValid() { return !!this.get(); }
};

// web/js/api.js
class ApiClient {
    getHeaders() { return { 'Authorization': `Bearer ${TokenStorage.get()}` }; }
    async request(method, path, data) {
        const res = await fetch(`/api${path}`, { method, headers: this.getHeaders(), body: data ? JSON.stringify(data) : null });
        if (res.status === 401) { TokenStorage.clear(); window.location.href = '/login.html'; }
        return res.json();
    }
}
```

---

## 八、实现计划

### 8.1 开发阶段

| 阶段 | 任务 | 工时 | 交付物 |
|------|------|------|--------|
| **Phase 1** | Tenant/User模型 + JWT认证 | 2天 | core/模块完整 |
| **Phase 2** | DDL迁移 + tenant_id字段 | 1天 | migrations/脚本 |
| **Phase 3** | Repository层（多租户） | 1天 | repositories/完整 |
| **Phase 4** | API层重构 + 依赖注入 | 2天 | routers/改造完成 |
| **Phase 5** | 限流中间件 | 0.5天 | middleware.py |
| **Phase 6** | 前端改造 | 1.5天 | login/register/dashboard |
| **Phase 7** | 测试验证 | 1天 | test_*.py |

**总工时**: 8天（约2周）

### 8.2 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| 数据迁移失败 | 历史数据丢失 | 先备份，分批迁移，DEFAULT 1避免NOT NULL报错 |
| 租户隔离遗漏 | 数据泄露 | 每个Repository强制加tenant_id过滤 |
| Token过期 | 用户频繁登录 | 前端401自动跳转登录页 |
| 限流计数器丢失 | 重启后限流失效 | MVP阶段接受，后续改Redis |

---

## 九、验收标准

| 标准 | 验证方法 |
|------|----------|
| 租户A无法访问租户B数据 | 创建两个租户，交叉请求返回404 |
| JWT认证生效 | 无Token请求返回401 |
| 限流生效 | 快速请求返回429 |
| 前端专业UI | Bootstrap样式，无AI化设计感 |
| 注册登录流程完整 | 邮箱注册→登录→Dashboard |

---

## 十、后续扩展预留

| 功能 | 预留点 |
|------|--------|
| 微信OAuth登录 | User模型role字段预留，auth路由预留扩展点 |
| 套餐配额限制 | Tenant.config JSON字段，Repository.count_by_tenant方法 |
| 计费系统 | Tenant模型预留config字段 |
| Redis限流 | middleware设计可替换为Redis计数器 |