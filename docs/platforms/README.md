# 平台支持矩阵

**最后更新**: 2026-05-29 | **版本**: v0.8

---

## 支持状态总览

| 平台 | 状态 | 说明 | 启用 |
|------|------|------|------|
| 淘宝 | ✅ PRODUCTION_READY | 已验证，动态CSS Modules提取 | ✅ |
| 天猫 | ✅ PRODUCTION_READY | 复用淘宝爬虫，已验证 | ✅ |
| 京东 | ⚠️ TESTING | h5st反爬挑战，分层策略L1-L4 | ⏸️ |
| 1688 | ❌ DISABLED | 用户决定暂不监控 | ❌ |
| 抖店 | ❌ DISABLED | 待用户提供URL验证 | ❌ |

---

## 配置说明

### 启用平台配置

在 `.env` 文件中配置：

```bash
# 启用平台列表（逗号分隔）
ENABLED_PLATFORMS=taobao,tmall
```

### API端点

| 端点 | 说明 |
|------|------|
| `GET /api/platforms` | 获取所有平台配置 |
| `GET /api/platforms/enabled` | 获取启用平台列表（前端下拉框） |
| `GET /api/platforms/{platform}/status` | 获取单个平台状态 |

---

## 新平台接入流程

1. **创建爬虫类**: 在 `src/crawlers/` 目录创建 `{platform}.py`
2. **注册爬虫**: 在 `src/crawlers/registry.py` 添加映射
3. **配置状态**: 在 `src/crawlers/platform_adapter.py` 更新 `PLATFORM_CONFIG`
4. **编写文档**: 在 `docs/platforms/` 创建 `{platform}.md`
5. **测试验证**: 运行 `scripts/test_crawler.py --platform {platform}`
6. **启用平台**: 更新 `.env` 的 `ENABLED_PLATFORMS`

---

## 平台状态定义

| 状态 | 含义 | 是否启用 |
|------|------|---------|
| `production_ready` | 已验证可用于生产 | 可启用 |
| `testing` | 测试中，部分失败 | 不建议启用 |
| `disabled` | 显式禁用 | 不启用 |
| `not_supported` | 不支持 | 不启用 |

---

## 前端集成

商品表单下拉框应调用 `/api/platforms/enabled` 获取选项：

```javascript
// 获取启用平台列表
fetch('/api/platforms/enabled')
  .then(res => res.json())
  .then(data => {
    const platforms = data.platforms; // ['taobao', 'tmall']
    // 渲染下拉选项...
  });
```

---

## 禁用平台请求处理

当请求禁用平台时，API返回400：

```json
{
  "detail": "platform_not_supported",
  "message": "1688平台已禁用，暂不支持"
}
```

---

**维护者**: 爬虫工程团队