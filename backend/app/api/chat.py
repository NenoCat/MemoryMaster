"""Chat API — 自然语言对话接口"""
import uuid
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from ..models.schemas import (
    ChatRequest, ChatResponse, ChatHistoryResponse,
    ChatSessionListResponse, ChatMessageItem, ChatSessionItem,
    ActionData,
)
from ..agents.master_agent import MasterAgent
from ..services import data_store
from ..core.security import require_user

router = APIRouter(prefix="/chat", tags=["chat"])
master_agent = MasterAgent()


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest, user: dict = Depends(require_user)):
    """发送消息，返回 AI 回复"""
    user_id = user["id"]
    session_id = request.session_id

    # 如果没有 session_id，新建会话
    if not session_id:
        session_id = str(uuid.uuid4())
        data_store.create_chat_session(session_id, user_id, title=request.message[:30])

    # 验证会话存在且属于当前用户
    session = data_store.get_chat_session(session_id)
    if not session:
        session_id = str(uuid.uuid4())
        data_store.create_chat_session(session_id, user_id, title=request.message[:30])
    elif session.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    # 保存用户消息
    data_store.add_chat_message(session_id, user_id, "user", request.message)
    data_store.update_chat_session_timestamp(session_id)

    # 获取最近对话历史（用于 LLM 上下文）
    history = data_store.get_recent_chat_messages(session_id, limit=10)

    # 调用 Master Agent
    result = await master_agent.process({
        "action": "chat",
        "message": request.message,
        "user_id": user_id,
        "history": history,
    })

    # 保存 AI 回复
    action_data_str = None
    if result.get("action"):
        action_data_str = json.dumps(result["action"].model_dump())

    data_store.add_chat_message(
        session_id, user_id, "assistant",
        result.get("reply", ""),
        action_data_str
    )

    # 更新会话标题（第一条消息时）
    if len(history) <= 1:
        data_store.update_chat_session_title(session_id, request.message[:30])

    return ChatResponse(
        session_id=session_id,
        reply=result.get("reply", ""),
        action=result.get("action"),
    )


@router.get("/sessions", response_model=ChatSessionListResponse)
async def get_sessions(user: dict = Depends(require_user)):
    """获取用户的会话列表"""
    sessions = data_store.get_chat_sessions(user["id"])
    return ChatSessionListResponse(
        sessions=[ChatSessionItem(**s) for s in sessions],
        total_count=len(sessions),
    )


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
async def get_history(session_id: str, user: dict = Depends(require_user)):
    """获取指定会话的消息历史"""
    session = data_store.get_chat_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    messages = data_store.get_chat_messages(session_id)
    items = []
    for msg in messages:
        action = None
        if msg.get("action_data"):
            try:
                action_dict = json.loads(msg["action_data"])
                action = ActionData(**action_dict)
            except (json.JSONDecodeError, Exception):
                action = None

        items.append(ChatMessageItem(
            id=msg["id"],
            session_id=msg["session_id"],
            role=msg["role"],
            content=msg["content"],
            action_data=action,
            created_at=msg["created_at"],
        ))

    return ChatHistoryResponse(
        session_id=session_id,
        messages=items,
        total_count=len(items),
    )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, user: dict = Depends(require_user)):
    """删除会话"""
    session = data_store.get_chat_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    if session.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    data_store.delete_chat_session(session_id)
    return {"success": True, "message": "会话已删除"}


@router.post("/sessions/new")
async def create_session(user: dict = Depends(require_user)):
    """新建空会话"""
    session_id = str(uuid.uuid4())
    data_store.create_chat_session(session_id, user["id"])
    return {"session_id": session_id}
