"""机场智能问数系统 - FastAPI 主入口"""
import logging
import os
import sys

# 加载 .env 文件（必须在其他导入之前）
from dotenv import load_dotenv
_env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_env_path):
    load_dotenv(_env_path)

# ── 全局日志配置 ──
# 不依赖 basicConfig（会被 uvicorn 覆盖），直接配置项目 logger
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

_formatter = logging.Formatter(
    "%(asctime)s | %(levelname)-7s | %(name)-16s | %(message)s",
    datefmt="%m-%d %H:%M:%S",
)

# 文件 handler
_fh = logging.FileHandler(os.path.join(LOG_DIR, "api.log"), encoding="utf-8")
_fh.setLevel(logging.DEBUG)
_fh.setFormatter(_formatter)

# 控制台 handler
_ch = logging.StreamHandler(sys.stdout)
_ch.setLevel(logging.INFO)
_ch.setFormatter(_formatter)

# 给我们的每个模块 logger 显式绑定 handler
for _name in ("query", "nl2sql", "vector_index"):
    _lg = logging.getLogger(_name)
    _lg.setLevel(logging.DEBUG)
    _lg.addHandler(_fh)
    _lg.addHandler(_ch)
    _lg.propagate = False  # 不冒泡到 root，避免 uvicorn 干扰

# 降低第三方库日志噪音
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routers import airports, schedule, dynamic, analytics, query, management

app = FastAPI(
    title="机场智能问数系统 API",
    description="基于 DBF 航班数据的智能问答、分析与可视化后端服务",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(airports.router)
app.include_router(schedule.router)
app.include_router(dynamic.router)
app.include_router(analytics.router)
app.include_router(query.router)
app.include_router(management.router)


@app.get("/")
def root():
    return {
        "name": "机场智能问数系统",
        "version": "1.0.0",
        "endpoints": {
            "字典数据": "/api/airports, /api/airlines",
            "运控数据": "/api/schedule[/stats/{id}]",
            "动态数据": "/api/dynamic[/stats/{id}]",
            "数据分析": "/api/analytics/*",
            "智能问数": "/api/query",
            "数据管理": "/api/management/*",
            "接口文档": "/docs",
        },
    }


@app.get("/api/health")
def health():
    from api.database import DB_PATH, get_db
    import os

    db_exists = os.path.exists(DB_PATH)
    db_ok = False
    table_count = 0
    if db_exists:
        try:
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
                table_count = len(rows)
                db_ok = True
        except Exception:
            db_ok = False

    return {
        "status": "ok" if db_ok else "error",
        "database": {"exists": db_exists, "connected": db_ok, "tables": table_count},
    }
@app.get("/api/debug/path")
def debug_path():
    import api.routers.query as qmod
    return {"path": qmod.__file__, "has_vague": "vague_keywords" in dir(qmod)}
