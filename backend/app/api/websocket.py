"""
WebSocket 实时通信模块
支持训练会话进度推送、心跳检测
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from ..core.security import get_current_user_ws
from ..services import data_store

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        # task_id -> Set[WebSocket]
        self._connections: Dict[str, Set[WebSocket]] = {}
        # session_id -> Set[WebSocket]
        self._session_connections: Dict[str, Set[WebSocket]] = {}
        # WebSocket -> user_id
        self._ws_user: Dict[WebSocket, str] = {}

    # ------------------------------------------------------------------ #
    # Connection lifecycle
    # ------------------------------------------------------------------ #

    async def connect(self, websocket: WebSocket, task_id: str, user_id: str):
        await websocket.accept()
        if task_id not in self._connections:
            self._connections[task_id] = set()
        self._connections[task_id].add(websocket)
        self._ws_user[websocket] = user_id
        logger.info(f"WS connected: task={task_id} user={user_id}")

    def disconnect(self, websocket: WebSocket, task_id: str):
        if task_id in self._connections:
            self._connections[task_id].discard(websocket)
            if not self._connections[task_id]:
                del self._connections[task_id]
        self._ws_user.pop(websocket, None)
        logger.info(f"WS disconnected: task={task_id}")

    # ------------------------------------------------------------------ #
    # Send helpers
    # ------------------------------------------------------------------ #

    async def send_to_task(self, task_id: str, message: dict):
        """向某个 task 的所有连接推送消息"""
        connections = list(self._connections.get(task_id, set()))
        dead: list[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, task_id)

    async def broadcast(self, message: dict):
        """广播给所有连接（慎用）"""
        all_ws = set()
        for conns in self._connections.values():
            all_ws.update(conns)
        for ws in list(all_ws):
            try:
                await ws.send_json(message)
            except Exception:
                pass


# 全局连接管理器（单例）
connection_manager = ConnectionManager()


# ------------------------------------------------------------------ #
# WebSocket 路由
# ------------------------------------------------------------------ #

@router.websocket("/ws/training/{task_id}")
async def training_websocket(
    websocket: WebSocket,
    task_id: str,
    token: str = Query(...)
):
    """
    训练任务实时进度 WebSocket

    客户端连接后：
    - 立即收到 {"type": "connected", "task_id": "..."}
    - 每次服务端推送进度时收到 {"type": "progress", ...}
    - 题目生成完成时收到 {"type": "completed", "questions": [...]}
    - 发生错误时收到 {"type": "error", "message": "..."}
    - 每 30s 自动发送心跳 {"type": "ping"}，客户端应回复 {"type": "pong"}
    """
    # JWT 鉴权
    user = get_current_user_ws(token)
    if not user:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    user_id = user["id"]

    # 验证 task 所有权
    task = data_store.get_question_task(task_id)
    if not task or task.get("user_id") != user_id:
        await websocket.close(code=4003, reason="Forbidden")
        return

    await connection_manager.connect(websocket, task_id, user_id)

    # 发送连接确认
    await websocket.send_json({
        "type": "connected",
        "task_id": task_id,
        "timestamp": datetime.now().isoformat()
    })

    # 心跳任务
    heartbeat_task = asyncio.create_task(_heartbeat(websocket, task_id))

    try:
        while True:
            # 接收客户端消息（主要处理 pong）
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                msg = json.loads(data)
                if msg.get("type") == "pong":
                    # 心跳回复，记录即可
                    pass
                elif msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except asyncio.TimeoutError:
                # 超时断开
                break
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        logger.info(f"WS client disconnected: task={task_id}")
    except Exception as e:
        logger.error(f"WS error: task={task_id} error={e}")
    finally:
        heartbeat_task.cancel()
        connection_manager.disconnect(websocket, task_id)


async def _heartbeat(websocket: WebSocket, task_id: str, interval: int = 30):
    """定期发送心跳包"""
    try:
        while True:
            await asyncio.sleep(interval)
            try:
                await websocket.send_json({
                    "type": "ping",
                    "timestamp": datetime.now().isoformat()
                })
            except Exception:
                break
    except asyncio.CancelledError:
        pass
