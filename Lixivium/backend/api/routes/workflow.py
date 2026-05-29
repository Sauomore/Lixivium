"""
工作流 CRUD 路由
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import json
import os
from datetime import datetime, timezone

from engine.ir.graph import IRGraph

router = APIRouter()

# 简单的 JSON 文件存储（MVP 阶段，后续换 SQLite/Postgres）
_STORAGE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "workflows")


def _ensure_storage():
    os.makedirs(_STORAGE_DIR, exist_ok=True)


def _get_path(workflow_id: str) -> str:
    return os.path.join(_STORAGE_DIR, f"{workflow_id}.json")


# --- 请求/响应模型 ---

class WorkflowSaveRequest(BaseModel):
    name: str
    graph: dict  # IRGraph serialized form


class WorkflowResponse(BaseModel):
    id: str
    name: str
    graph: Optional[dict] = None
    created_at: str
    updated_at: str


# --- 路由 ---

@router.get("/", response_model=list[WorkflowResponse])
async def list_workflows():
    """列出所有已保存的工作流"""
    _ensure_storage()
    workflows = []
    for fname in os.listdir(_STORAGE_DIR):
        if fname.endswith(".json"):
            with open(os.path.join(_STORAGE_DIR, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
                workflows.append(WorkflowResponse(
                    id=data["id"],
                    name=data["name"],
                    created_at=data["created_at"],
                    updated_at=data["updated_at"],
                ))
    return sorted(workflows, key=lambda w: w.updated_at, reverse=True)


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: str):
    """获取单个工作流"""
    _ensure_storage()
    path = _get_path(workflow_id)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="工作流不存在")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return WorkflowResponse(**data)


@router.post("/", response_model=WorkflowResponse)
async def create_workflow(req: WorkflowSaveRequest):
    """创建新工作流"""
    _ensure_storage()
    import uuid
    now = datetime.now(timezone.utc).isoformat()
    data = {
        "id": str(uuid.uuid4())[:8],
        "name": req.name,
        "graph": req.graph,
        "created_at": now,
        "updated_at": now,
    }
    path = _get_path(data["id"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return WorkflowResponse(**data)


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(workflow_id: str, req: WorkflowSaveRequest):
    """更新工作流"""
    _ensure_storage()
    path = _get_path(workflow_id)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="工作流不存在")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["name"] = req.name
    data["graph"] = req.graph
    data["updated_at"] = datetime.now(timezone.utc).isoformat()

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return WorkflowResponse(**data)


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: str):
    """删除工作流"""
    _ensure_storage()
    path = _get_path(workflow_id)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="工作流不存在")
    os.remove(path)
    return {"status": "deleted", "id": workflow_id}
