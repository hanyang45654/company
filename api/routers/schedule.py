"""航班运控数据接口 (DBF) v2 - 修复 SQL"""
from fastapi import APIRouter, Query
from typing import List, Optional
from api.database import get_db
from api.models import FlightSchedule, PaginatedResponse, StatsCollection, StatsResponse

router = APIRouter(tags=["航班运控数据"])


def _where_clause(conditions: list, params: list) -> str:
    """安全构建 WHERE 子句"""
    if not conditions:
        return "", params
    return " WHERE " + " AND ".join(conditions), params


@router.get("/api/schedule", response_model=PaginatedResponse)
def list_schedule(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    airport: Optional[str] = None,
    carrier: Optional[str] = None,
    flight_date: Optional[str] = None,
    is_off_in: Optional[str] = None,
    route: Optional[str] = None,
):
    conditions, params = [], []
    if airport:
        conditions.append("airport_code = ?"); params.append(airport.upper())
    if carrier:
        conditions.append("carrier = ?"); params.append(carrier.upper())
    if flight_date:
        conditions.append("flight_date = ?"); params.append(flight_date)
    if is_off_in:
        conditions.append("is_off_in = ?"); params.append(is_off_in.upper())
    if route:
        conditions.append("route LIKE ?"); params.append(f"%{route.upper()}%")

    where, p = _where_clause(conditions, params)
    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM flight_schedule{where}", p).fetchone()[0]
        offset = (page - 1) * page_size
        rows = db.execute(
            f"SELECT * FROM flight_schedule{where} ORDER BY flight_date, carrier, flight_no LIMIT ? OFFSET ?",
            p + [page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "page_size": page_size, "items": [dict(r) for r in rows]}


@router.get("/api/schedule/stats", response_model=StatsCollection)
def schedule_stats(airport: Optional[str] = None, flight_date: Optional[str] = None):
    conditions, params = [], []
    if airport:
        conditions.append("s.airport_code = ?"); params.append(airport.upper())
    if flight_date:
        conditions.append("s.flight_date = ?"); params.append(flight_date)
    where, p = _where_clause(conditions, params)

    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM flight_schedule s{where}", p).fetchone()[0]

        airports = db.execute(
            f"SELECT a.name, COUNT(*) as cnt FROM flight_schedule s "
            f"LEFT JOIN airport a ON a.code = s.airport_code{where} "
            f"GROUP BY s.airport_code ORDER BY cnt DESC", p
        ).fetchall()

        io = db.execute(
            f"SELECT SUM(CASE WHEN s.is_off_in='O' THEN 1 ELSE 0 END) as ob, "
            f"SUM(CASE WHEN s.is_off_in='I' THEN 1 ELSE 0 END) as ib "
            f"FROM flight_schedule s{where}", p
        ).fetchone()

        seats = db.execute(f"SELECT SUM(s.available_seats) FROM flight_schedule s{where}", p).fetchone()[0] or 0
        tickets = db.execute(
            f"SELECT SUM(s.adult_tickets + s.child_tickets + s.infant_tickets) FROM flight_schedule s{where}", p
        ).fetchone()[0] or 0

        r_conds, r_params = conditions[:], params[:]
        r_conds.append("s.route_cn != ''")
        r_where, r_p = _where_clause(r_conds, r_params)
        top = db.execute(
            f"SELECT s.route_cn, COUNT(*) as cnt FROM flight_schedule s{r_where} "
            f"GROUP BY s.route_cn ORDER BY cnt DESC LIMIT 5", r_p
        ).fetchall()

    stats = [
        StatsResponse(label="总航班记录", value=total),
        StatsResponse(label="出港航班", value=io["ob"] or 0),
        StatsResponse(label="进港航班", value=io["ib"] or 0),
        StatsResponse(label="可供座位总数", value=seats),
        StatsResponse(label="总客票数", value=tickets),
    ]
    detail = "\n".join([f"  {r['name'] or '未知'}: {r['cnt']} 条" for r in airports])
    if top:
        detail += "\n热门航线:\n" + "\n".join([f"  {r['route_cn']}: {r['cnt']} 班次" for r in top])
    return StatsCollection(title="航班运控统计", stats=stats)


@router.get("/api/schedule/{schedule_id}", response_model=FlightSchedule)
def get_schedule(schedule_id: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM flight_schedule WHERE id = ?", (schedule_id,)).fetchone()
        if not row:
            return {"error": "记录不存在"}
        return dict(row)
