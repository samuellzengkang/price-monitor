-- migrations/004_crawl_jobs.sql
-- 爬取任务记录表

CREATE TABLE IF NOT EXISTS crawl_jobs (
    id SERIAL PRIMARY KEY,
    tenant_id INTEGER NOT NULL REFERENCES tenants(id),
    job_type VARCHAR(20) NOT NULL DEFAULT 'scheduled',  -- scheduled/manual/manual_single
    status VARCHAR(20) NOT NULL DEFAULT 'pending',      -- pending/running/success/failed/partial
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    products_total INTEGER DEFAULT 0,
    products_success INTEGER DEFAULT 0,
    products_failed INTEGER DEFAULT 0,
    alerts_triggered INTEGER DEFAULT 0,
    error_msg TEXT,
    trigger_source VARCHAR(20),                         -- scheduler/manual/api
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_crawl_jobs_tenant_id ON crawl_jobs(tenant_id);
CREATE INDEX IF NOT EXISTS idx_crawl_jobs_status ON crawl_jobs(status);
CREATE INDEX IF NOT EXISTS idx_crawl_jobs_started_at ON crawl_jobs(started_at);

-- 注释
COMMENT ON TABLE crawl_jobs IS '爬取任务执行记录';
COMMENT ON COLUMN crawl_jobs.tenant_id IS '租户ID - 任务归属';
COMMENT ON COLUMN crawl_jobs.job_type IS '任务类型: scheduled(调度)/manual(手动)/manual_single(单商品)';
COMMENT ON COLUMN crawl_jobs.status IS '执行状态: pending/running/success/failed/partial';
COMMENT ON COLUMN crawl_jobs.trigger_source IS '触发来源: scheduler/manual/api';