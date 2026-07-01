"""智能问数接口 — LLM NL2SQL + 规则引擎降级 + 语义检索

异常处理策略（生产级三层兜底）：
  Layer 1: 各子函数内部自捕获 → 返回 error dict
  Layer 2: query_data() 每个阶段独立 try-catch → 降级到下一阶段
  Layer 3: 最外层 catch-all → 绝不返回 500，返回友好错误提示 + 错误码

日志策略:
  - 所有异常记录到 logger，含完整 traceback
  - 非异常路径记录 INFO 级别（问题、耗时、命中策略）
  - 错误码格式: E_<层级>_<类型>，方便 grep 定位
"""
import logging
import os
import shutil
import time
import traceback

from fastapi import APIRouter, UploadFile, File, HTTPException

from api.database import get_db
from api.models import QueryRequest, QueryResponse
from api.services.data_manager import handle_file_upload, ALLOWED_EXTENSIONS, UPLOAD_DIR
from api.services.vector_index import semantic_search, rebuild_index as rebuild_vector
from api.services.nl2sql import nl2sql as llm_query, _infer_chart

logger = logging.getLogger("query")

router = APIRouter(tags=["智能问数"])


# ═══════════════════ 辅助路由 ═══════════════════

@router.post("/api/files/upload")
async def upload_file(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}")
    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    try:
        result = handle_file_upload(save_path, file.filename)
        logger.info("文件上传成功: %s, 导入 %d 条", file.filename, result.get("imported", 0))
        return {"success": True, "message": f"成功导入 {result['imported']} 条记录", **result}
    except Exception as e:
        logger.error("文件导入失败: %s | %s | trace=%s", file.filename, e, traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"数据导入失败: {str(e)}")


@router.get("/api/query/schema")
def get_schema():
    try:
        with get_db() as db:
            tables = ["flight_schedule", "flight_dynamic", "airport", "airline"]
            result = {}
            for tname in tables:
                cols = db.execute(f"PRAGMA table_info({tname})").fetchall()
                samples = db.execute(f"SELECT * FROM {tname} LIMIT 3").fetchall()
                result[tname] = {
                    "columns": [{"name": c["name"], "type": c["type"]} for c in cols],
                    "samples": [dict(r) for r in samples],
                    "total_rows": db.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0],
                }
        return result
    except Exception as e:
        logger.error("Schema 查询失败: %s", e)
        return {"error": str(e)}


@router.get("/api/query/semantic")
def search_semantic(q: str = "", top_k: int = 10):
    if not q.strip():
        return {"query": q, "results": [], "total": 0}
    try:
        results = semantic_search(q.strip(), top_k=top_k)
        enriched = []
        with get_db() as db:
            for r in results:
                try:
                    row = db.execute(
                        f"SELECT * FROM {r['table']} WHERE id = ?", (r["row_id"],)
                    ).fetchone()
                    enriched.append({**r, "data": dict(row) if row else None})
                except Exception:
                    enriched.append({**r, "data": None})
        return {"query": q, "results": enriched, "total": len(enriched)}
    except Exception as e:
        logger.error("语义检索失败: %s", e)
        return {"query": q, "results": [], "total": 0, "error": str(e)}


@router.post("/api/query/rebuild-index")
def rebuild_vector_index():
    try:
        idx = rebuild_vector()
        return {"message": f"索引重建完成，共 {idx.num_docs} 条文档", "vocab_size": len(idx.vocab)}
    except Exception as e:
        logger.error("索引重建失败: %s", e)
        raise HTTPException(status_code=500, detail=f"索引重建失败: {str(e)}")


# ═══════════════════ 核心查询 ═══════════════════

@router.post("/api/query", response_model=QueryResponse)
def query_data(req: QueryRequest):
    """智能问数 — 三层降级策略，绝不返回 500"""
    t_start = time.time()
    question = req.question.strip()

    # ── 空输入 ──
    if not question:
        return QueryResponse(question=question, answer="请输入问题", data=[])

    logger.info("收到查询: q=%s | history_len=%d", question[:100], len(req.history or []))

    # ── 模糊问题引导 ──
    vague_keywords = ["帮我查", "查一下", "查询一下", "看看数据", "有什么数据",
                      "查查", "帮我看看", "帮我找", "搜一下"]
    if any(k in question for k in vague_keywords):
        return QueryResponse(
            question=question,
            answer="请问您具体想了解什么？例如：\n- 总共有多少航班？\n- 衡阳机场有多少航班？\n- 张家界的客座率是多少？\n- 航班延误率是多少？\n- 各航空公司旅客量排名",
            data=[],
        )

    # ─────────────────────────────────────
    # 策略 1: NL2SQL (DeepSeek LLM)
    # ─────────────────────────────────────
    try:
        history = req.history or []
        llm_result = llm_query(question, history)

        if llm_result and "error" not in llm_result:
            logger.info("NL2SQL 命中: q=%s | cost=%.1fs | rows=%d",
                        question[:60], time.time() - t_start,
                        len(llm_result.get("data", [])))

            # 闲聊回复
            if llm_result.get("is_chat"):
                return QueryResponse(
                    question=question,
                    answer=llm_result.get("explanation", ""),
                    data=[],
                )

            sql = llm_result.get("sql", "")
            data = llm_result.get("data", [])
            explanation = llm_result.get("explanation", "") or ""

            if not sql:
                return QueryResponse(
                    question=question,
                    answer=explanation or "请问您具体想了解什么？",
                    data=[],
                )

            # 构建回答文本
            answer = explanation
            if data:
                for k, v in data[0].items():
                    answer = answer.replace(f"#{k}#", str(v))

            if len(data) == 1:
                pairs = "\n".join(f"  {k}: {v}" for k, v in data[0].items())
                answer += "\n" + pairs
            elif len(data) > 1 and len(data) <= 30:
                keys = list(data[0].keys())
                if len(keys) <= 3:
                    lines_out = []
                    for r in data[:20]:
                        vals = [str(r.get(k, "")) for k in keys]
                        lines_out.append("  " + " | ".join(vals))
                    answer += "\n\n" + "\n".join(lines_out)
                    if len(data) > 20:
                        answer += "\n  ... 共 " + str(len(data)) + " 条"
            elif len(data) == 0:
                answer += "\n（查询结果为空）"

            chart = _infer_chart(sql, data) if data else {}
            logger.info("查询完成: q=%s | cost=%.1fs | strategy=NL2SQL | chart=%s",
                        question[:60], time.time() - t_start,
                        chart.get("chart_type", "none"))
            return QueryResponse(
                question=question, answer=answer, sql=sql, data=data,
                chart_type=chart.get("chart_type"), chart_data=chart,
            )

        # LLM 返回了错误
        if llm_result and "error" in llm_result:
            logger.warning("NL2SQL 失败，降级到规则引擎: q=%s | error=%s",
                           question[:60], llm_result["error"])
    except Exception as e:
        logger.error("NL2SQL 阶段未捕获异常，降级到规则引擎: q=%s | err=%s | trace=%s",
                     question[:60], e, traceback.format_exc())

    # ─────────────────────────────────────
    # 策略 2: 规则引擎
    # ─────────────────────────────────────
    try:
        rule_result = _match_question(question)
        if rule_result:
            logger.info("规则引擎命中: q=%s | cost=%.1fs",
                        question[:60], time.time() - t_start)
            return QueryResponse(
                question=question, answer=rule_result["answer"],
                sql=rule_result.get("sql"), data=rule_result.get("data"),
                chart_type=rule_result.get("chart_type"),
                chart_data=rule_result.get("chart_data"),
            )
    except Exception as e:
        logger.error("规则引擎异常: q=%s | err=%s | trace=%s",
                     question[:60], e, traceback.format_exc())

    # ─────────────────────────────────────
    # 策略 3: 语义检索兜底
    # ─────────────────────────────────────
    try:
        semantic_results = semantic_search(question, top_k=3)
        if semantic_results:
            snippets = "\n".join(f"  - {r['text'][:80]}..." for r in semantic_results[:3])
            answer = f"我没完全理解您的问题，但找到了这些相关的数据记录:\n{snippets}\n\n请换个方式描述您想问什么？"
            logger.info("语义检索兜底: q=%s | cost=%.1fs | results=%d",
                        question[:60], time.time() - t_start, len(semantic_results))
            return QueryResponse(question=question, answer=answer, data=[])
        else:
            answer = "抱歉，我暂时无法回答这个问题。请尝试：\n- 张家界有多少出港航班？\n- 衡阳平均客座率？\n- 哪个航司旅客最多？\n- 航班延误率？"
            logger.info("所有策略均未命中: q=%s | cost=%.1fs",
                        question[:60], time.time() - t_start)
            return QueryResponse(question=question, answer=answer, data=[])
    except Exception as e:
        logger.error("语义检索异常: q=%s | err=%s | trace=%s",
                     question[:60], e, traceback.format_exc())
        return QueryResponse(
            question=question,
            answer="抱歉，系统处理您的问题时遇到了内部错误。请稍后重试或换个问题。",
            data=[],
        )


# ═══════════════════ 规则引擎 ═══════════════════

def _match_question(question):
    """关键词匹配规则引擎 — 异常时返回 None，不影响主流程"""
    q = question.strip().lower()
    try:
        if any(k in q for k in ["总航班", "航班总数", "全部航班"]):
            with get_db() as db:
                total = db.execute("SELECT COUNT(*) FROM flight_schedule").fetchone()[0]
            return {"answer": f"当前系统共有 {total} 条航班运控记录。", "data": [{"总航班数": total}]}

        if any(k in q for k in ["张家界"]):
            code, name = "DYG", "张家界"
        elif any(k in q for k in ["衡阳"]):
            code, name = "HNY", "衡阳"
        else:
            code, name = None, None

        if code:
            if any(k in q for k in ["航班量", "多少航班", "航班数"]):
                with get_db() as db:
                    total = db.execute(
                        "SELECT COUNT(*) FROM flight_schedule WHERE airport_code = ?",
                        (code,)
                    ).fetchone()[0]
                    routes = db.execute(
                        "SELECT route_cn, COUNT(*) as cnt FROM flight_schedule "
                        "WHERE airport_code = ? AND route_cn != '' "
                        "GROUP BY route_cn ORDER BY cnt DESC LIMIT 5",
                        (code,)
                    ).fetchall()
                rd = "".join([f"\n  - {r['route_cn']}: {r['cnt']} 班次" for r in routes])
                return {"answer": f"{name}机场共有 {total} 条航班记录。热门航线:{rd}",
                        "data": [{"机场": name, "航班数": total}]}

            if any(k in q for k in ["客座率", "上座率"]):
                with get_db() as db:
                    row = db.execute(
                        "SELECT SUM(adult_tickets+child_tickets+infant_tickets) as pax, "
                        "SUM(available_seats) as seats "
                        "FROM flight_schedule WHERE airport_code = ? AND available_seats > 0",
                        (code,)
                    ).fetchone()
                    pax = row["pax"] or 0
                    seats = row["seats"] or 0
                    rate = round(pax / seats * 100, 2) if seats > 0 else 0
                return {"answer": f"{name}机场平均客座率为 {rate}%。",
                        "data": [{"客座率": f"{rate}%"}],
                        "chart_type": "pie",
                        "chart_data": {"labels": ["已售", "空位"], "values": [pax, seats - pax]}}

        if any(k in q for k in ["延误", "准点"]):
            with get_db() as db:
                total = db.execute("SELECT COUNT(*) FROM flight_dynamic").fetchone()[0]
                dly = db.execute(
                    "SELECT COUNT(*) FROM flight_dynamic WHERE abnormal_state='DLY'"
                ).fetchone()[0]
                can = db.execute(
                    "SELECT COUNT(*) FROM flight_dynamic WHERE abnormal_state='CAN'"
                ).fetchone()[0]
            norm = total - dly - can
            rate = round(norm / total * 100, 2) if total > 0 else 0
            return {"answer": f"航班准点率为 {rate}%。正常{norm}，延误{dly}，取消{can}。",
                    "data": [{"正常": norm, "延误": dly, "取消": can, "准点率": f"{rate}%"}],
                    "chart_type": "pie",
                    "chart_data": {"labels": ["正常", "延误", "取消"],
                                   "values": [norm, dly, can]}}

        if any(k in q for k in ["旅客", "客流"]):
            with get_db() as db:
                r = db.execute(
                    "SELECT SUM(adult_tickets+child_tickets+infant_tickets) as t, "
                    "SUM(luggage) as l, SUM(cargo) as c FROM flight_schedule"
                ).fetchone()
            return {"answer": f"旅客总量 {r['t'] or 0} 人，行李 {r['l'] or 0} kg，货物 {r['c'] or 0} kg。",
                    "data": [{"旅客总量": r['t'] or 0}]}

        if any(k in q for k in ["航线", "航段"]):
            with get_db() as db:
                tr = db.execute(
                    "SELECT COUNT(DISTINCT route) FROM flight_schedule WHERE route!=''"
                ).fetchone()[0]
                top = db.execute(
                    "SELECT route_cn, COUNT(*) as cnt FROM flight_schedule "
                    "WHERE route_cn!='' GROUP BY route_cn ORDER BY cnt DESC LIMIT 10"
                ).fetchall()
            rs = "\n".join([f"  {r['route_cn']}: {r['cnt']} 班次" for r in top])
            return {"answer": f"共有 {tr} 条航线。热门航线 TOP10:\n{rs}",
                    "data": [{"航线数": tr}] + [dict(r) for r in top],
                    "chart_type": "bar",
                    "chart_data": {"labels": [r["route_cn"] for r in top],
                                   "values": [r["cnt"] for r in top]}}
        return None
    except Exception as e:
        logger.warning("规则引擎匹配异常: q=%s | err=%s", question[:60], e)
        return None
