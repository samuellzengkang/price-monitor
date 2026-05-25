"""启动API服务

前台运行，用户可Ctrl+C停止
"""

import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import config

print("=" * 60)
print("价格监控API服务")
print("=" * 60)
print(f"Host: {config.API_HOST}")
print(f"Port: {config.API_PORT}")
print(f"Dashboard: http://{config.API_HOST}:{config.API_PORT}/")
print(f"API Docs: http://{config.API_HOST}:{config.API_PORT}/docs")
print("=" * 60)
print("提示: 按 Ctrl+C 停止服务")
print("=" * 60)

# 启动uvicorn
subprocess.run([
    sys.executable, "-m", "uvicorn",
    "src.api.app:app",
    "--host", config.API_HOST,
    "--port", str(config.API_PORT),
    "--reload"
], cwd=Path(__file__).parent.parent)