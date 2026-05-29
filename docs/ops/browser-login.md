# 浏览器Profile登录指南

**最后更新**: 2026-05-29

---

## 概述

各电商平台需要登录态才能获取价格。Playwright持久化Profile存储登录态，避免每次爬取重新登录。

---

## Profile目录结构

```
browser_data/
├── taobao/     # 淘宝/天猫登录态
├── jd/         # 京东登录态
├── 1688/       # 1688登录态（备用）
├── doudian/    # 抖店登录态（备用）
```

---

## 登录流程（各平台）

### 淘宝/天猫

```bash
# 1. 启动非headless模式
cd ~/price-monitor
.venv/bin/python scripts/test_crawler.py --platform taobao --url "https://www.taobao.com" --no-headless

# 2. 在浏览器中手动登录
#    - 扫码登录或账号密码登录
#    - 确认登录成功后关闭浏览器

# 3. 登录态自动保存到 browser_data/taobao/
```

### 京东

```bash
# 1. 启动非headless模式
.venv/bin/python scripts/test_crawler.py --platform jd --url "https://www.jd.com" --no-headless

# 2. 在浏览器中手动登录
#    - 京东扫码登录
#    - 确认登录成功后关闭浏览器

# 3. 登录态自动保存到 browser_data/jd/
```

---

## Cookie注入（高级）

如果无法通过浏览器登录，可手动注入Cookie：

```python
# 从已登录的浏览器复制Cookie
import json

cookies = [
    {"name": "pt_key", "value": "xxx", "domain": ".jd.com"},
    {"name": "pt_pin", "value": "xxx", "domain": ".jd.com"},
]

# 注入到Playwright上下文
await context.add_cookies(cookies)
```

---

## Profile有效期

| 平台 | 有效期 | 说明 |
|------|--------|------|
| 淘宝 | ~30天 | 需定期刷新 |
| 天猫 | ~30天 | 复用淘宝Profile |
| 京东 | ~30天 | pt_key有效期约30天 |

---

## 故障排查

### 问题: 登录态失效

**症状**: 爬取返回 `needs_manual` 或价格无法获取

**解决**:
1. 删除Profile目录重新登录
2. 或手动注入新鲜Cookie

```bash
# 删除Profile重新登录
rm -rf browser_data/jd/
.venv/bin/python scripts/test_crawler.py --platform jd --no-headless
```

### 问题: Profile占用磁盘过大

**解决**: Profile目录通常50-200MB，可定期清理旧数据：

```bash
# 清理缓存（保留Cookie）
rm -rf browser_data/*/Cache/
rm -rf browser_data/*/Code Cache/
```

---

## 生产环境建议

1. **定期刷新**: 每周手动刷新登录态
2. **多账号**: 使用多个Profile目录轮换（避免单账号封禁）
3. **监控**: 检查爬取失败率，及时刷新登录态

---

**维护者**: 爬虫工程团队