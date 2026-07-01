"""轻量级向量索引服务 — 基于关键词匹配的语义检索

基于 TF-IDF 的纯 Python 实现。
异常处理：所有对外接口绝不抛异常，返回空列表作为兜底。
"""
import logging
import math
import re
import os
from collections import Counter
from typing import List

from api.database import get_db, BASE_DIR

logger = logging.getLogger("vector_index")

INDEX_PATH = os.path.join(BASE_DIR, "data", "vector_index.json")


# ─── 文本预处理 ───

def _tokenize(text: str) -> List[str]:
    """分词：提取中文单字 + 英文单词"""
    if not text:
        return []
    try:
        text = str(text).lower()
        words = re.findall(r"[a-z0-9]+", text)
        chars = re.findall(r"[一-鿿]", text)
        return words + chars
    except Exception:
        return []


# ─── 记录 → 文本描述 ───

def _build_record_text(table: str, row: dict) -> str:
    """将一条数据库记录转为可搜索的文本描述"""
    try:
        parts = []
        if table == "flight_schedule":
            carrier = row.get("carrier") or ""
            flight_no = row.get("flight_no") or ""
            route_cn = row.get("route_cn") or ""
            route = row.get("route") or ""
            aircraft = row.get("aircraft_type") or ""
            date = row.get("flight_date") or ""
            seats = str(row.get("available_seats") or "0")
            tickets = str((row.get("adult_tickets") or 0) + (row.get("child_tickets") or 0) + (row.get("infant_tickets") or 0))
            io = "出港" if row.get("is_off_in") == "O" else "进港"
            dep_time = row.get("dep_arr_time") or ""
            airport = row.get("airport_code") or ""

            parts = [
                f"carrier {carrier} airline",
                f"flight {flight_no} {carrier}{flight_no}",
                f"route {route} {route_cn}",
                f"aircraft {aircraft}",
                f"date {date}",
                f"{io} flight",
                f"time {dep_time}",
                f"airport {airport}",
                f"seats {seats} tickets {tickets}",
            ]

        elif table == "flight_dynamic":
            parts = [
                f"flight {row.get('airways_code')}{row.get('flight_no')}",
                f"from {row.get('start_station')} to {row.get('terminal_station')}",
                f"route {row.get('airline_full_cn')}",
                f"aircraft {row.get('craft_type')}",
                f"state {row.get('normal_state')} {row.get('abnormal_state')}",
                f"date {row.get('exe_date')}",
            ]

        return " ".join(p for p in parts if p)
    except Exception:
        return ""


# ─── 轻量 TF-IDF 实现 ───

class SimpleTfIdf:
    """纯 Python 的 TF-IDF 实现"""

    def __init__(self):
        self.documents = []  # [(table, row_id, text)]
        self.vocab = set()
        self.doc_freq = Counter()
        self.num_docs = 0
        self._built = False

    def add_document(self, table: str, row_id: int, text: str):
        tokens = _tokenize(text)
        if not tokens:
            return
        self.documents.append((table, row_id, text))
        self.num_docs += 1
        for token in set(tokens):
            self.vocab.add(token)
            self.doc_freq[token] += 1
        self._built = False

    def build(self):
        self._built = True

    def _compute_tfidf(self, tokens: List[str]) -> dict:
        if not self._built:
            self.build()
        tf = Counter(tokens)
        vec = {}
        for token, count in tf.items():
            if token not in self.vocab:
                continue
            idf = math.log((self.num_docs + 1) / (self.doc_freq[token] + 1)) + 1
            vec[token] = (count / len(tokens)) * idf
        return vec

    def _cosine_sim(self, vec1: dict, vec2: dict) -> float:
        all_tokens = set(vec1.keys()) | set(vec2.keys())
        dot = sum(vec1.get(t, 0) * vec2.get(t, 0) for t in all_tokens)
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))
        if norm1 == 0 or norm2 == 0:
            return 0
        return dot / (norm1 * norm2)

    def search(self, query: str, top_k: int = 10) -> List[dict]:
        query_tokens = _tokenize(query)
        if not query_tokens:
            return []
        try:
            query_vec = self._compute_tfidf(query_tokens)
            results = []
            for table, row_id, text in self.documents:
                doc_vec = self._compute_tfidf(_tokenize(text))
                score = self._cosine_sim(query_vec, doc_vec)
                if score > 0:
                    results.append({
                        "table": table,
                        "row_id": row_id,
                        "text": text,
                        "score": round(score, 4),
                    })
            results.sort(key=lambda x: x["score"], reverse=True)
            return results[:top_k]
        except Exception:
            return []


# ─── 全局索引 ───

_index = None


def get_index() -> SimpleTfIdf:
    """获取或构建全局索引 — 异常时返回空索引"""
    global _index
    if _index is not None:
        return _index

    _index = SimpleTfIdf()

    try:
        with get_db() as db:
            # 索引运控数据
            rows = db.execute(
                "SELECT id, carrier, flight_no, route_cn, route, aircraft_type, "
                "flight_date, available_seats, adult_tickets, child_tickets, "
                "infant_tickets, is_off_in, dep_arr_time, airport_code "
                "FROM flight_schedule"
            ).fetchall()
            for r in rows:
                text = _build_record_text("flight_schedule", dict(r))
                _index.add_document("flight_schedule", r["id"], text)

            # 索引动态数据
            rows = db.execute(
                "SELECT id, airways_code, flight_no, start_station, terminal_station, "
                "airline_full_cn, craft_type, normal_state, abnormal_state, exe_date "
                "FROM flight_dynamic"
            ).fetchall()
            for r in rows:
                text = _build_record_text("flight_dynamic", dict(r))
                _index.add_document("flight_dynamic", r["id"], text)
    except Exception as e:
        logger.warning("向量索引构建失败 (将继续使用空索引): %s", e)
        # 索引构建失败不致命，返回空索引，search 会返回空列表

    _index.build()
    logger.info("向量索引构建完成: %d 文档, %d 词汇", _index.num_docs, len(_index.vocab))
    return _index


def rebuild_index():
    """重建索引"""
    global _index
    _index = None
    return get_index()


def semantic_search(query: str, top_k: int = 10) -> List[dict]:
    """语义检索 — 绝不抛异常，失败时返回空列表"""
    try:
        index = get_index()
        return index.search(query, top_k=top_k)
    except Exception as e:
        logger.warning("语义检索失败: %s", e)
        return []
