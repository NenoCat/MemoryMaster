from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, Query
from ..models.schemas import (
    UserProfile, LearningStats,
    MemoryEventListResponse, MemoryEventResponse,
    KnowledgeMasteryListResponse, KnowledgeMastery,
    WeakPointListResponse, WeakPointDetail
)
from ..agents import ProfileAgent
from ..services import data_store
from ..services.memory_service import memory_service
from ..core.security import require_user
from typing import Literal, Optional

router = APIRouter(prefix="/profile", tags=["profile"])
profile_agent = ProfileAgent()


@router.get("/me", response_model=UserProfile)
async def get_profile(user: dict = Depends(require_user)):
    """获取当前用户画像（优先读取缓存快照）"""
    user_id = user["id"]

    try:
        if not memory_service.should_update_profile(user_id):
            snapshot = data_store.get_latest_profile_snapshot(user_id)
            if snapshot:
                return UserProfile(
                    user_id=snapshot["user_id"],
                    learning_style=snapshot.get("learning_style", "mixed"),
                    memory_speed=snapshot.get("memory_speed", "medium"),
                    memory_retention=snapshot.get("memory_retention", "medium"),
                    learning_stability=snapshot.get("learning_stability", "medium"),
                    progress_trend=snapshot.get("progress_trend", "stable"),
                    weak_points=snapshot.get("weak_points", []),
                    strengths=snapshot.get("strengths", []),
                )

        long_term_events = memory_service.get_long_term_memory(user_id, limit=200)
        mastery_data = memory_service.get_knowledge_mastery_list(user_id)
        records = data_store.get_learning_records(user_id)

        result = await profile_agent.process({
            "action": "generate_profile",
            "user_id": user_id,
            "long_term_events": long_term_events,
            "mastery_data": mastery_data,
            "learning_records": records
        })

        data_store.save_profile_snapshot(user_id, {
            "learning_style": result.get("learning_style"),
            "memory_speed": result.get("memory_speed"),
            "memory_retention": result.get("memory_retention"),
            "learning_stability": result.get("learning_stability"),
            "progress_trend": result.get("progress_trend"),
            "weak_points": result.get("weak_points", []),
            "strengths": result.get("strengths", []),
            "analysis_summary": result.get("analysis_summary", ""),
            "updated_at": datetime.now().isoformat(),
        })

        return UserProfile(**result)
    except Exception as e:
        print(f"生成画像失败: {e}")
        snapshot = data_store.get_latest_profile_snapshot(user_id)
        if snapshot:
            return UserProfile(
                user_id=snapshot["user_id"],
                learning_style=snapshot.get("learning_style", "mixed"),
                memory_speed=snapshot.get("memory_speed", "medium"),
                memory_retention=snapshot.get("memory_retention", "medium"),
                learning_stability=snapshot.get("learning_stability", "medium"),
                progress_trend=snapshot.get("progress_trend", "stable"),
                weak_points=snapshot.get("weak_points", []),
                strengths=snapshot.get("strengths", []),
            )
        return UserProfile(user_id=user_id)


@router.get("/me/stats", response_model=LearningStats)
async def get_stats(user: dict = Depends(require_user)):
    """获取当前用户学习统计"""
    records = data_store.get_learning_records(user["id"])

    result = await profile_agent.process({
        "action": "get_stats",
        "user_id": user["id"],
        "learning_records": records
    })

    return LearningStats(**result)


@router.get("/me/chart-stats")
async def get_chart_stats(
    period: Literal["daily", "weekly"] = Query("daily", description="统计周期：daily=近14天 / weekly=近8周"),
    user: dict = Depends(require_user)
):
    """
    获取学习趋势时序数据（用于 ECharts 图表）

    - daily：返回最近 14 天每天的题目数、正确率、平均分
    - weekly：返回最近 8 周每周的汇总数据
    """
    records = data_store.get_learning_records(user["id"])

    result = await profile_agent.process({
        "action": "get_time_series_stats",
        "learning_records": records,
        "period": period
    })

    return result


@router.get("/me/memory-events", response_model=MemoryEventListResponse)
async def get_memory_events(
    memory_type: Optional[str] = Query(None, description="记忆类型: short_term / long_term"),
    event_type: Optional[str] = Query(None, description="事件类型"),
    limit: int = Query(100, ge=1, le=500),
    user: dict = Depends(require_user)
):
    """获取用户记忆事件列表"""
    events = data_store.get_memory_events(
        user["id"],
        memory_type=memory_type,
        event_type=event_type,
        limit=limit
    )
    event_responses = [
        MemoryEventResponse(
            id=e["id"],
            user_id=e["user_id"],
            event_type=e["event_type"],
            timestamp=e["timestamp"],
            content_id=e.get("content_id"),
            chunk_id=e.get("chunk_id"),
            session_id=e.get("session_id"),
            data=e.get("data", {}),
            memory_type=e["memory_type"],
            weight=e["weight"],
            consolidated=e["consolidated"]
        )
        for e in events
    ]
    return MemoryEventListResponse(events=event_responses, total_count=len(event_responses))


@router.get("/me/knowledge-mastery", response_model=KnowledgeMasteryListResponse)
async def get_knowledge_mastery(user: dict = Depends(require_user)):
    """获取用户知识掌握图谱"""
    mastery_list = memory_service.get_knowledge_mastery_list(user["id"])
    items = [
        KnowledgeMastery(
            chunk_id=m["chunk_id"],
            content_id=m["content_id"],
            mastery_level=m["mastery_level"],
            attempt_count=m["attempt_count"],
            correct_count=m["correct_count"],
            avg_score=m["avg_score"],
            best_score=m["best_score"],
            last_reviewed_at=m.get("last_reviewed_at"),
            review_stage=m["review_stage"],
            retention_rate=m["retention_rate"],
            is_weak_point=m["is_weak_point"],
            is_mastered=m["is_mastered"],
            chunk_content=m.get("chunk_content"),
            content_title=m.get("content_title"),
        )
        for m in mastery_list
    ]
    return KnowledgeMasteryListResponse(items=items, total_count=len(items))


@router.get("/me/weak-points", response_model=WeakPointListResponse)
async def get_weak_points(user: dict = Depends(require_user)):
    """获取用户薄弱知识点（具体到chunk级别）"""
    weak_points = memory_service.get_weak_points(user["id"])
    items = [
        WeakPointDetail(
            chunk_id=wp["chunk_id"],
            content_id=wp["content_id"],
            content_title=wp.get("content_title"),
            chunk_content=wp.get("chunk_content"),
            mastery_level=wp["mastery_level"],
            attempt_count=wp["attempt_count"],
            correct_count=wp["correct_count"],
            avg_score=wp["avg_score"],
            is_mastered=wp["is_mastered"],
        )
        for wp in weak_points
    ]
    return WeakPointListResponse(items=items, total_count=len(items))
