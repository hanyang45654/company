"""分析统计接口 v2 - 修复 peak_times SQL"""
from fastapi import APIRouter, Query
from typing import Optional
from api.database import get_db
from api.models import StatsCollection, StatsResponse

router = APIRouter(tags=["数据分析"])


def _where(conditions, params):
    if not conditions:
        return "", params
    return " WHERE " + " AND ".join(conditions), params


@router.get("/api/analytics/delay-rate", response_model=StatsCollection)
def delay_rate(airport: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None):
    conditions, params = [], []
    if start_date:
        conditions.append("exe_date >= ?"); params.append(start_date)
    if end_date:
        conditions.append("exe_date <= ?"); params.append(end_date)
    where, p = _where(conditions, params)

    with get_db() as db:
        total = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{where}", p).fetchone()[0]

        dly_conds, dly_params = conditions[:], params[:]
        dly_conds.append("abnormal_state = 'DLY'")
        dly_where, dly_p = _where(dly_conds, dly_params)
        delayed = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{dly_where}", dly_p).fetchone()[0]

        can_conds, can_params = conditions[:], params[:]
        can_conds.append("abnormal_state = 'CAN'")
        can_where, can_p = _where(can_conds, can_params)
        cancelled = db.execute(f"SELECT COUNT(*) FROM flight_dynamic{can_where}", can_p).fetchone()[0]

        normal = total - delayed - cancelled
        normal_pct = round(normal / total * 100, 2) if total > 0 else 0
        delay_pct = round(delayed / total * 100, 2) if total > 0 else 0
        cancel_pct = round(cancelled / total * 100, 2) if total > 0 else 0

    stats = [
        StatsResponse(label="航班总数", value=total),
        StatsResponse(label="正常航班", value=f"{normal} ({normal_pct}%)"),
        StatsResponse(label="延误航班", value=f"{delayed} ({delay_pct}%)"),
        StatsResponse(label="取消航班", value=f"{cancelled} ({cancel_pct}%)"),
        StatsResponse(label="航班准点率", value=f"{normal_pct}%"),
    ]
    return StatsCollection(title="航班延误率分析", stats=stats)


@router.get("/api/analytics/passenger-flow", response_model=StatsCollection)
def passenger_flow(airport: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None):
    conditions, params = [], []
    if airport:
        conditions.append("airport_code = ?"); params.append(airport.upper())
    if start_date:
        conditions.append("flight_date >= ?"); params.append(start_date)
    if end_date:
        conditions.append("flight_date <= ?"); params.append(end_date)
    where, p = _where(conditions, params)

    with get_db() as db:
        row = db.execute(f"""
            SELECT SUM(adult_tickets + child_tickets + infant_tickets) as total_pax,
                   SUM(adult_tickets) as adults, SUM(child_tickets) as children,
                   SUM(infant_tickets) as infants, SUM(luggage) as total_luggage,
                   SUM(cargo) as total_cargo, SUM(available_seats) as total_seats,
                   AVG(adult_tickets * 1.0 / NULLIF(available_seats, 0)) * 100 as avg_load,
                   COUNT(DISTINCT flight_date) as active_days
            FROM flight_schedule{where}
        """, p).fetchone()

        t = row["total_pax"] or 0; s = row["total_seats"] or 0
        avg = round(row["avg_load"], 2) if row["avg_load"] else 0
        daily = round(t / row["active_days"], 0) if (row["active_days"] or 0) > 0 else 0

    stats = [
        StatsResponse(label="旅客总量", value=int(t)),
        StatsResponse(label="成人", value=int(row["adults"] or 0)),
        StatsResponse(label="儿童", value=int(row["children"] or 0)),
        StatsResponse(label="婴儿", value=int(row["infants"] or 0)),
        StatsResponse(label="平均客座率", value=f"{avg}%"),
        StatsResponse(label="日均旅客量", value=int(daily)),
        StatsResponse(label="行李总量(kg)", value=int(row["total_luggage"] or 0)),
        StatsResponse(label="货物总量(kg)", value=int(row["total_cargo"] or 0)),
    ]
    return StatsCollection(title="旅客流量分析", stats=stats)


@router.get("/api/analytics/airline-rank", response_model=list)
def airline_rank(by: str = Query("flights"), limit: int = Query(10, ge=1, le=50)):
    with get_db() as db:
        order = "total_passengers DESC" if by == "passengers" else "flight_count DESC"
        rows = db.execute(f"""
            SELECT s.carrier, a.name_cn as airline_name,
                   COUNT(*) as flight_count,
                   SUM(s.adult_tickets + s.child_tickets + s.infant_tickets) as total_passengers
            FROM flight_schedule s
            LEFT JOIN airline a ON a.code = s.carrier
            GROUP BY s.carrier
            ORDER BY {order} LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


@router.get("/api/analytics/daily-trend")
def daily_trend(airport: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None):
    """每日旅客量/航班量趋势（用于折线图）"""
    conditions, params = [], []
    if airport:
        conditions.append("airport_code = ?"); params.append(airport.upper())
    if start_date:
        conditions.append("flight_date >= ?"); params.append(start_date)
    if end_date:
        conditions.append("flight_date <= ?"); params.append(end_date)
    where, p = _where(conditions, params)

    with get_db() as db:
        rows = db.execute(f"""
            SELECT flight_date,
                   COUNT(*) as flight_count,
                   SUM(adult_tickets + child_tickets + infant_tickets) as total_pax,
                   SUM(luggage + cargo + mail) as total_cargo
            FROM flight_schedule{where}
            GROUP BY flight_date
            ORDER BY flight_date
        """, p).fetchall()
    return [dict(r) for r in rows]


@router.get("/api/analytics/peak-times")
def peak_times(airport: Optional[str] = None):
    conditions, params = [], []
    conditions.append("dep_arr_time IS NOT NULL AND dep_arr_time != ''")
    if airport:
        conditions.append("airport_code = ?"); params.append(airport.upper())
    where, p = _where(conditions, params)

    with get_db() as db:
        rows = db.execute(f"""
            SELECT 
                CASE 
                    WHEN CAST(SUBSTR(dep_arr_time, 1, 2) AS INTEGER) < 6 THEN '00-06 凌晨'
                    WHEN CAST(SUBSTR(dep_arr_time, 1, 2) AS INTEGER) < 12 THEN '06-12 上午'
                    WHEN CAST(SUBSTR(dep_arr_time, 1, 2) AS INTEGER) < 18 THEN '12-18 下午'
                    ELSE '18-24 晚间'
                END as time_slot,
                COUNT(*) as flight_count,
                SUM(adult_tickets + child_tickets + infant_tickets) as total_passengers
            FROM flight_schedule{where}
            GROUP BY time_slot
            ORDER BY 
                MIN(CAST(SUBSTR(dep_arr_time, 1, 2) AS INTEGER))
        """, p).fetchall()
    return [dict(r) for r in rows]
