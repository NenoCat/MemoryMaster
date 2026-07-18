from fastapi import APIRouter
from .auth import router as auth_router
from .content import router as content_router
from .training import router as training_router
from .profile import router as profile_router
from .memory import router as memory_router
from .anki import router as anki_router
from .chat import router as chat_router
from .websocket import router as ws_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(content_router)
api_router.include_router(training_router)
api_router.include_router(profile_router)
api_router.include_router(memory_router)
api_router.include_router(anki_router)
api_router.include_router(chat_router)
# WebSocket 路由在 main.py 中单独注册，不加 /api 前缀
# api_router.include_router(ws_router)
