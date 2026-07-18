from fastapi import APIRouter, HTTPException, Depends
from typing import List
from ..models.schemas import (
    AnkiCardCreate, AnkiCardResponse, AnkiCardListResponse,
    AnkiReviewRequest, AnkiReviewResponse, AnkiDueCountResponse
)
from ..services.anki_service import anki_service
from ..core.security import require_user

router = APIRouter(prefix="/anki", tags=["anki"])


@router.post("/cards/{chunk_id}", response_model=AnkiCardListResponse)
async def generate_anki_cards(
    chunk_id: str,
    user: dict = Depends(require_user)
):
    """AI 自动为指定 chunk 生成 Anki 卡片"""
    from ..services import data_store

    chunk = data_store.get_chunk(chunk_id)
    if not chunk:
        raise HTTPException(status_code=404, detail="内容块不存在")

    content_id = chunk.get("content_id", "")
    user_id = user["id"]

    cards = await anki_service.generate_cards_for_chunk(user_id, chunk_id, content_id)

    return AnkiCardListResponse(
        cards=[AnkiCardResponse(**c) for c in cards],
        total_count=len(cards)
    )


@router.post("/cards/{chunk_id}/manual", response_model=AnkiCardResponse)
async def create_anki_card_manual(
    chunk_id: str,
    request: AnkiCardCreate,
    user: dict = Depends(require_user)
):
    """手动创建一张 Anki 卡片"""
    from ..services import data_store

    chunk = data_store.get_chunk(chunk_id)
    if not chunk:
        raise HTTPException(status_code=404, detail="内容块不存在")

    content_id = chunk.get("content_id", "")
    user_id = user["id"]

    card = anki_service.create_card(
        user_id=user_id,
        chunk_id=chunk_id,
        content_id=content_id,
        front=request.front,
        back=request.back,
        card_type=request.card_type,
    )

    return AnkiCardResponse(**card)


@router.get("/cards/{chunk_id}", response_model=AnkiCardListResponse)
async def get_chunk_anki_cards(
    chunk_id: str,
    user: dict = Depends(require_user)
):
    """获取某个 chunk 下的所有 Anki 卡片"""
    cards = anki_service.get_chunk_cards(chunk_id, user["id"])
    return AnkiCardListResponse(
        cards=[AnkiCardResponse(**c) for c in cards],
        total_count=len(cards)
    )


@router.get("/due-cards", response_model=AnkiCardListResponse)
async def get_due_anki_cards(user: dict = Depends(require_user)):
    """获取今日到期的 Anki 卡片"""
    cards = anki_service.get_due_cards(user["id"])
    return AnkiCardListResponse(
        cards=[AnkiCardResponse(**c) for c in cards],
        total_count=len(cards)
    )


@router.get("/due-count", response_model=AnkiDueCountResponse)
async def get_due_anki_count(user: dict = Depends(require_user)):
    """获取到期 Anki 卡片数量"""
    count = anki_service.get_due_count(user["id"])
    return AnkiDueCountResponse(count=count)


@router.post("/cards/{card_id}/review", response_model=AnkiReviewResponse)
async def review_anki_card(
    card_id: str,
    request: AnkiReviewRequest,
    user: dict = Depends(require_user)
):
    """复习一张 Anki 卡片，提交评分并更新 SM-2 状态"""
    try:
        card = anki_service.review_card(card_id, user["id"], request.rating)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    prev_interval = card.get("interval", 1.0)
    return AnkiReviewResponse(
        card=AnkiCardResponse(**card),
        prev_interval=prev_interval,
        new_interval=card["interval"],
    )


@router.delete("/cards/{card_id}")
async def delete_anki_card(
    card_id: str,
    user: dict = Depends(require_user)
):
    """删除一张 Anki 卡片"""
    card = anki_service.get_due_cards(user["id"])
    existing = None
    for c in card:
        if c["id"] == card_id:
            existing = c
            break
    if not existing:
        from ..services import data_store
        from ..core.database import db_store
        existing = db_store.get_anki_card(card_id)
    if not existing:
        raise HTTPException(status_code=404, detail="卡片不存在")
    anki_service.delete_card(card_id)
    return {"success": True, "message": "卡片已删除"}
