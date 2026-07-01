"""
机场智能问数系统 — 数据解析入库脚本 (ETL)
功能：
  1. 创建 SQLite 数据库及表结构
  2. 导入 DBF 航班运控数据（张家界、衡阳）
  3. 导入 Excel 航班动态历史数据（长沙机场 EI）
  4. 构建机场/航空公司字典
"""

import os
import sys
import sqlite3
from datetime import datetime

import openpyxl
from dbfread import DBF

# ────────────────────────── 配置 ──────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "ai_yijing.db")

DBF_FILES = {
    "张家界.dbf": "DYG",
    "衡阳.dbf": "HNY",
}

XLSX_PATH = os.path.join(BASE_DIR, "dynflight_dynamic_flight_history_ib.xlsx")

# ─────────────── 机场字典 ───────────────
AIRPORTS = {
    "CSX": ("长沙黄花国际机场", "长沙", "湖南"),
    "DYG": ("张家界荷花国际机场", "张家界", "湖南"),
    "HNY": ("衡阳南岳机场", "衡阳", "湖南"),
    "PEK": ("北京首都国际机场", "北京", "北京"),
    "PKX": ("北京大兴国际机场", "北京", "北京"),
    "SHA": ("上海虹桥国际机场", "上海", "上海"),
    "PVG": ("上海浦东国际机场", "上海", "上海"),
    "CAN": ("广州白云国际机场", "广州", "广东"),
    "SZX": ("深圳宝安国际机场", "深圳", "广东"),
    "CTU": ("成都双流国际机场", "成都", "四川"),
    "TFU": ("成都天府国际机场", "成都", "四川"),
    "CKG": ("重庆江北国际机场", "重庆", "重庆"),
    "KMG": ("昆明长水国际机场", "昆明", "云南"),
    "XIY": ("西安咸阳国际机场", "西安", "陕西"),
    "WUH": ("武汉天河国际机场", "武汉", "湖北"),
    "NKG": ("南京禄口国际机场", "南京", "江苏"),
    "HGH": ("杭州萧山国际机场", "杭州", "浙江"),
    "XMN": ("厦门高崎国际机场", "厦门", "福建"),
    "HAK": ("海口美兰国际机场", "海口", "海南"),
    "SYX": ("三亚凤凰国际机场", "三亚", "海南"),
    "TAO": ("青岛胶东国际机场", "青岛", "山东"),
    "SHE": ("沈阳桃仙国际机场", "沈阳", "辽宁"),
    "DLC": ("大连周水子国际机场", "大连", "辽宁"),
    "HRB": ("哈尔滨太平国际机场", "哈尔滨", "黑龙江"),
    "URC": ("乌鲁木齐地窝堡国际机场", "乌鲁木齐", "新疆"),
    "CGO": ("郑州新郑国际机场", "郑州", "河南"),
    "TNA": ("济南遥墙国际机场", "济南", "山东"),
    "KHN": ("南昌昌北国际机场", "南昌", "江西"),
    "FOC": ("福州长乐国际机场", "福州", "福建"),
    "KWE": ("贵阳龙洞堡国际机场", "贵阳", "贵州"),
    "NNG": ("南宁吴圩国际机场", "南宁", "广西"),
    "LHW": ("兰州中川国际机场", "兰州", "甘肃"),
    "HET": ("呼和浩特白塔国际机场", "呼和浩特", "内蒙古"),
    "TSN": ("天津滨海国际机场", "天津", "天津"),
    "YNZ": ("盐城南洋国际机场", "盐城", "江苏"),
    "NTG": ("南通兴东国际机场", "南通", "江苏"),
    "XIC": ("西昌青山机场", "西昌", "四川"),
    "YCU": ("运城张孝机场", "运城", "山西"),
    "NAO": ("南充高坪机场", "南充", "四川"),
    "LXA": ("拉萨贡嘎国际机场", "拉萨", "西藏"),
    "ACF": ("阿拉尔塔里木机场", "阿拉尔", "新疆"),
    "DMK": ("曼谷廊曼国际机场", "曼谷", "泰国"),
}

AIRLINES = {
    "CA": "中国国际航空",
    "MU": "中国东方航空",
    "CZ": "中国南方航空",
    "3U": "四川航空",
    "ZH": "深圳航空",
    "MF": "厦门航空",
    "HU": "海南航空",
    "GS": "天津航空",
    "SC": "山东航空",
    "G5": "华夏航空",
    "BK": "奥凯航空",
    "8L": "祥鹏航空",
    "PN": "西部航空",
    "9C": "春秋航空",
    "DZ": "东海航空",
    "KY": "昆明航空",
    "TV": "西藏航空",
    "FU": "福州航空",
    "NS": "河北航空",
    "EU": "成都航空",
    "GJ": "长龙航空",
    "GT": "桂林航空",
    "QW": "青岛航空",
    "RY": "江西航空",
    "FD": "泰国亚洲航空",
}

# ─── DBF 字段映射 ───
DBF_COLUMNS = [
    ("DATE", "flight_date", "TEXT", "航班日期"),
    ("CYR", "carrier", "TEXT", "承运人"),
    ("DM", "airport_code", "TEXT", "所属机场代码"),
    ("SS", "region_code", "TEXT", "地区编码"),
    ("HBH", "flight_no", "TEXT", "航班号"),
    ("JX", "aircraft_type", "TEXT", "机型"),
    ("HBXZ", "flight_nature", "TEXT", "航班性质"),
    ("HX", "route", "TEXT", "航线"),
    ("HX0", "route_cn", "TEXT", "航线中文"),
    ("HXFL", "route_class", "TEXT", "航线分类"),
    ("HD", "segment", "TEXT", "航段"),
    ("HDFL", "segment_class", "TEXT", "航段分类"),
    ("ZDYZ", "max_payload", "INTEGER", "最大运载(kg)"),
    ("ZDZW", "max_seats", "INTEGER", "最大座位数"),
    ("PEYZ", "quota_payload", "INTEGER", "配额运载(kg)"),
    ("PEZW", "quota_seats", "INTEGER", "配额座位数"),
    ("KGYZ", "available_payload", "INTEGER", "可供运载(kg)"),
    ("KGZW", "available_seats", "INTEGER", "可供座位数"),
    ("IO", "is_off_in", "TEXT", "进出港标识 O=出港 I=进港"),
    ("JCN", "daily_freq", "INTEGER", "日班次"),
    ("QJSJ", "dep_arr_time", "TEXT", "起飞/降落时间"),
    ("CR", "adult_tickets", "INTEGER", "成人票数"),
    ("ET", "child_tickets", "INTEGER", "儿童票数"),
    ("YE", "infant_tickets", "INTEGER", "婴儿票数"),
    ("CRWH", "adult_fx", "INTEGER", "成人外汇"),
    ("ETWH", "child_fx", "INTEGER", "儿童外汇"),
    ("YEWH", "infant_fx", "INTEGER", "婴儿外汇"),
    ("XL", "luggage", "INTEGER", "行李(kg)"),
    ("YJ", "mail", "INTEGER", "邮件(kg)"),
    ("HW", "cargo", "INTEGER", "货物(kg)"),
    ("PBM", "ticket_code", "TEXT", "票面码信息"),
    ("XG", "is_related", "INTEGER", "是否相关"),
    ("BC", "is_schedule", "INTEGER", "是否班次"),
    ("JH", "aircraft_reg", "TEXT", "飞机注册号/计划"),
    ("WJHZ", "doc_summary", "INTEGER", "文件汇总"),
    ("XLJS", "luggage_settlement", "INTEGER", "行李结算"),
]

# ─── Excel 航班动态字段 ───
DYNAMIC_COLUMNS = [
    ("id", "INTEGER", "主键ID"),
    ("associated_id", "INTEGER", "关联ID"),
    ("normal_state", "TEXT", "正常状态 ARR/DEP"),
    ("abnormal_state", "TEXT", "不正常状态"),
    ("abnormal_state_reason", "TEXT", "不正常原因代码"),
    ("task", "TEXT", "任务标识"),
    ("exe_date", "TEXT", "执行日期"),
    ("plan_time", "TEXT", "计划时间"),
    ("zone", "TEXT", "航线地区"),
    ("airways_code", "TEXT", "航空公司二字码"),
    ("flight_no", "TEXT", "航班号"),
    ("is_off_in", "TEXT", "出港/进港"),
    ("craft_no", "TEXT", "机号"),
    ("craft_type", "TEXT", "机型"),
    ("craft_site", "TEXT", "停机位"),
    ("gate", "TEXT", "登机口"),
    ("belt", "TEXT", "行李转盘"),
    ("counter", "TEXT", "值机柜台"),
    ("start_station", "TEXT", "起飞站"),
    ("start_scheme_takeoff_time", "TEXT", "计划起飞时间"),
    ("start_alter_takeoff_time", "TEXT", "预计起飞时间"),
    ("start_real_takeoff_time", "TEXT", "实际起飞时间"),
    ("terminal_scheme_landing_time", "TEXT", "计划降落时间"),
    ("terminal_alter_landing_time", "TEXT", "预计降落时间"),
    ("terminal_real_landing_time", "TEXT", "实际降落时间"),
    ("terminal_station", "TEXT", "降落站"),
    ("nearest_station", "TEXT", "经停站"),
    ("nearest_real_takeoff_time", "TEXT", "经停站实际起飞时间"),
    ("airline_full", "TEXT", "航线全段"),
    ("airline_full_cn", "TEXT", "航线全段中文"),
    ("shared_flight_no", "TEXT", "共享航班号"),
    ("wheel_gear_on_time", "TEXT", "上轮档时间"),
    ("wheel_gear_off_time", "TEXT", "撤轮档时间"),
    ("carbin_door_open_time", "TEXT", "开舱门时间"),
    ("carbin_door_closed_time", "TEXT", "关舱门时间"),
    ("insert_time", "TEXT", "插入时间"),
    ("update_time", "TEXT", "更新时间"),
    ("ctot", "TEXT", "CTOT"),
    ("cobt", "TEXT", "COBT"),
    ("eobt", "TEXT", "EOBT"),
    ("tobt", "TEXT", "TOBT"),
]


# ═══════════ 数据库初始化 ═══════════

def init_database():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS airport (
            code        TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            city        TEXT,
            province    TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS airline (
            code        TEXT PRIMARY KEY,
            name_cn     TEXT NOT NULL
        )
    """)

    cols = ", ".join([f"{sname} {dtype}" for _, sname, dtype, _ in DBF_COLUMNS])
    c.execute(f"""
        CREATE TABLE IF NOT EXISTS flight_schedule (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT,
            {cols}
        )
    """)

    dcols = ", ".join([f"{cname} {dtype}" for cname, dtype, _ in DYNAMIC_COLUMNS])
    c.execute(f"""
        CREATE TABLE IF NOT EXISTS flight_dynamic (
            {dcols}
        )
    """)

    # 索引
    c.execute("CREATE INDEX IF NOT EXISTS idx_sch_date ON flight_schedule(flight_date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sch_airport ON flight_schedule(airport_code)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sch_carrier ON flight_schedule(carrier)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sch_io ON flight_schedule(is_off_in)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_dyn_date ON flight_dynamic(exe_date)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_dyn_start ON flight_dynamic(start_station)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_dyn_terminal ON flight_dynamic(terminal_station)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_dyn_airways ON flight_dynamic(airways_code)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_dyn_state ON flight_dynamic(normal_state)")

    conn.commit()
    conn.close()
    print(f"[OK] 数据库初始化完成: {DB_PATH}")


# ═══════════ 字典导入 ═══════════

def load_dictionaries():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM airport")
    for code, (name, city, province) in AIRPORTS.items():
        c.execute(
            "INSERT OR REPLACE INTO airport (code, name, city, province) VALUES (?, ?, ?, ?)",
            (code, name, city, province),
        )
    c.execute("DELETE FROM airline")
    for code, name_cn in AIRLINES.items():
        c.execute(
            "INSERT OR REPLACE INTO airline (code, name_cn) VALUES (?, ?)",
            (code, name_cn),
        )
    conn.commit()
    conn.close()
    print(f"[OK] 字典加载: {len(AIRPORTS)} 机场, {len(AIRLINES)} 航空公司")


# ═══════════ DBF 导入 ═══════════

def parse_bool(val):
    if isinstance(val, bool):
        return 1 if val else 0
    s = str(val).strip().upper()
    return 1 if s in ("TRUE", "YES", "1") else 0


def load_dbf_files():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    total = 0
    dbf_cols = [dbf for dbf, _, _, _ in DBF_COLUMNS]
    sql_cols = [sname for _, sname, _, _ in DBF_COLUMNS]
    placeholders = ", ".join(["?"] * len(sql_cols))

    for fname, _ in DBF_FILES.items():
        fpath = os.path.join(BASE_DIR, fname)
        if not os.path.exists(fpath):
            print(f"[WARN] 文件不存在: {fpath}")
            continue
        table = DBF(fpath, encoding="gbk")
        count = 0
        for rec in table:
            row = []
            for dbf_col in dbf_cols:
                val = rec.get(dbf_col)
                if dbf_col in ("XG", "BC"):
                    val = parse_bool(val)
                elif isinstance(val, str):
                    val = val.strip()
                row.append(val)
            c.execute(
                f"INSERT INTO flight_schedule (source_file, {', '.join(sql_cols)}) VALUES (?, {placeholders})",
                (fname, *row),
            )
            count += 1
        conn.commit()
        total += count
        print(f"[OK] {fname} → flight_schedule: {count} 条记录")
    conn.close()
    print(f"[OK] DBF 导入完成, 共 {total} 条记录")


# ═══════════ Excel 导入 ═══════════

def load_excel_data():
    if not os.path.exists(XLSX_PATH):
        print(f"[WARN] Excel 文件不存在: {XLSX_PATH}")
        return
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb["dynflight_dynamic_flight_histor"]
    headers = [cell.value for cell in ws[1]]
    col_names = [cname for cname, _, _ in DYNAMIC_COLUMNS]

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    placeholders = ", ".join(["?"] * len(col_names))
    col_list = ", ".join(col_names)
    c.execute("DELETE FROM flight_dynamic")
    count = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None:
            continue
        cleaned = []
        for val in row:
            if hasattr(val, "isoformat"):
                val = val.isoformat()
            cleaned.append(val)
        c.execute(
            f"INSERT INTO flight_dynamic ({col_list}) VALUES ({placeholders})",
            cleaned,
        )
        count += 1
    conn.commit()
    conn.close()
    wb.close()
    print(f"[OK] Excel → flight_dynamic: {count} 条记录")


# ═══════════ 验证 ═══════════

def verify_database():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    print("\n" + "=" * 60)
    print("  数据库验证报告")
    print("=" * 60)
    tables = [
        ("airport", "机场字典"),
        ("airline", "航空公司字典"),
        ("flight_schedule", "航班运控数据"),
        ("flight_dynamic", "航班动态数据"),
    ]
    for tname, tlabel in tables:
        c.execute(f"SELECT COUNT(*) FROM {tname}")
        cnt = c.fetchone()[0]
        print(f"  {tlabel:20s} ({tname:20s}): {cnt:>6} 条记录")
    print("-" * 60)
    c.execute(
        "SELECT airport_code, COUNT(*) FROM flight_schedule GROUP BY airport_code ORDER BY airport_code"
    )
    rows = c.fetchall()
    print("  运控数据按机场统计:")
    for code, cnt in rows:
        name = AIRPORTS.get(code, ("未知",))[0]
        print(f"    {code} ({name}): {cnt} 条")
    print()
    c.execute(
        "SELECT normal_state, COUNT(*) FROM flight_dynamic GROUP BY normal_state"
    )
    rows = c.fetchall()
    print("  动态数据按状态统计:")
    for state, cnt in rows:
        label = {"ARR": "进港", "DEP": "出港"}.get(state, state)
        print(f"    {state} ({label}): {cnt} 条")
    c.execute(
        "SELECT abnormal_state, COUNT(*) FROM flight_dynamic WHERE abnormal_state IS NOT NULL AND abnormal_state != '' GROUP BY abnormal_state"
    )
    rows = c.fetchall()
    if rows:
        print()
        print("  异常航班统计:")
        for state, cnt in rows:
            label = {"DLY": "延误", "CAN": "取消"}.get(state, state)
            print(f"    {state} ({label}): {cnt} 条")
    conn.close()
    print("=" * 60)


# ═══════════ 主流程 ═══════════

def main():
    print("=" * 60)
    print("  机场智能问数系统 - 数据解析入库")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 60)
    print()
    init_database()
    load_dictionaries()
    load_dbf_files()
    load_excel_data()
    verify_database()
    print("\n[完成] 数据库已生成: data/ai_yijing.db")


if __name__ == "__main__":
    main()
