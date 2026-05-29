# Dockerfile - 多阶段构建
# Stage 1: 依赖安装
FROM python:3.14-slim as builder

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 安装Python依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: 运行环境（含Playwright浏览器）
FROM python:3.14-slim as runtime

WORKDIR /app

# 安装Playwright浏览器依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Playwright Chromium依赖
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2t64 \
    libpango-1.0-0 \
    libcairo2 \
    libatspi2.0-0 \
    # 字体支持
    fonts-liberation \
    fonts-noto-color-emoji \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖
COPY --from=builder /usr/local/lib/python3.14/site-packages /usr/local/lib/python3.14/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 安装Playwright浏览器（Chromium）
RUN playwright install chromium

# 复制应用代码
COPY . .

# 创建必要目录
RUN mkdir -p /app/logs /app/browser_data

# 环境变量
ENV PYTHONUNBUFFERED=1
ENV CRAWL_HEADLESS=true

# 默认启动API服务
CMD ["python", "scripts/start_api.py"]