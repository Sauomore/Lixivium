"""
代码生成路由
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal

from engine.ir.graph import IRGraph
from engine.codegen.pandas_gen import PandasCodeGenerator
from engine.codegen.sql_gen import SQLCodeGenerator
from engine.codegen.pyspark_gen import PySparkCodeGenerator

router = APIRouter()


class CodeGenRequest(BaseModel):
    graph: dict
    target: Literal["pandas", "sql", "pyspark"]


class CodeGenResponse(BaseModel):
    code: str
    target: str


@router.post("/", response_model=CodeGenResponse)
async def generate_code(req: CodeGenRequest):
    """从 IR Graph 生成目标代码"""
    try:
        graph = IRGraph.from_dict(req.graph)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"无效的 Graph: {e}")

    # 验证
    errors = graph.validate()
    if errors:
        raise HTTPException(status_code=400, detail=f"Graph 验证失败: {'; '.join(errors)}")

    # 生成代码
    generators = {
        "pandas": PandasCodeGenerator(),
        "sql": SQLCodeGenerator(),
        "pyspark": PySparkCodeGenerator(),
    }

    gen = generators[req.target]
    code = gen.generate(graph)

    return CodeGenResponse(code=code, target=req.target)
