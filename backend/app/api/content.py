import asyncio
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import Response
from typing import List, Optional, Dict
from datetime import datetime
from ..models.schemas import (
    ContentImportRequest, ContentImportResponse,
    ContentDetail, ContentChunk,
    SimilarChunk, SimilarContentResponse,
    SearchResult, SearchContentResponse
)
from ..agents import ContentAgent
from ..services import data_store
from ..core.security import require_user, get_current_user
from ..core.vector_store import vector_store
from ..core.tts import tts_client

router = APIRouter(prefix="/content", tags=["content"])
content_agent = ContentAgent()


def _sync_add_chunks(content_id: str, chunks: List[Dict]):
    """同步包装：在后台线程中运行异步的向量存储添加操作"""
    print(f"[_sync_add_chunks] 后台任务开始 - content_id={content_id}, chunks数量={len(chunks)}")
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(vector_store.add_chunks(content_id, chunks))
        print(f"[_sync_add_chunks] 后台任务完成 - content_id={content_id}, result={result}")
    except Exception as e:
        print(f"[_sync_add_chunks] 后台任务异常 - content_id={content_id}, error={type(e).__name__}: {e}")
    finally:
        loop.close()


class ContentUpdateRequest(ContentImportRequest):
    """内容更新请求（复用导入请求的字段，但 text 可选）"""
    text: Optional[str] = None


@router.put("/{content_id}", response_model=ContentDetail)
async def update_content(
    content_id: str,
    request: ContentUpdateRequest,
    background_tasks: BackgroundTasks,
    user: dict = Depends(require_user)
):
    """更新内容（标题、标签），如提供 text 则重新分块"""
    content = data_store.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    title = request.title if request.title is not None else content.get("title", "")
    tags = request.tags if request.tags is not None else content.get("tags", [])

    if request.text or request.file_content:
        result = await content_agent.process({
            "text": request.text or "",
            "title": title,
            "tags": tags,
            "file_type": request.file_type,
            "file_content": request.file_content
        })

        data_store.save_content(content_id, {
            "id": content_id,
            "title": title,
            "tags": tags,
            "created_at": content.get("created_at", datetime.now().isoformat())
        })

        # 删除旧 chunks 和向量
        old_chunks = data_store.get_chunks_by_content(content_id)
        for old in old_chunks:
            data_store.delete_chunk(old["id"])
        vector_store.delete_by_content_id(content_id)

        for chunk in result["chunks"]:
            chunk_data = chunk.model_dump()
            chunk_data["content_id"] = content_id
            data_store.save_chunk(chunk.id, chunk_data)

        chunk_dicts = []
        for chunk in result["chunks"]:
            chunk_dict = chunk.model_dump()
            chunk_dict["content_id"] = content_id
            chunk_dicts.append(chunk_dict)
        background_tasks.add_task(_sync_add_chunks, content_id, chunk_dicts)

        chunks_data = data_store.get_chunks_by_content(content_id)
        chunks = [ContentChunk(**c) for c in chunks_data]

        return ContentDetail(
            id=content_id,
            title=title,
            chunks=chunks,
            tags=tags,
            created_at=content.get("created_at")
        )
    else:
        data_store.save_content(content_id, {
            "id": content_id,
            "title": title,
            "tags": tags,
            "created_at": content.get("created_at", datetime.now().isoformat())
        })

        chunks_data = data_store.get_chunks_by_content(content_id)
        chunks = [ContentChunk(**c) for c in chunks_data]

        return ContentDetail(
            id=content_id,
            title=title,
            chunks=chunks,
            tags=tags,
            created_at=content.get("created_at")
        )


@router.delete("/{content_id}")
async def delete_content(content_id: str, user: dict = Depends(require_user)):
    """删除内容（级联删除关联的 chunks 和向量）"""
    content = data_store.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    # 删除向量库中的相关向量
    vector_store.delete_by_content_id(content_id)

    data_store.delete_content(content_id)
    return {"success": True, "message": "内容已删除"}


@router.post("/import", response_model=ContentImportResponse)
async def import_content(
    request: ContentImportRequest,
    background_tasks: BackgroundTasks,
    user: dict = Depends(require_user)
):
    """导入学习内容"""
    print(f"[import_content] 收到导入请求 - file_type={request.file_type}, title={request.title}, pages数量={len(request.pages) if request.pages else 0}")

    result = await content_agent.process({
        "text": request.text or "",
        "title": request.title or "未命名内容",
        "tags": request.tags,
        "file_type": request.file_type,
        "file_content": request.file_content,
        "pages": request.pages
    })

    content_id = result["content_id"]
    print(f"[import_content] ContentAgent 处理完成 - content_id={content_id}, chunks数量={len(result['chunks'])}")

    data_store.save_content(content_id, {
        "id": content_id,
        "title": result["title"],
        "tags": request.tags,
        "created_at": result.get("chunks", [{}])[0].created_at if result.get("chunks") else None
    })
    print(f"[import_content] 内容已保存到 data_store")

    for chunk in result["chunks"]:
        chunk_data = chunk.model_dump()
        chunk_data["content_id"] = content_id
        data_store.save_chunk(chunk.id, chunk_data)
    print(f"[import_content] chunks 已保存到 data_store")

    chunk_dicts = []
    for chunk in result["chunks"]:
        chunk_dict = chunk.model_dump()
        chunk_dict["content_id"] = content_id
        chunk_dicts.append(chunk_dict)

    print(f"[import_content] 添加后台向量任务 - content_id={content_id}, chunk_dicts数量={len(chunk_dicts)}")
    background_tasks.add_task(_sync_add_chunks, content_id, chunk_dicts)

    print(f"[import_content] 返回响应 - content_id={content_id}, total_chunks={result['total_chunks']}")
    return ContentImportResponse(
        content_id=content_id,
        chunks=result["chunks"],
        total_chunks=result["total_chunks"]
    )


@router.get("/search", response_model=SearchContentResponse)
async def search_content(
    q: str = "",
    top_k: int = 10,
    user: dict = Depends(require_user)
):
    """中文文本搜索内容（基于标题、内容、关键词、标签的 LIKE 匹配）"""
    if not q or not q.strip():
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")

    search_results = data_store.search_chunks(q.strip(), limit=top_k)

    results = []
    for r in search_results:
        results.append(SearchResult(
            chunk_id=r["chunk_id"],
            content_id=r["content_id"],
            content=r["content"],
            title=r.get("title", ""),
            keywords=r.get("keywords", []),
            tags=r.get("tags", []),
            difficulty=r.get("difficulty", "medium"),
            similarity=0
        ))

    return SearchContentResponse(
        query=q,
        results=results,
        total_count=len(results)
    )


@router.get("/{content_id}", response_model=ContentDetail)
async def get_content(content_id: str, user: dict = Depends(require_user)):
    """获取内容详情"""
    content = data_store.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    chunks_data = data_store.get_chunks_by_content(content_id)
    chunks = [ContentChunk(**c) for c in chunks_data]

    return ContentDetail(
        id=content_id,
        title=content.get("title", ""),
        chunks=chunks,
        tags=content.get("tags", []),
        created_at=content.get("created_at")
    )


@router.get("", response_model=List[ContentDetail])
async def list_contents(user: dict = Depends(require_user)):
    """获取所有内容列表"""
    contents = data_store.get_all_contents()
    result = []

    for content in contents:
        content_id = content["id"]
        chunks_data = data_store.get_chunks_by_content(content_id)
        chunks = [ContentChunk(**c) for c in chunks_data]

        result.append(ContentDetail(
            id=content_id,
            title=content.get("title", ""),
            chunks=chunks,
            tags=content.get("tags", []),
            created_at=content.get("created_at")
        ))

    return result


@router.get("/{content_id}/similar", response_model=SimilarContentResponse)
async def get_similar_content(content_id: str):
    """获取与指定内容相似的其他内容"""
    content = data_store.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    chunks_data = data_store.get_chunks_by_content(content_id)
    if not chunks_data:
        return SimilarContentResponse(content_id=content_id, similar_chunks=[])

    first_chunk = chunks_data[0]
    similar_results = await vector_store.get_similar_chunks(
        chunk_id=first_chunk["id"],
        content_id=content_id,
        top_k=5
    )

    similar_chunks = [
        SimilarChunk(
            chunk_id=r["chunk_id"],
            content_id=r["content_id"],
            content=r["content"],
            keywords=r.get("keywords", []),
            tags=r.get("tags", []),
            difficulty=r.get("difficulty", "medium"),
            similarity=r["similarity"]
        )
        for r in similar_results
    ]

    return SimilarContentResponse(
        content_id=content_id,
        similar_chunks=similar_chunks
    )


@router.get("/{content_id}/chunks/{chunk_id}/tts")
async def get_chunk_tts(
    content_id: str,
    chunk_id: str,
    voice: str = "中文女",
    user: dict = Depends(require_user)
):
    """将chunk内容转换为语音"""
    chunk = data_store.get_chunk(chunk_id)
    if not chunk:
        raise HTTPException(status_code=404, detail="Chunk不存在")

    if chunk.get("content_id") != content_id:
        raise HTTPException(status_code=400, detail="Chunk不属于该内容")

    text = chunk.get("content", "")
    if not text:
        raise HTTPException(status_code=400, detail="Chunk内容为空")

    try:
        audio_bytes = await tts_client.synthesize(text, voice)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=f"TTS服务未配置: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音合成失败: {e}")

    return Response(
        content=audio_bytes,
        media_type="audio/wav",
        headers={
            "Content-Disposition": f'attachment; filename="chunk_{chunk_id}.wav"'
        }
    )
