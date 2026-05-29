"""
Lixivium Backend — FastAPI 入口
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from api.routes.workflow import router as workflow_router
from api.routes.codegen import router as codegen_router
from api.routes.execution import router as execution_router
from api.websocket.preview import router as ws_router

app = FastAPI(
    title="Lixivium API",
    version="0.1.0",
    description="可视化数据清洗工具后端",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # MVP 阶段放通所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(workflow_router, prefix="/api/workflows", tags=["Workflows"])
app.include_router(codegen_router, prefix="/api/codegen", tags=["CodeGen"])
app.include_router(execution_router, prefix="/api/execution", tags=["Execution"])
app.include_router(ws_router, prefix="/ws", tags=["WebSocket"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": "0.1.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, limit_max_request_size=200_000_000)
