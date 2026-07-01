"""数据管理服务 — 文件解析入库、多机场管理、数据统计"""
import os
import sqlite3
from datetime import datetime
from typing import Optional

import openpyxl
from dbfread import DBF

from api.database import get_db, DB_PATH, BASE_DIR

# ─── 允许的文件类型 ───
ALLOWED_EXTENSIONS = {".dbf", ".xlsx", ".xls", ".csv"}
UPLOAD_DIR = os.path.join(BASE_DIR, "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ═══════════════════ 文件解析 ═══════════════════

def parse_file(filepath: str, filename: str) -> dict:
    """解析上传文件，返回结构化数据列表"""
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".dbf":
        return _parse_dbf(filepath, filename)
    elif ext in (".xlsx", ".xls"):
        return _parse_excel(filepath, filename)
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def _detect_airport(carrier: str, route: str, source_name: str) -> Optional[str]:
    """从数据中推断所属机场代码"""
    # 从文件名推断（如"张家界.dbf" → "DYG"）
    name_map = {"张家界": "DYG", "衡阳": "HNY", "长沙": "CSX", "长沙机场": "CSX"}
    for keyword, code in name_map.items():
        if keyword in source_name:
            return code
    # 从航段中检测本场
    if route:
        segments = route.split("-")
        if "CSX" in segments:
            return "CSX"
        if "DYG" in segments:
            return "DYG"
        if "HNY" in segments:
            return "HNY"
    return None


def _parse_dbf(filepath: str, filename: str) -> dict:
    """解析 DBF 文件"""
    table = DBF(filepath, encoding="gbk")
    # 字段映射 (DBF字段 → SQL字段)
    dbf_columns = [
        ("DATE", "flight_date"), ("CYR", "carrier"), ("DM", "airport_code"),
        ("SS", "region_code"), ("HBH", "flight_no"), ("JX", "aircraft_type"),
        ("HBXZ", "flight_nature"), ("HX", "route"), ("HX0", "route_cn"),
        ("HXFL", "route_class"), ("HD", "segment"), ("HDFL", "segment_class"),
        ("ZDYZ", "max_payload"), ("ZDZW", "max_seats"),
        ("PEYZ", "quota_payload"), ("PEZW", "quota_seats"),
        ("KGYZ", "available_payload"), ("KGZW", "available_seats"),
        ("IO", "is_off_in"), ("JCN", "daily_freq"), ("QJSJ", "dep_arr_time"),
        ("CR", "adult_tickets"), ("ET", "child_tickets"), ("YE", "infant_tickets"),
        ("CRWH", "adult_fx"), ("ETWH", "child_fx"), ("YEWH", "infant_fx"),
        ("XL", "luggage"), ("YJ", "mail"), ("HW", "cargo"),
        ("PBM", "ticket_code"), ("XG", "is_related"), ("BC", "is_schedule"),
        ("JH", "aircraft_reg"), ("WJHZ", "doc_summary"), ("XLJS", "luggage_settlement"),
    ]

    records = []
    for rec in table:
        row = {"source_file": filename}
        for dbf_field, sql_field in dbf_columns:
            val = rec.get(dbf_field)
            if dbf_field in ("XG", "BC") and isinstance(val, bool):
                val = 1 if val else 0
            elif isinstance(val, str):
                val = val.strip()
            row[sql_field] = val

        # 自动检测机场代码
        if not row.get("airport_code"):
            row["airport_code"] = _detect_airport(
                row.get("carrier", ""), row.get("route", ""), filename
            )
        records.append(row)

    # 统计信息
    dates = [r["flight_date"] for r in records if r.get("flight_date")]
    airport = records[0].get("airport_code") if records else None
    carriers = set(r["carrier"] for r in records if r.get("carrier"))

    return {
        "type": "flight_schedule",
        "airport_code": airport,
        "carriers": list(carriers),
        "total_records": len(records),
        "date_range": [min(dates), max(dates)] if dates else [],
        "fields": [s for _, s in dbf_columns],
        "records": records,
    }


def _parse_excel(filepath: str, filename: str) -> dict:
    """解析 Excel 航班动态数据"""
    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    headers = [cell.value for cell in ws[1]]
    col_names = [
        "id", "associated_id", "normal_state", "abnormal_state",
        "abnormal_state_reason", "task", "exe_date", "plan_time",
        "zone", "airways_code", "flight_no", "is_off_in", "craft_no",
        "craft_type", "craft_site", "gate", "belt", "counter",
        "start_station", "start_scheme_takeoff_time", "start_alter_takeoff_time",
        "start_real_takeoff_time", "terminal_scheme_landing_time",
        "terminal_alter_landing_time", "terminal_real_landing_time",
        "terminal_station", "nearest_station", "nearest_real_takeoff_time",
        "airline_full", "airline_full_cn", "shared_flight_no",
        "wheel_gear_on_time", "wheel_gear_off_time", "carbin_door_open_time",
        "carbin_door_closed_time", "insert_time", "update_time",
        "ctot", "cobt", "eobt", "tobt",
    ]

    records = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None:
            continue
        rec = {}
        for i, val in enumerate(row):
            if i < len(col_names):
                if hasattr(val, "isoformat"):
                    val = val.isoformat()
                rec[col_names[i]] = val
        rec["source_file"] = filename
        records.append(rec)

    wb.close()

    # 自动检测机场
    stations = set()
    for r in records:
        if r.get("start_station"):
            stations.add(r["start_station"])
        if r.get("terminal_station"):
            stations.add(r["terminal_station"])
    airport_code = _detect_airport("", "", filename)
    if not airport_code:
        for code in ("CSX", "DYG", "HNY"):
            if code in stations:
                airport_code = code
                break

    dates = set()
    for r in records:
        d = (r.get("exe_date") or "").split("T")[0]
        if d:
            dates.add(d)

    return {
        "type": "flight_dynamic",
        "airport_code": airport_code,
        "total_records": len(records),
        "date_range": [min(dates), max(dates)] if dates else [],
        "fields": col_names,
        "records": records,
    }


# ═══════════════════ 数据导入 ═══════════════════

def import_records(parsed: dict) -> dict:
    """将解析后的记录导入数据库"""
    table = parsed["type"]
    records = parsed["records"]
    if not records:
        return {"imported": 0, "message": "无数据可导入"}

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # 获取字段列表（排除 id）
    cols = [k for k in records[0].keys() if k != "id"]
    placeholders = ", ".join(["?"] * len(cols))
    col_str = ", ".join(cols)

    count = 0
    for rec in records:
        values = [rec.get(k) for k in cols]
        try:
            c.execute(
                f"INSERT INTO {table} ({col_str}) VALUES ({placeholders})",
                values,
            )
            count += 1
        except sqlite3.IntegrityError:
            continue  # 跳过重复 ID

    conn.commit()
    conn.close()

    return {
        "imported": count,
        "table": table,
        "airport_code": parsed["airport_code"],
        "date_range": parsed.get("date_range", []),
        "total_in_file": len(records),
    }


# ═══════════════════ 机场数据统计 ═══════════════════

def get_airport_summary() -> list:
    """获取各机场的数据概况"""
    with get_db() as db:
        # 运控数据
        schedule = db.execute("""
            SELECT a.code, a.name, a.city, a.province,
                   s.cnt as schedule_count,
                   s.min_date as sched_start,
                   s.max_date as sched_end
            FROM airport a
            LEFT JOIN (
                SELECT airport_code, COUNT(*) as cnt,
                       MIN(flight_date) as min_date,
                       MAX(flight_date) as max_date
                FROM flight_schedule
                GROUP BY airport_code
            ) s ON s.airport_code = a.code
            WHERE a.code IN ('CSX','DYG','HNY')
            ORDER BY a.code
        """).fetchall()

        # 动态数据
        dynamic = db.execute("""
            SELECT 'CSX' as code, COUNT(*) as cnt,
                   MIN(exe_date) as min_date,
                   MAX(exe_date) as max_date
            FROM flight_dynamic
        """).fetchone()

    result = []
    for row in schedule:
        result.append({
            "code": row["code"],
            "name": row["name"],
            "city": row["city"],
            "province": row["province"],
            "schedule_records": row["schedule_count"] or 0,
            "schedule_date_range": {
                "start": row["sched_start"],
                "end": row["sched_end"],
            } if row["schedule_count"] else None,
        })
    # 添加长沙动态数据
    if dynamic and dynamic["cnt"]:
        for r in result:
            if r["code"] == "CSX":
                r["dynamic_records"] = dynamic["cnt"]
                r["dynamic_date_range"] = {
                    "start": dynamic["min_date"],
                    "end": dynamic["max_date"],
                }
                break
    return result


# ═══════════════════ 文件上传 & 自动入库 ═══════════════════

def handle_file_upload(filepath: str, filename: str) -> dict:
    """上传 → 解析 → 入库 → 返回结果"""
    parsed = parse_file(filepath, filename)
    result = import_records(parsed)
    result["filename"] = filename
    result["airport_code"] = parsed.get("airport_code")
    result["fields_found"] = len(parsed.get("fields", []))
    result["date_range"] = parsed.get("date_range", [])
    return result


# ═══════════════════ 数据删除 ═══════════════════

def delete_airport_data(airport_code: str) -> dict:
    """删除指定机场的所有数据"""
    with get_db() as db:
        sched = db.execute(
            "DELETE FROM flight_schedule WHERE airport_code = ?",
            (airport_code.upper(),),
        ).rowcount
        # 动态数据没有 airport_code 字段，不删除
    return {
        "airport": airport_code.upper(),
        "deleted_schedule_records": sched,
        "message": f"已删除 {airport_code.upper()} 机场的 {sched} 条运控数据",
    }
