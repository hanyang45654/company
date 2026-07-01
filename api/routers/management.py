"""数据管理接口 — 文件上传自动入库、多机场管理、数据概况"""
import os
import shutil
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Query

from api.database import get_db
from api.services.data_manager import (
    ALLOWED_EXTENSIONS, UPLOAD_DIR,
    parse_file, import_records,
    get_airport_summary, handle_file_upload, delete_airport_data,
)

router = APIRouter(tags=["数据管理"])


@router.get("/api/management/airports")
def airport_summary():
    """各机场数据概况（数据量、日期范围等）"""
    return get_airport_summary()


@router.post("/api/management/upload")
async def upload_and_import(file: UploadFile = File(...)):
    """上传文件 → 自动解析 → 结构化入库

    支持格式：.dbf（航班运控）、.xlsx/.xls（航班动态）
    自动检测机场代码，自动字段映射，自动写入对应表
    """
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，支持: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # 保存文件
    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        result = handle_file_upload(save_path, file.filename)
        return {
            "success": True,
            "message": (
                f"成功导入 {result['imported']} 条记录到 {result['table']} 表"
                + (f"，所属机场: {result['airport_code']}" if result.get('airport_code') else "")
                + (f"，日期范围: {result['date_range'][0]} ~ {result['date_range'][1]}" if result.get('date_range') else "")
            ),
            **result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据导入失败: {str(e)}")


@router.get("/api/management/data-overview")
def data_overview():
    """全量数据总览"""
    with get_db() as db:
        tables = [
            ("flight_schedule", "航班运控数据"),
            ("flight_dynamic", "航班动态数据"),
            ("airport", "机场字典"),
            ("airline", "航空公司字典"),
        ]
        result = []
        for tname, tlabel in tables:
            row = db.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()
            result.append({"table": tname, "label": tlabel, "count": row[0]})
        return result


@router.delete("/api/management/airport/{airport_code}")
def remove_airport_data(airport_code: str, confirm: bool = Query(False)):
    """删除指定机场的全部运控数据（需 confirm=true 确认）"""
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="请添加 ?confirm=true 确认删除操作",
        )
    result = delete_airport_data(airport_code)
    return result


@router.get("/api/management/uploads")
def upload_history():
    """上传历史记录（列出 uploads 目录中的文件）"""
    if not os.path.exists(UPLOAD_DIR):
        return []
    files = []
    for fname in os.listdir(UPLOAD_DIR):
        fpath = os.path.join(UPLOAD_DIR, fname)
        stat = os.stat(fpath)
        ext = os.path.splitext(fname)[1].lower()
        if ext in ALLOWED_EXTENSIONS:
            files.append({
                "filename": fname,
                "size": stat.st_size,
                "upload_time": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            })
    return sorted(files, key=lambda x: x["upload_time"], reverse=True)
