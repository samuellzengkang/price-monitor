-- migrations/001_create_tenants.sql
-- 租户表

CREATE TABLE IF NOT EXISTS tenants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(50) UNIQUE NOT NULL,
    config JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

COMMENT ON TABLE tenants IS '租户表 - 每个注册用户创建一个租户';
COMMENT ON COLUMN tenants.slug IS '租户唯一标识，用于URL';
COMMENT ON COLUMN tenants.config IS '租户配置（套餐限制等），JSON格式';