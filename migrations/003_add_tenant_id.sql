-- migrations/003_add_tenant_id.sql
-- 业务表添加tenant_id字段

-- 1. 商品表
ALTER TABLE products ADD COLUMN IF NOT EXISTS tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX IF NOT EXISTS idx_products_tenant_id ON products(tenant_id);

-- 修改唯一约束为租户内唯一
ALTER TABLE products DROP CONSTRAINT IF EXISTS uq_product_platform_sku;
ALTER TABLE products ADD CONSTRAINT uq_product_tenant_platform_sku
    UNIQUE (tenant_id, platform, product_id, COALESCE(sku_id, ''));

-- 2. 价格历史表
ALTER TABLE price_history ADD COLUMN IF NOT EXISTS tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX IF NOT EXISTS idx_price_history_tenant_id ON price_history(tenant_id);

-- 3. 告警规则表
ALTER TABLE alert_rules ADD COLUMN IF NOT EXISTS tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id);
CREATE INDEX IF NOT EXISTS idx_alert_rules_tenant_id ON alert_rules(tenant_id);

COMMENT ON COLUMN products.tenant_id IS '租户ID - 数据隔离';
COMMENT ON COLUMN price_history.tenant_id IS '租户ID - 数据隔离';
COMMENT ON COLUMN alert_rules.tenant_id IS '租户ID - 数据隔离';