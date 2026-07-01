"""NL2SQL 服务 — 使用 DeepSeek API 将自然语言转为 SQL 查询

异常处理策略：
- 所有异常在函数内部捕获，返回 {"error": "<分类>: <详情>"} dict
- 绝不向上抛出异常，调用方只处理 error dict
- 日志记录完整上下文，方便生产排查
"""
import json
import logging
import os
import re
import sqlite3
import traceback
from typing import Optional, List

from openai import OpenAI, APIError, APITimeoutError, APIConnectionError, RateLimitError, AuthenticationError

from api.database import get_db, DB_PATH

logger = logging.getLogger("nl2sql")

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

if not DEEPSEEK_API_KEY:
    logger.warning("DEEPSEEK_API_KEY 未设置，NL2SQL 功能将不可用。请在 .env 文件中配置。")

FIELD_DESCRIPTIONS = {
    "flight_date": "航班日期, 格式 MM/DD/YY 如 06/01/25 表示2025年6月1日",
    "carrier": "承运人/航空公司二字码, 如 3U(四川航空), CA(国航), MU(东航), CZ(南航)",
    "airport_code": "所属机场代码, DYG=张家界, HNY=衡阳, CSX=长沙",
    "flight_no": "航班号(纯数字), 不含承运人前缀",
    "aircraft_type": "机型, 如 32A(A320), 738(B737-800), 320(A320)",
    "route": "航线, 格式 出发-到达, 如 DYG-NKG(张家界-南京)",
    "route_cn": "航线中文简称, 如 庸-宁(张家界-南京)",
    "route_class": "航线分类, DOM=国内, INT=国际",
    "segment": "航段, 同 route",
    "is_off_in": "进出港, O=出港(从本场起飞), I=进港(到达本场)",
    "dep_arr_time": "起飞/降落时刻, 格式 HH:MM",
    "adult_tickets": "成人票销售数",
    "child_tickets": "儿童票销售数",
    "infant_tickets": "婴儿票销售数",
    "available_seats": "可供座位数(飞机总座位)",
    "max_payload": "最大运载(kg)",
    "available_payload": "可供运载(kg)",
    "luggage": "行李(kg)",
    "cargo": "货物(kg)",
    "aircraft_reg": "飞机注册号",
    "normal_state": "航班状态, ARR=进港/到达, DEP=出港/起飞",
    "abnormal_state": "异常状态, DLY=延误, CAN=取消, 空=正常",
    "airways_code": "航空公司二字码, 同 carrier",
    "craft_type": "机型, 同 aircraft_type",
    "start_station": "起飞站(机场三字码), 如 CSX(长沙), PEK(北京), SHA(上海)",
    "terminal_station": "降落站(机场三字码)",
    "start_real_takeoff_time": "实际起飞时间",
    "terminal_real_landing_time": "实际降落时间",
    "airline_full_cn": "航线全段中文, 如 北京首都-长沙",
    "shared_flight_no": "共享航班号(代码共享)",
}

SAFETY_RULES = """
安全规则：
1. 只生成 SELECT，禁用 DELETE/UPDATE/INSERT/DROP/ALTER/CREATE
2. 允许 WITH (CTE)
3. 用中文别名标注字段
4. 日期字段 flight_date 格式为 MM/DD/YY，用 LIKE 或字符串比较
5. 查询某机场数据用 airport_code = 'DYG' 或 start_station = 'CSX'
"""

FEW_SHOT_EXAMPLES = [
    {
        "question": "衡阳机场有多少航班？",
        "sql": "SELECT COUNT(*) AS 航班总数 FROM flight_schedule WHERE airport_code = 'HNY'",
    },
    {
        "question": "张家界机场有多少出港航班？",
        "sql": "SELECT COUNT(*) AS 出港航班数 FROM flight_schedule WHERE airport_code = 'DYG' AND is_off_in = 'O'",
    },
    {
        "question": "衡阳机场平均客座率是多少？",
        "sql": "SELECT ROUND(AVG((adult_tickets + child_tickets + infant_tickets) * 100.0 / available_seats), 2) AS 平均客座率 FROM flight_schedule WHERE airport_code = 'HNY' AND available_seats > 0",
    },
    {
        "question": "哪个航空公司旅客量最多？",
        "sql": "SELECT carrier AS 航空公司, SUM(adult_tickets + child_tickets + infant_tickets) AS 总旅客量 FROM flight_schedule GROUP BY carrier ORDER BY 总旅客量 DESC LIMIT 1",
    },
    {
        "question": "6月份的航班延误率是多少？",
        "sql": "SELECT ROUND(SUM(CASE WHEN abnormal_state = 'DLY' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS 延误率 FROM flight_dynamic WHERE exe_date LIKE '2025-06%'",
    },
    {
        "question": "张家界有哪些热门航线？",
        "sql": "SELECT route_cn AS 航线, COUNT(*) AS 航班量 FROM flight_schedule WHERE airport_code = 'DYG' AND route_cn != '' GROUP BY route_cn ORDER BY 航班量 DESC LIMIT 5",
    },
    {
        "question": "哪个机型平均客座率最高？",
        "sql": "SELECT aircraft_type AS 机型, ROUND(AVG((adult_tickets + child_tickets + infant_tickets) * 100.0 / available_seats), 2) AS 平均客座率 FROM flight_schedule WHERE available_seats > 0 GROUP BY aircraft_type ORDER BY 平均客座率 DESC LIMIT 5",
    },
    {
        "question": "帮我查一下",
        "sql": "",
        "explanation": "请问您具体想了解什么？例如：总共有多少航班、某个机场的航班数、客座率、延误情况、旅客量排名...",
    },
]


# ─── 闲聊识别 ───

def _is_chat(question: str) -> Optional[dict]:
    """识别非数据查询的闲聊消息，返回回复 dict 或 None"""
    q = question.strip().lower()

    greetings = ["你好", "hi", "hello", "嗨", "早上好", "下午好", "晚上好", "在吗", "在不在",
                 "哈喽", "哈啰", "嘿", "goodmorning", "goodafternoon", "goodevening"]
    thanks_words = ["谢谢", "感谢", "多谢", "thanks", "thank", "thanx", "3q"]
    goodbye = ["再见", "拜拜", "bye", "回头见", "下次见", "88", "拜"]
    capability = ["你能做什么", "有什么功能", "可以做什么", "怎么用", "使用说明", "帮助", "help",
                  "介绍一下", "你是谁", "你是什么", "功能有哪些", "能干嘛", "能干什么"]

    if any(g in q for g in greetings):
        return {
            "is_chat": True, "sql": "",
            "explanation": (
                "你好！我是**机场智能问数助手**，专注于帮你查询和分析航班运营数据。\n\n"
                "你可以直接问我：\n"
                "- 张家界有多少出港航班？\n"
                "- 衡阳机场平均客座率是多少？\n"
                "- 哪个航空公司旅客量最多？\n"
                "- 航班延误率是多少？\n"
                "- 各机型平均客座率排名\n\n"
                "直接输入问题开始查询吧！"
            ),
            "data": [],
        }

    if any(t in q for t in thanks_words):
        return {
            "is_chat": True, "sql": "",
            "explanation": "不客气！还有什么可以帮你的吗？",
            "data": [],
        }

    if any(g in q for g in goodbye):
        return {
            "is_chat": True, "sql": "",
            "explanation": "再见！有需要随时找我查询航班数据。",
            "data": [],
        }

    if any(c in q for c in capability):
        return {
            "is_chat": True, "sql": "",
            "explanation": (
                "我是**机场智能问数助手**，可以帮你：\n\n"
                "**数据查询** — 航班数量、客座率、延误率、旅客量、行李货物等\n"
                "**排名分析** — 航司旅客排名、热门航线排行、机型客座率对比\n"
                "**趋势图表** — 每日旅客趋势、高峰时段分布\n"
                "**多机场支持** — 张家界(DYG)、衡阳(HNY)、长沙(CSX)\n\n"
                "直接输入问题即可，例如「张家界有多少航班？」"
            ),
            "data": [],
        }

    return None


# ─── Schema 构建 ───

def _build_schema_text() -> str:
    """构建数据库 schema 文本供 LLM 使用，异常时返回降级描述"""
    try:
        with get_db() as db:
            lines = []
            lines.append("## 表: flight_schedule (航班运控数据)")
            lines.append("说明: 张家界和衡阳机场的航班计划与运营数据")
            lines.append("字段:")
            for c in db.execute("PRAGMA table_info(flight_schedule)").fetchall():
                desc = FIELD_DESCRIPTIONS.get(c["name"], "")
                lines.append(f"  - {c['name']} ({c['type']}): {desc}")
            sample = db.execute("SELECT * FROM flight_schedule LIMIT 2").fetchall()
            lines.append("样例数据:")
            for r in sample:
                d = {k: v for k, v in dict(r).items() if v is not None}
                lines.append(f"  {json.dumps(d, ensure_ascii=False)}")
            lines.append("\n## 表: flight_dynamic (航班动态数据)")
            lines.append("说明: 长沙机场(CSX)实时航班动态")
            lines.append("字段:")
            cols = db.execute("PRAGMA table_info(flight_dynamic)").fetchall()
            for c in cols:
                desc = FIELD_DESCRIPTIONS.get(c["name"], "")
                if c["name"] not in ("id", "associated_id", "insert_time", "update_time", "ctot", "cobt", "eobt", "tobt"):
                    lines.append(f"  - {c['name']} ({c['type']}): {desc}")
            lines.append("\n## 业务逻辑")
            lines.append("- 总旅客量 = adult_tickets + child_tickets + infant_tickets")
            lines.append("- 客座率 = (adult_tickets+child_tickets+infant_tickets) / available_seats * 100")
            lines.append("- 出港: is_off_in='O'  进港: is_off_in='I'")
            lines.append("- DYG=张家界, HNY=衡阳, CSX=长沙")
            lines.append("- flight_date 格式 MM/DD/YY，如 06/01/25 表示2025年6月1日")
            return "\n".join(lines)
    except Exception as e:
        logger.warning("Schema 构建失败 (DB 可能未初始化): %s", e)
        # 返回手动构建的降级 schema，保证 LLM 仍有基本上下文
        return (
            "## 表: flight_schedule (航班运控数据)\n"
            "字段: flight_date, carrier, airport_code, flight_no, aircraft_type, "
            "route, route_cn, is_off_in, dep_arr_time, adult_tickets, child_tickets, "
            "infant_tickets, available_seats, luggage, cargo, aircraft_reg\n"
            "## 表: flight_dynamic (航班动态数据)\n"
            "字段: normal_state, abnormal_state, airways_code, flight_no, "
            "start_station, terminal_station, exe_date, plan_time, craft_type\n"
            "## 业务逻辑\n"
            "- 总旅客量 = adult_tickets + child_tickets + infant_tickets\n"
            "- 客座率 = 总旅客量 / available_seats * 100\n"
            "- DYG=张家界, HNY=衡阳, CSX=长沙\n"
        )


def _validate_sql(sql: str) -> bool:
    sql_stripped = sql.strip().upper()
    forbidden = ["DELETE ", "UPDATE ", "INSERT ", "DROP ", "ALTER ", "CREATE ", "PRAGMA "]
    for keyword in forbidden:
        if keyword in sql_stripped:
            return False
    if not (sql_stripped.startswith("SELECT") or sql_stripped.startswith("WITH")):
        return False
    return True


SYSTEM_PROMPT = """你是一个机场航班数据查询助手，同时也是一名称职的AI助手。

要求：
1. 如果用户是问候/闲聊（如"你好"、"谢谢"），直接友好回复，sql 字段留空字符串 ""
2. 如果用户问"你能做什么"，介绍你能查询航班数量、客座率、延误率、旅客量排名、航线分析等
3. 如果是数据查询问题，输出 JSON: {"sql": "...", "explanation": "..."}
4. 如果有对话历史，结合上下文理解用户的指代（如"它"、"那个机场"等）
5. SQL 必须是 SQLite 语法，可直接执行
6. explanation 是自然语言回答，用 #列名# 占位（如 #总航班数#）
7. 如果问题不明确，在 explanation 中引导用户，sql 留空""" + SAFETY_RULES


def _build_few_shot_prompt() -> str:
    lines = ["\n## 示例问答\n"]
    for ex in FEW_SHOT_EXAMPLES:
        lines.append(f"问: {ex['question']}")
        lines.append(f'答: {{"sql": "{ex["sql"]}", "explanation": "..."}}')
        lines.append("")
    return "\n".join(lines)


def _execute_sql(sql: str) -> dict:
    """执行 SQL 并返回结果，内部完全自包含异常处理"""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.execute(sql)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = cursor.fetchmany(200)
        data = [dict(zip(columns, row)) for row in rows]
        return {"data": data, "row_count": len(data), "columns": columns}
    except sqlite3.OperationalError as e:
        logger.warning("SQL 执行错误 (OperationalError): sql=%s | err=%s", sql[:200], e)
        return {"error": f"SQL_EXEC_ERROR: {str(e)}", "sql": sql}
    except sqlite3.DatabaseError as e:
        logger.error("SQL 执行错误 (DatabaseError): sql=%s | err=%s", sql[:200], e)
        return {"error": f"DB_ERROR: {str(e)}", "sql": sql}
    except Exception as e:
        logger.error("SQL 执行未知错误: sql=%s | err=%s | trace=%s",
                      sql[:200], e, traceback.format_exc())
        return {"error": f"SQL_UNKNOWN_ERROR: {str(e)}", "sql": sql}
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def nl2sql(question: str, history: Optional[List[dict]] = None) -> Optional[dict]:
    """NL2SQL 主入口 — 绝不抛异常，所有错误以 error dict 返回"""
    # ── 闲聊检测 ──
    try:
        chat_resp = _is_chat(question)
        if chat_resp:
            return chat_resp
    except Exception as e:
        logger.warning("闲聊检测异常: %s", e)
        # 非关键路径，继续走正常 NL2SQL

    # ── 构建 Prompt ──
    try:
        schema_text = _build_schema_text()
        few_shot = _build_few_shot_prompt()
    except Exception as e:
        logger.error("Prompt 构建失败: %s | trace=%s", e, traceback.format_exc())
        return {"error": f"PROMPT_BUILD_ERROR: {str(e)}"}

    # 构建对话历史
    history_text = ""
    try:
        if history and len(history) > 0:
            recent = history[-6:]
            lines = ["\n## 对话历史（用于理解指代和上下文）\n"]
            for h in recent:
                role = "用户" if h.get("role") == "user" else "助手"
                content = str(h.get("content", ""))[:300]
                lines.append(f"{role}: {content}")
            history_text = "\n".join(lines)
    except Exception:
        history_text = ""

    user_prompt = f"{schema_text}\n{few_shot}{history_text}\n## 用户问题\n{question}"

    # ── 调用 DeepSeek API ──
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.05,
            timeout=45.0,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content or ""
        logger.debug("DeepSeek 响应: len=%d, preview=%s", len(content), content[:200])
    except AuthenticationError as e:
        logger.critical("DeepSeek API Key 无效: %s", e)
        return {"error": "LLM_AUTH_ERROR: API Key 无效，请检查配置"}
    except RateLimitError as e:
        logger.error("DeepSeek 限流: %s", e)
        return {"error": "LLM_RATE_LIMIT: API 调用频率过高，请稍后重试"}
    except APITimeoutError as e:
        logger.error("DeepSeek 超时: %s", e)
        return {"error": "LLM_TIMEOUT: API 调用超时（45s），请检查网络或稍后重试"}
    except APIConnectionError as e:
        logger.error("DeepSeek 连接失败: %s", e)
        return {"error": "LLM_CONNECTION: 无法连接 DeepSeek API，请检查网络"}
    except APIError as e:
        logger.error("DeepSeek API 错误 (status=%s): %s", getattr(e, 'status_code', '?'), e)
        return {"error": f"LLM_API_ERROR({getattr(e, 'status_code', '?')}): {str(e)}"}
    except Exception as e:
        logger.error("DeepSeek 调用未知错误: %s | trace=%s", e, traceback.format_exc())
        return {"error": f"LLM_UNKNOWN_ERROR: {str(e)}"}

    # ── 解析 LLM 响应 ──
    try:
        # 去除可能的 markdown 代码块包裹
        clean_content = re.sub(r'^```(?:json)?\s*\n?', '', content.strip())
        clean_content = re.sub(r'\n?\s*```$', '', clean_content)
        parsed = json.loads(clean_content)
    except json.JSONDecodeError as e:
        logger.warning("LLM 返回非标准 JSON: content=%s | err=%s", content[:500], e)
        # 尝试用正则提取 sql 和 explanation
        sql_match = re.search(r'"sql"\s*:\s*"([^"]*)"', content)
        expl_match = re.search(r'"explanation"\s*:\s*"([^"]*)"', content)
        if sql_match:
            parsed = {
                "sql": sql_match.group(1),
                "explanation": expl_match.group(1) if expl_match else "",
            }
        else:
            return {"error": "LLM_JSON_PARSE: LLM 返回格式异常，无法解析", "raw_content": content[:300]}

    sql = (parsed.get("sql", "") or "").strip()
    explanation = parsed.get("explanation", "") or ""

    # ── 校验 SQL ──
    if not sql:
        return {"sql": "", "explanation": explanation or "请问您具体想了解什么？", "data": []}

    if not _validate_sql(sql):
        logger.warning("SQL 安全校验不通过: %s", sql[:200])
        return {"sql": "", "explanation": explanation or "生成的查询不符合安全规则，请换个方式提问", "data": []}

    # ── 执行 SQL ──
    exec_result = _execute_sql(sql)
    if "error" in exec_result:
        return exec_result  # 包含 error + sql 字段，调用方可读取 sql 用于调试

    data = exec_result["data"]
    return {
        "sql": sql,
        "explanation": explanation,
        "data": data,
        "row_count": exec_result["row_count"],
    }


def _infer_chart(sql: str, data: list) -> dict:
    """从 SQL 和数据推断图表类型 — 纯数据变换，无外部依赖"""
    if not data:
        return {}
    try:
        sql_upper = sql.upper() if sql else ""
        first_key = list(data[0].keys())[0] if data else ""
        second_key = list(data[0].keys())[1] if len(data[0]) > 1 else ""
        is_rate = any(kw in str(first_key) for kw in ["率", "rate", "占比", "比例"])
        has_rate_word = "率" in sql + str([k for k in data[0].keys()])

        if len(data) == 1 and second_key:
            labels = [str(first_key), str(second_key)]
            values = [data[0][first_key], data[0][second_key]]
            return {"chart_type": "pie", "labels": labels, "values": values}

        if len(data) == 1:
            val = list(data[0].values())[0]
            if isinstance(val, (int, float)):
                if is_rate or has_rate_word:
                    if val > 1:
                        remaining = max(100 - val, 0)
                        return {"chart_type": "pie", "labels": [first_key, ""], "values": [val, remaining]}
                    pct = round(val * 100, 2)
                    if pct < 100:
                        return {"chart_type": "pie", "labels": [first_key, ""], "values": [pct, 100 - pct]}
                if val > 1000:
                    return {"chart_type": "bar", "labels": [first_key], "values": [val]}
            return {}

        if not second_key:
            return {}

        labels = [str(r[first_key]) for r in data]
        values = [r[second_key] for r in data]

        if values and isinstance(values[0], str):
            try:
                values = [float(v) if v else 0 for v in values]
            except (ValueError, TypeError):
                return {}

        has_group = "GROUP BY" in sql_upper or "GROUP" in sql_upper
        has_order = "ORDER BY" in sql_upper
        has_avg = "AVG" in sql_upper

        if any(kw in str(first_key).lower() for kw in ["date", "time", "日", "月", "年", "时", "week"]):
            return {"chart_type": "line", "labels": labels, "values": values}

        if len(data) <= 6 and (is_rate or has_avg or has_rate_word):
            return {"chart_type": "pie", "labels": labels, "values": values}

        if has_group or has_order:
            return {"chart_type": "bar", "labels": labels, "values": values}

        if len(data) <= 30:
            return {"chart_type": "bar", "labels": labels, "values": values}

        return {}
    except Exception:
        # 图表推断失败不影响数据返回
        return {}
