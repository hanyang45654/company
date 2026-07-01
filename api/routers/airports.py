"""机场 / 航空公司字典接口"""
from fastapi import APIRouter, Query
from typing import List, Optional
from api.database import get_db
from api.models import Airport, Airline

router = APIRouter(tags=["字典数据"])


@router.get("/api/airports", response_model=List[Airport])
def list_airports(search: Optional[str] = None):
    """获取所有机场列表，支持搜索"""
    with get_db() as db:
        if search:
            rows = db.execute(
                "SELECT * FROM airport WHERE code LIKE ? OR name LIKE ? OR city LIKE ?",
                (f"%{search}%", f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM airport ORDER BY code").fetchall()
        return [dict(r) for r in rows]


@router.get("/api/airports/{code}", response_model=Airport)
def get_airport(code: str):
    """获取单个机场信息"""
    with get_db() as db:
        row = db.execute("SELECT * FROM airport WHERE code = ?", (code.upper(),)).fetchone()
        if not row:
            return {"error": "机场不存在"}
        return dict(row)


@router.get("/api/airlines", response_model=List[Airline])
def list_airlines(search: Optional[str] = None):
    """获取所有航空公司列表，支持搜索"""
    with get_db() as db:
        if search:
            rows = db.execute(
                "SELECT * FROM airline WHERE code LIKE ? OR name_cn LIKE ?",
                (f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM airline ORDER BY code").fetchall()
        return [dict(r) for r in rows]


@router.get("/api/airlines/{code}", response_model=Airline)
def get_airline(code: str):
    """获取单个航空公司信息"""
    with get_db() as db:
        row = db.execute("SELECT * FROM airline WHERE code = ?", (code.upper(),)).fetchone()
        if not row:
            return {"error": "航空公司不存在"}
        return dict(row)
