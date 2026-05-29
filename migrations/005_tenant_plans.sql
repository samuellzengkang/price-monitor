-- migrations/005_tenant_plans.sql
-- 租户套餐与配额表

-- 套餐类型枚举
CREATE TYPE plan_type AS ENUM ('basic', 'pro', 'enterprise', 'trial');

-- 租户套餐表
CREATE TABLE IF NOT EXISTS tenant_plans (
    id SERIAL PRIMARY KEY,
    tenant_id INTEGER NOT NULL UNIQUE REFERENCES tenants(id),
    plan_type plan_type NOT NULL DEFAULT 'trial',
    max_products INTEGER NOT NULL DEFAULT 10,      -- 最大商品数
    max_crawls_per_day INTEGER NOT NULL DEFAULT 100, -- 每日最大爬取次数
    enabled_platforms_json TEXT DEFAULT '["taobao", "tmall"]', -- 启用平台(JSON格式)
    webhook_url TEXT,                               -- 租户级Webhook
    billing_customer_id TEXT,                       -- Stripe/Ping++客户ID（预留）
    billing_status VARCHAR(20) DEFAULT 'trial',     -- trial/active/suspended/cancelled
    trial_ends_at TIMESTAMPTZ,                       -- 试用结束时间
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_tenant_plans_tenant_id ON tenant_plans(tenant_id);
CREATE INDEX IF NOT EXISTS idx_tenant_plans_plan_type ON tenant_plans(plan_type);

-- 注释
COMMENT ON TABLE tenant_plans IS '租户套餐配额管理';
COMMENT ON COLUMN tenant_plans.max_products IS '最大商品数配额';
COMMENT ON COLUMN tenant_plans.enabled_platforms_json IS '启用平台列表(JSON格式)';
COMMENT ON COLUMN tenant_plans.billing_customer_id IS '支付平台客户ID（预留）';

-- 默认套餐配置
INSERT INTO tenant_plans (tenant_id, plan_type, max_products, max_crawls_per_day)
SELECT id, 'trial', 10, 100 FROM tenants
ON CONFLICT (tenant_id) DO NOTHING;

-- 套餐定价参考（注释）
COMMENT ON COLUMN tenant_plans.plan_type IS '套餐类型: trial(试用10SKU), basic(基础版50SKU¥99), pro(专业版200SKU¥299), enterprise(企业版1000SKU¥999)';