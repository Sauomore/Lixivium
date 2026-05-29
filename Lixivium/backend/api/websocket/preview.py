"""
WebSocket 路由 —— 实时数据预览推送
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json

from engine.ir.graph import IRGraph
from engine.executor.duckdb_executor import DuckDBExecutor

router = APIRouter()


class ConnectionManager:
    """管理 WebSocket 连接"""
    def __init__(self):
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket):
        await websocket.accept()
        self._connections[client_id] = websocket

    def disconnect(self, client_id: str):
        self._connections.pop(client_id, None)

    async def send(self, client_id: str, data: dict):
        ws = self._connections.get(client_id)
        if ws:
            await ws.send_json(data)


manager = ConnectionManager()


@router.websocket("/preview/{client_id}")
async def websocket_preview(websocket: WebSocket, client_id: str):
    await manager.connect(client_id, websocket)

    try:
        while True:
            # 接收来自前端的 Graph 更新
            raw = await websocket.receive_text()
            message = json.loads(raw)

            action = message.get("action", "")
            if action == "execute":
                graph_data = message.get("graph")
                if not graph_data:
                    await manager.send(client_id, {"error": "缺少 graph 数据"})
                    continue

                try:
                    graph = IRGraph.from_dict(graph_data)
                except Exception as e:
                    await manager.send(client_id, {"error": f"无效的 Graph: {e}"})
                    continue

                executor = DuckDBExecutor()
                try:
                    result = executor.execute(graph, message.get("csv_file_map"))
                    await manager.send(client_id, {
                        "type": "execution_result",
                        **result,
                    })
                except Exception as e:
                    await manager.send(client_id, {
                        "type": "execution_error",
                        "error": str(e),
                    })
                finally:
                    executor.close()

            elif action == "ping":
                await manager.send(client_id, {"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(client_id)
