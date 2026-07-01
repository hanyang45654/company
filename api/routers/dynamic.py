"""航班动态数据接口 v2 - 修复 SQL"""
from fastapi import APIRouter, Query
from typing import Optional
from api.database import get_db
from api.models import PaginatedResponse, StatsCollection, StatsResponse

router = APIRouter(tags=["航班动态数据"])


def _where(conditions, params):
    if not conditions:
        return "", params
    return " WHERE " + " AND ".join(conditions), params


@router.get("/api/dynamic", response_model=PaginatedResponse)
def list_dynamic(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    normal_state: Optional[str] = None,
    abnormal_state: Optional[str] = None,
    airways_code: Optional[str] = None,
    start_station: Optional[str] = None,
    terminal_station: Optional[str] = None,
    exe_date: Optional[str] = None,
):
    conditions, params = [], []
    if normal_state:
        conditions.append("normal_state = ?"); params.append(normal_state.upper())
    if abnormal_state:
        conditions.append("abnormal_state = ?"); params.append(abnormal_state.upper())
    if airways_code:
        conditions.append("airways_code = ?"); params.append(airways_code.upper())
    if start_station:
        conditions.append("start_station = ?"); params.append(start_station.upper())
    if terminal_station:
        conditions.append("terminal_station = ?"); params.append(terminal_station.upper())
    if exe_date:
        conditions.append("exe_date = ?"); params.append(exe_date)
    where, p = _where(conditions, params)

    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{where}", p).fetchone()[0]
        offset = (page - 1) * page_size
        rows = db.execute(
            f"SELECT * FROM flight_dynamic{where} ORDER BY exe_date, plan_time LIMIT ? OFFSET ?",
            p + [page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "page_size": page_size, "items": [dict(r) for r in rows]}


@router.get("/api/dynamic/stats", response_model=StatsCollection)
def dynamic_stats(exe_date: Optional[str] = None, start_station: Optional[str] = None):
    conditions, params = [], []
    if exe_date:
        conditions.append("exe_date = ?"); params.append(exe_date)
    if start_station:
        conditions.append("start_station = ?"); params.append(start_station.upper())
    where, p = _where(conditions, params)

    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{where}", p).fetchone()[0]
        state_stats = db.execute(
            f"SELECT normal_state, COUNT(*) as cnt FROM flight_dynamic{where} GROUP BY normal_state", p
        ).fetchall()
        abnormal = db.execute(
            f"SELECT COUNT(*) FROM flight_dynamic{where}", p
        ).fetchone()[0]

        # 延误和取消
        a_conds, a_params = conditions[:], params[:]
        a_conds.append("abnormal_state IS NOT NULL AND abnormal_state != ''")
        a_where, a_p = _where(a_conds, a_params)
        abnormal = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{a_where}", a_p).fetchone()[0]

        delay_rate = round(abnormal / total * 100, 2) if total > 0 else 0

        # 延误原因 TOP5
        r_conds, r_params = conditions[:], params[:]
        r_conds.append("abnormal_state_reason IS NOT NULL AND abnormal_state_reason != ''")
        r_where, r_p = _where(r_conds, r_params)
        delay_reasons = db.execute(
            f"SELECT abnormal_state_reason, COUNT(*) as cnt FROM flight_dynamic{r_where} "
            f"GROUP BY abnormal_state_reason ORDER BY cnt DESC LIMIT 5", r_p
        ).fetchall()

        latest = db.execute(f"SELECT MAX(exe_date) FROM flight_dynamic{where}", p).fetchone()[0] or "未知"

    arr = next((r["cnt"] for r in state_stats if r["normal_state"] == "ARR"), 0)
    dep = next((r["cnt"] for r in state_stats if r["normal_state"] == "DEP"), 0)
    stats = [
        StatsResponse(label="总航班数", value=total),
        StatsResponse(label="进港(ARR)", value=arr),
        StatsResponse(label="出港(DEP)", value=dep),
        StatsResponse(label="异常航班数", value=abnormal),
        StatsResponse(label="航班准点率", value=f"{100 - delay_rate}%"),
        StatsResponse(label="数据最新日期", value=latest),
    ]
    detail = "延误原因TOP5:\n" + ("\n".join([f"  {r['abnormal_state_reason']}: {r['cnt']} 次" for r in delay_reasons]) if delay_reasons else "  无")
    return StatsCollection(title="航班动态统计", stats=stats)


@router.get("/api/dynamic/{dynamic_id}")
def get_dynamic(dynamic_id: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM flight_dynamic WHERE id = ?", (dynamic_id,)).fetchone()
        if not row:
            return {"error": "记录不存在"}
        return dict(row)
