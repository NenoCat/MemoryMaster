from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import api_router
from app.api.websocket import router as ws_router
from app.core.config import get_settings
from app.core.vector_store import embedding_client

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="MemoryMaster - 智能记忆训练系统后端 API",
    version="1.0.0",
    debug=settings.DEBUG
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router, prefix="/api")
# WebSocket 路由（不加 /api 前缀，路径为 /ws/training/{task_id}）
app.include_router(ws_router)


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理资源"""
    await embedding_client.close()


@app.get("/")
async def root():
    return {
        "message": "Welcome to MemoryMaster API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    from fastapi.cli import main as fastapi_main
    import sys
    sys.argv = ["fastapi", "run", "main.py", "--host", settings.HOST, "--port", str(settings.PORT)]
    if settings.DEBUG:
        sys.argv.append("--reload")
    fastapi_main()
