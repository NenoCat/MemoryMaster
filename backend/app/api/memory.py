from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
from ..models.schemas import ReviewListResponse, ReviewScheduleRequest, ReviewScheduleResponse
from ..agents import MemoryAgent
from ..services import data_store
from ..core.security import require_user

router = APIRouter(prefix="/memory", tags=["memory"])
memory_agent = MemoryAgent()


@router.get("/reviews", response_model=ReviewListResponse)
async def get_reviews(user: dict = Depends(require_user)):
    """获取当前用户待复习内容"""
    schedules = data_store.get_review_schedules(user["id"])

    chunk_contents = {}
    chunk_keywords = {}
    for schedule in schedules:
        chunk_id = schedule.get("chunk_id")
        if chunk_id:
            chunk = data_store.get_chunk(chunk_id)
            if chunk:
                chunk_contents[chunk_id] = chunk.get("content", "")
                chunk_keywords[chunk_id] = chunk.get("keywords", [])

    result = await memory_agent.process({
        "action": "get_reviews",
        "user_id": user["id"],
        "review_schedules": schedules,
        "chunk_contents": chunk_contents,
        "chunk_keywords": chunk_keywords
    })

    return ReviewListResponse(**result)


@router.post("/schedule", response_model=ReviewScheduleResponse)
async def schedule_review(request: ReviewScheduleRequest, user: dict = Depends(require_user)):
    """安排复习计划"""
    schedules = data_store.get_review_schedules(user["id"])
    current_schedule = next(
        (s for s in schedules if s.get("chunk_id") == request.chunk_id),
        None
    )

    current_stage = current_schedule.get("review_count", 0) if current_schedule else 0
    content_id = current_schedule.get("content_id") if current_schedule else None

    if not content_id:
        chunk = data_store.get_chunk(request.chunk_id)
        content_id = chunk.get("content_id") if chunk else request.chunk_id

    result = await memory_agent.process({
        "action": "schedule",
        "user_id": user["id"],
        "chunk_id": request.chunk_id,
        "current_stage": current_stage,
        "performance_score": request.performance_score
    })

    data_store.add_review_schedule(user["id"], {
        "chunk_id": request.chunk_id,
        "content_id": content_id,
        "review_count": result["review_stage"],
        "next_review_at": result["next_review_date"]
    })

    return ReviewScheduleResponse(**result)
