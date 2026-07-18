"""安全相关工具：密码哈希与 JWT 认证"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from .config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    """密码哈希"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建 JWT Token（包含 token_version 用于密码修改后失效旧 Token）"""
    settings = get_settings()
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """解码 JWT Token，返回 payload 或 None"""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        return None


async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> Optional[dict]:
    """获取当前登录用户，未登录返回 None（用于可选认证）"""
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    # 校验 token_version
    from ..services import data_store
    user_data = data_store.get_user_by_id(user_id)
    if not user_data:
        return None
    token_ver = payload.get("token_version", 1)
    if token_ver != user_data.get("token_version", 1):
        return None
    return {"id": user_id, "username": payload.get("username")}


async def require_user(token: Optional[str] = Depends(oauth2_scheme)) -> dict:
    """要求必须登录（用于需要认证的接口）"""
    user = await get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未登录或 token 已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_user_ws(token: str):
    """WebSocket 同步版鉴权（不依赖 Depends）"""
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    # 校验 token_version
    from ..services import data_store
    user_data = data_store.get_user_by_id(user_id)
    if not user_data:
        return None
    token_ver = payload.get("token_version", 1)
    if token_ver != user_data.get("token_version", 1):
        return None
    return {"id": user_id, "username": payload.get("username")}
