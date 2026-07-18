import uuid
import asyncio
from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, File, Form, Depends
from datetime import datetime
from typing import List
from ..models.schemas import (
    TrainingStartRequest, TrainingStartResponse,
    AnswerSubmitRequest, AnswerSubmitResponse,
    TrainingMode, QuestionGenerationProgress
)
from ..agents import TrainingAgent, MemoryAgent
from ..agents.event_detector import event_detector
from ..services import data_store
from ..services.memory_service import memory_service
from ..core.stt import stt_client
from ..core.security import require_user, get_current_user
from .websocket import connection_manager

router = APIRouter(prefix="/training", tags=["training"])
training_agent = TrainingAgent()
memory_agent = MemoryAgent()


async def generate_questions_async(
    task_id: str,
    session_id: str,
    chunks: List[dict],
    mode: TrainingMode,
    question_count: int,
    user_id: str
):
    """异步生成题目并更新进度 - 支持薄弱点优先，生成后通过 WebSocket 推送"""
    try:
        # 获取用户学习记录用于薄弱点分析
        learning_records = data_store.get_learning_records(user_id)

        # 推送"生成中"状态
        await connection_manager.send_to_task(task_id, {
            "type": "progress",
            "task_id": task_id,
            "status": "generating",
            "progress": 10,
            "message": "正在生成题目..."
        })

        # 使用 training_agent 的智能选题逻辑
        result = await training_agent.process({
            "action": "start",
            "chunks": chunks,
            "mode": mode,
            "question_count": question_count,
            "user_id": user_id,
            "learning_records": learning_records
        })

        questions = [q.model_dump() for q in result.get("questions", [])]
        total = len(questions)

        # 逐步更新进度（模拟渐进式推送）
        for i in range(total):
            data_store.update_question_task_progress(task_id, i + 1, questions[:i+1])
            # 每生成一题推送进度
            progress_pct = int(((i + 1) / total) * 100) if total > 0 else 100
            await connection_manager.send_to_task(task_id, {
                "type": "progress",
                "task_id": task_id,
                "status": "generating",
                "progress": progress_pct,
                "generated_count": i + 1,
                "total_count": total
            })

        # 完成所有题目生成
        data_store.complete_question_task(task_id, questions)

        # 更新会话数据
        session = data_store.get_session(session_id)
        if session:
            session["questions"] = questions
            data_store.save_session(session_id, session)

        # 🎉 推送完成消息（带完整题目列表）
        await connection_manager.send_to_task(task_id, {
            "type": "completed",
            "task_id": task_id,
            "session_id": session_id,
            "status": "completed",
            "progress": 100,
            "total_count": total,
            "questions": questions
        })

    except Exception as e:
        data_store.fail_question_task(task_id, str(e))
        # 推送错误消息
        await connection_manager.send_to_task(task_id, {
            "type": "error",
            "task_id": task_id,
            "message": str(e)
        })


@router.post("/start", response_model=TrainingStartResponse)
async def start_training(
    request: TrainingStartRequest,
    background_tasks: BackgroundTasks,
    user: dict = Depends(require_user)
):
    """开始训练会话 - 异步生成题目"""
    session_id = str(uuid.uuid4())
    task_id = str(uuid.uuid4())
    user_id = user["id"]

    if request.mode == TrainingMode.WRONG_BOOK:
        wrong_records = data_store.get_wrong_records(user_id, request.question_count)

        if not wrong_records:
            raise HTTPException(status_code=404, detail="暂无错题记录，请先进行其他模式的训练")

        questions = []
        for record in wrong_records:
            original_mode = record.get("mode", "fill_blank")
            options = record.get("options", [])
            questions.append({
                "id": str(uuid.uuid4()),
                "content_id": record.get("content_id", ""),
                "chunk_id": record.get("chunk_id", ""),
                "mode": original_mode,
                "question": record.get("question_text", ""),
                "options": options if options else None,
                "answer": record.get("correct_answer", ""),
                "hints": []
            })

        data_store.save_session(session_id, {
            "session_id": session_id,
            "user_id": user_id,
            "mode": request.mode,
            "questions": questions,
            "started_at": datetime.now()
        })

        return TrainingStartResponse(
            session_id=session_id,
            task_id="",
            questions=questions,
            status="completed",
            progress=100
        )
    elif request.mode == TrainingMode.VOICE and request.voice_selections:
        all_chunks = []
        for selection in request.voice_selections:
            chunk_data = {
                "id": selection.get("chunk_id") or str(uuid.uuid4()),
                "content_id": selection["content_id"],
                "content": selection["content"],
                "keywords": [],
                "tags": [],
                "difficulty": "medium"
            }
            all_chunks.append(chunk_data)
        
        result = await training_agent.process({
            "action": "start",
            "chunks": all_chunks,
            "mode": TrainingMode.VOICE,
            "question_count": len(all_chunks),
            "user_id": user_id,
            "learning_records": []
        })
        
        questions = [q.model_dump() for q in result.get("questions", [])]
        
        data_store.save_session(session_id, {
            "session_id": session_id,
            "user_id": user_id,
            "mode": request.mode,
            "questions": questions,
            "started_at": datetime.now()
        })
        
        return TrainingStartResponse(
            session_id=session_id,
            task_id="",
            questions=questions,
            status="completed",
            progress=100
        )
    else:
        contents = data_store.get_all_contents()

        if request.content_ids:
            contents = [c for c in contents if c["id"] in request.content_ids]

        if not contents:
            raise HTTPException(status_code=404, detail="没有可用的学习内容")

        all_chunks = []
        for content in contents:
            chunks = data_store.get_chunks_by_content(content["id"])
            all_chunks.extend(chunks)

        if not all_chunks:
            raise HTTPException(status_code=404, detail="没有可用的内容块")

        actual_question_count = request.question_count

        data_store.create_question_task(
            task_id=task_id,
            session_id=session_id,
            user_id=user_id,
            mode=request.mode.value,
            total_count=actual_question_count
        )

        data_store.save_session(session_id, {
            "session_id": session_id,
            "user_id": user_id,
            "mode": request.mode,
            "questions": [],
            "started_at": datetime.now()
        })

        background_tasks.add_task(
            generate_questions_async,
            task_id,
            session_id,
            all_chunks,
            request.mode,
            actual_question_count,
            user_id
        )

        return TrainingStartResponse(
            session_id=session_id,
            task_id=task_id,
            questions=[],
            status="pending",
            progress=0
        )


@router.post("/answer", response_model=AnswerSubmitResponse)
async def submit_answer(
    request: AnswerSubmitRequest,
    user: dict = Depends(require_user)
):
    """提交答案"""
    session = data_store.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    questions = session.get("questions", [])
    question = next((q for q in questions if q["id"] == request.question_id), None)

    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    result = await training_agent.process({
        "action": "evaluate",
        "correct_answer": question["answer"],
        "answer": request.answer,
        "mode": question.get("mode", session.get("mode"))
    })

    user_id = user["id"]
    chunk_id = question.get("chunk_id")
    content_id = question.get("content_id")

    data_store.add_learning_record(user_id, {
        "session_id": request.session_id,
        "question_id": request.question_id,
        "content_id": content_id,
        "chunk_id": chunk_id,
        "mode": question.get("mode", session.get("mode")),
        "correct": result["correct"],
        "score": result["score"],
        "user_answer": request.answer,
        "correct_answer": result["correct_answer"],
        "explanation": result["explanation"],
        "suggestions": result.get("suggestions", []),
        "question_text": question.get("question", ""),
        "options": question.get("options", []),
        "date": datetime.now().isoformat()
    })

    # 自动安排复习计划
    if chunk_id:
        try:
            schedules = data_store.get_review_schedules(user_id)
            current_schedule = next(
                (s for s in schedules if s.get("chunk_id") == chunk_id),
                None
            )
            current_stage = current_schedule.get("review_count", 0) if current_schedule else 0

            schedule_result = await memory_agent.process({
                "action": "schedule",
                "user_id": user_id,
                "chunk_id": chunk_id,
                "current_stage": current_stage,
                "performance_score": result["score"]
            })

            data_store.add_review_schedule(user_id, {
                "chunk_id": chunk_id,
                "content_id": content_id or chunk_id,
                "next_review_at": schedule_result["next_review_date"],
                "review_count": schedule_result["review_stage"],
                "retention_rate": 1.0
            })
        except Exception as e:
            print(f"安排复习计划失败: {e}")

    # 事件检测 + 知识掌握更新
    try:
        recent_records = data_store.get_recent_learning_records(user_id, limit=20)
        existing_mastery = data_store.get_knowledge_mastery(user_id, chunk_id) if chunk_id else None

        chunk_data = data_store.get_chunk(chunk_id) if chunk_id else None
        difficulty = chunk_data.get("difficulty", "medium") if chunk_data else "medium"

        answer_context = {
            "session_id": request.session_id,
            "content_id": content_id,
            "chunk_id": chunk_id,
            "score": result["score"],
            "correct": result["correct"],
            "mode": question.get("mode", session.get("mode")),
            "difficulty": difficulty,
        }

        memory_service.detect_and_record(user_id, answer_context, recent_records, existing_mastery)

        if chunk_id and content_id:
            memory_service.update_knowledge_mastery(user_id, chunk_id, content_id, answer_context)
    except Exception as e:
        print(f"记忆事件检测失败: {e}")

    return AnswerSubmitResponse(
        correct=result["correct"],
        score=result["score"],
        correct_answer=result["correct_answer"],
        explanation=result["explanation"],
        suggestions=result.get("suggestions", [])
    )


@router.get("/task/{task_id}/progress", response_model=QuestionGenerationProgress)
async def get_question_progress(task_id: str, user: dict = Depends(require_user)):
    """获取题目生成进度（HTTP 轮询备用接口）"""
    task = data_store.get_question_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 确保只能查看自己的任务
    if task.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此任务")

    progress = int((task["generated_count"] / task["total_count"]) * 100) if task["total_count"] > 0 else 0

    return QuestionGenerationProgress(
        task_id=task["task_id"],
        session_id=task["session_id"],
        status=task["status"],
        progress=progress,
        total_count=task["total_count"],
        generated_count=task["generated_count"],
        questions=task.get("questions", []),
        error_message=task.get("error_message")
    )


@router.get("/session/{session_id}")
async def get_session(session_id: str, user: dict = Depends(require_user)):
    """获取会话信息"""
    session = data_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    if session.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    return session


@router.get("/history")
async def get_training_history(user: dict = Depends(require_user)):
    """获取用户训练历史记录"""
    records = data_store.get_learning_records(user["id"])
    return records


@router.get("/today-count")
async def get_today_training_count(user: dict = Depends(require_user)):
    """获取今日训练题目数量（SQL 层面过滤）"""
    from ..core.database import get_db_connection
    conn = get_db_connection()
    cursor = conn.cursor()
    today_str = datetime.now().date().isoformat()
    cursor.execute(
        "SELECT COUNT(*) FROM learning_records WHERE user_id = ? AND date(date) = ?",
        (user["id"], today_str)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return {"count": count}


@router.post("/session/{session_id}/end")
async def end_session(session_id: str, user: dict = Depends(require_user)):
    """结束训练会话"""
    session = data_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    if session.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    session["ended_at"] = datetime.now()
    data_store.save_session(session_id, session)

    # 会话总结 + 短期记忆沉淀
    try:
        user_id = user["id"]
        records = data_store.get_learning_records(user_id)
        session_records = [r for r in records if r.get("session_id") == session_id]
        memory_service.record_session_summary(user_id, session_id, session_records)

        if session_records:
            all_records = data_store.get_learning_records(user_id)
            mode_event = event_detector.detect_mode_preference(user_id, all_records)
            if mode_event:
                data_store.add_memory_event(user_id, mode_event)
    except Exception as e:
        print(f"会话记忆沉淀失败: {e}")

    return {"success": True, "message": "会话已结束"}


@router.post("/voice-answer", response_model=AnswerSubmitResponse)
async def submit_voice_answer(
    session_id: str = Form(...),
    question_id: str = Form(...),
    audio: UploadFile = File(...),
    user: dict = Depends(require_user)
):
    """提交语音答案 - 自动语音识别后评估"""
    session = data_store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    if session.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="无权访问此会话")

    questions = session.get("questions", [])
    question = next((q for q in questions if q["id"] == question_id), None)

    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    # 语音识别
    try:
        audio_bytes = await audio.read()
        transcribed_text = await stt_client.transcribe_bytes(audio_bytes, filename=audio.filename)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=f"语音识别服务未配置: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音识别失败: {e}")

    if not transcribed_text:
        raise HTTPException(status_code=400, detail="无法识别语音内容，请重新录制")

    # 评估识别出的文本
    result = await training_agent.process({
        "action": "evaluate",
        "correct_answer": question["answer"],
        "answer": transcribed_text,
        "question": question.get("question", "")
    })

    user_id = user["id"]
    chunk_id = question.get("chunk_id")
    content_id = question.get("content_id")

    # 保存学习记录（包含原始语音转文字结果）
    data_store.add_learning_record(user_id, {
        "session_id": session_id,
        "question_id": question_id,
        "content_id": content_id,
        "chunk_id": chunk_id,
        "mode": question.get("mode", "voice"),
        "correct": result["correct"],
        "score": result["score"],
        "user_answer": transcribed_text,
        "correct_answer": result["correct_answer"],
        "explanation": result["explanation"],
        "suggestions": result.get("suggestions", []),
        "question_text": question.get("question", ""),
        "options": question.get("options", []),
        "date": datetime.now().isoformat()
    })

    # 自动安排复习计划
    if chunk_id:
        try:
            schedules = data_store.get_review_schedules(user_id)
            current_schedule = next(
                (s for s in schedules if s.get("chunk_id") == chunk_id),
                None
            )
            current_stage = current_schedule.get("review_count", 0) if current_schedule else 0

            schedule_result = await memory_agent.process({
                "action": "schedule",
                "user_id": user_id,
                "chunk_id": chunk_id,
                "current_stage": current_stage,
                "performance_score": result["score"]
            })

            data_store.add_review_schedule(user_id, {
                "chunk_id": chunk_id,
                "content_id": content_id or chunk_id,
                "next_review_at": schedule_result["next_review_date"],
                "review_count": schedule_result["review_stage"],
                "retention_rate": 1.0
            })
        except Exception as e:
            print(f"安排复习计划失败: {e}")

    # 事件检测 + 知识掌握更新（语音答题）
    try:
        recent_records = data_store.get_recent_learning_records(user_id, limit=20)
        existing_mastery = data_store.get_knowledge_mastery(user_id, chunk_id) if chunk_id else None

        chunk_data = data_store.get_chunk(chunk_id) if chunk_id else None
        difficulty = chunk_data.get("difficulty", "medium") if chunk_data else "medium"

        answer_context = {
            "session_id": session_id,
            "content_id": content_id,
            "chunk_id": chunk_id,
            "score": result["score"],
            "correct": result["correct"],
            "mode": "voice",
            "difficulty": difficulty,
        }

        memory_service.detect_and_record(user_id, answer_context, recent_records, existing_mastery)

        if chunk_id and content_id:
            memory_service.update_knowledge_mastery(user_id, chunk_id, content_id, answer_context)
    except Exception as e:
        print(f"记忆事件检测失败: {e}")

    return AnswerSubmitResponse(
        correct=result["correct"],
        score=result["score"],
        correct_answer=result["correct_answer"],
        explanation=result["explanation"],
        suggestions=result.get("suggestions", [])
    )
