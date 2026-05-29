"""
执行路由 —— 实时预览 & 文件上传解析
"""

import os
import sys
import uuid
import traceback
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional

from engine.ir.graph import IRGraph
from engine.executor.duckdb_executor import DuckDBExecutor

# 使用绝对路径，基于项目根目录
ROOT_DIR = Path(__file__).parent.parent.parent.parent  # backend/api/routes -> backend -> Lixivium
_UPLOAD_DIR = ROOT_DIR / "uploads"

router = APIRouter()

print(f"[DEBUG] Upload directory: {_UPLOAD_DIR}", file=sys.stderr)
print(f"[DEBUG] Directory exists: {_UPLOAD_DIR.exists()}", file=sys.stderr)


class ExecutionRequest(BaseModel):
    graph: dict
    csv_file_map: Optional[dict[str, str]] = None


class ExecutionResponse(BaseModel):
    columns: list[str]
    rows: list[dict]
    row_count: int
    elapsed_ms: Optional[float] = None
    error: Optional[str] = None


@router.post("/preview", response_model=ExecutionResponse)
async def execute_preview(req: ExecutionRequest):
    """在 DuckDB 中执行 IR Graph 并返回预览数据"""
    try:
        print(f"[PREVIEW] Request received", file=sys.stderr)
        graph = IRGraph.from_dict(req.graph)
        print(f"[PREVIEW] Graph loaded: {len(graph.nodes)} nodes", file=sys.stderr)
        
        # 打印节点详情以排查
        for nid, node in graph.nodes.items():
            if node.type == 'input_csv':
                cfg = node.config
                print(f"[PREVIEW] input_csv config: file_path={cfg.file_path}", file=sys.stderr)
    except Exception as e:
        print(f"[PREVIEW ERROR] Graph parse: {e}", file=sys.stderr)
        raise HTTPException(status_code=400, detail=f"无效的 Graph: {e}")

    executor = DuckDBExecutor()
    try:
        print(f"[PREVIEW] Executing...", file=sys.stderr)
        result = executor.execute(graph, req.csv_file_map)
        if result.get("error"):
            print(f"[PREVIEW ERROR] Execution: {result['error']}", file=sys.stderr)
        else:
            print(f"[PREVIEW] Success: {len(result.get('rows',[]))} rows", file=sys.stderr)
        return ExecutionResponse(**result)
    except Exception as e:
        print(f"[PREVIEW ERROR] Unexpected: {traceback.format_exc()}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"执行失败: {str(e)}")
    finally:
        executor.close()


class CsvUploadResponse(BaseModel):
    file_id: str
    file_path: str
    columns: list[str]
    preview_rows: list[dict]
    row_count: int


def _detect_encoding(content: bytes) -> str:
    """检测文件编码"""
    # 检查 BOM
    if content.startswith(b'\xef\xbb\xbf'):
        return 'utf-8-sig'
    # 简单检测 UTF-16
    if b'\x00' in content[:100]:
        return 'utf-16'
    return 'utf-8'


@router.post("/upload-csv", response_model=CsvUploadResponse)
async def upload_csv(file: UploadFile = File(...)):
    """上传 CSV 文件，返回列信息和预览数据"""
    print(f"[UPLOAD] Received file: {file.filename}", file=sys.stderr)
    
    try:
        # 验证文件类型
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名为空")
            
        if not file.filename.lower().endswith('.csv'):
            raise HTTPException(status_code=400, detail="仅支持 CSV 文件")

        # 确保上传目录存在
        try:
            _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            print(f"[UPLOAD] Directory ready: {_UPLOAD_DIR}", file=sys.stderr)
        except Exception as e:
            print(f"[UPLOAD ERROR] Cannot create directory: {e}", file=sys.stderr)
            raise HTTPException(status_code=500, detail=f"无法创建上传目录: {e}")

        # 生成唯一文件名
        file_id = str(uuid.uuid4())[:8]
        safe_name = f"{file_id}_{file.filename}"
        dest = _UPLOAD_DIR / safe_name
        
        print(f"[UPLOAD] Saving to: {dest}", file=sys.stderr)

        # 读取并保存文件
        try:
            content = await file.read()
            print(f"[UPLOAD] File size: {len(content)} bytes", file=sys.stderr)
            
            with open(dest, "wb") as f:
                f.write(content)
            print(f"[UPLOAD] File saved successfully", file=sys.stderr)
        except Exception as e:
            print(f"[UPLOAD ERROR] Cannot save file: {e}", file=sys.stderr)
            raise HTTPException(status_code=500, detail=f"保存文件失败: {e}")

        # 解析 CSV
        try:
            import csv
            
            encoding = _detect_encoding(content)
            print(f"[UPLOAD] Detected encoding: {encoding}", file=sys.stderr)
            
            text = content.decode(encoding, errors='replace')
            
            cols: list[str] = []
            preview_rows: list[dict] = []
            row_count = 0

            reader = csv.reader(text.splitlines())
            for i, row in enumerate(reader):
                if i == 0:
                    cols = [c.strip() for c in row if c.strip()]
                    print(f"[UPLOAD] Columns found: {cols}", file=sys.stderr)
                else:
                    if row and any(str(c).strip() for c in row):
                        row_count += 1
                        if len(preview_rows) < 20:
                            d: dict = {}
                            for j, val in enumerate(row):
                                key = cols[j] if j < len(cols) else f"col_{j}"
                                d[key] = str(val).strip() if val is not None else None
                            preview_rows.append(d)

            if not cols:
                raise HTTPException(status_code=400, detail="CSV 文件为空或无法解析列名")

            result = CsvUploadResponse(
                file_id=file_id,
                file_path=str(dest),
                columns=cols,
                preview_rows=preview_rows,
                row_count=row_count,
            )
            
            print(f"[UPLOAD SUCCESS] {len(cols)} cols, {row_count} rows", file=sys.stderr)
            return result
            
        except HTTPException:
            raise
        except Exception as e:
            print(f"[UPLOAD ERROR] CSV parse failed: {e}", file=sys.stderr)
            if dest.exists():
                dest.unlink()
            raise HTTPException(status_code=400, detail=f"解析 CSV 失败: {e}")
            
    except HTTPException:
        raise
    except Exception as e:
        err_detail = traceback.format_exc()
        print(f"[UPLOAD ERROR] Unexpected: {err_detail}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")
