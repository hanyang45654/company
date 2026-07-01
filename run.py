"""启动脚本：确保 sys.path 正确并启动 uvicorn"""
import sys
import os
import pathlib

# 将项目根目录加入 sys.path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 启动前自动清理过期的 .pyc 缓存，防止 stale bytecode 导致 AttributeError
_api_dir = os.path.join(project_root, "api")
for _pyc in pathlib.Path(_api_dir).rglob("*.pyc"):
    _pyc.unlink(missing_ok=True)

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[os.path.join(project_root, "api")],
    )
