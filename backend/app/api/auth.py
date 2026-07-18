"""用户认证 API"""
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from ..models.schemas import UserCreate, UserUpdate, UserLogin, UserResponse, Token, PasswordChange
from ..core.security import hash_password, verify_password, create_access_token, require_user, get_current_user
from ..services import data_store

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse)
async def register(request: UserCreate):
    """用户注册"""
    # 检查用户名是否已存在
    existing = data_store.get_user_by_username(request.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已被注册"
        )

    user_id = str(uuid.uuid4())
    password_hash = hash_password(request.password)
    now = datetime.now().isoformat()

    data_store.save_user(user_id, {
        "username": request.username,
        "email": request.email,
        "password_hash": password_hash,
        "nickname": request.nickname or request.username,
        "created_at": now
    })

    return UserResponse(
        id=user_id,
        username=request.username,
        email=request.email,
        nickname=request.nickname or request.username,
        created_at=datetime.fromisoformat(now)
    )


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """用户登录（OAuth2 密码模式）"""
    user = data_store.get_user_by_username(form_data.username)
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={
            "sub": user["id"],
            "username": user["username"],
            "token_version": user.get("token_version", 1)
        }
    )
    return Token(access_token=access_token)


@router.get("/me", response_model=UserResponse)
async def get_me(user: dict = Depends(require_user)):
    """获取当前登录用户信息"""
    user_data = data_store.get_user_by_id(user["id"])
    if not user_data:
        raise HTTPException(status_code=404, detail="用户不存在")

    return UserResponse(
        id=user_data["id"],
        username=user_data["username"],
        email=user_data["email"],
        nickname=user_data.get("nickname"),
        created_at=datetime.fromisoformat(user_data["created_at"])
    )


@router.put("/me", response_model=UserResponse)
async def update_me(request: UserUpdate, user: dict = Depends(require_user)):
    """更新当前用户信息（仅支持修改 nickname 和 email，密码需通过 change-password 接口）"""
    user_data = data_store.get_user_by_id(user["id"])
    if not user_data:
        raise HTTPException(status_code=404, detail="用户不存在")

    updates = {}
    if request.nickname is not None:
        updates["nickname"] = request.nickname
    if request.email is not None:
        updates["email"] = request.email

    if updates:
        data_store.update_user(user["id"], updates)
        user_data.update(updates)

    return UserResponse(
        id=user_data["id"],
        username=user_data["username"],
        email=user_data["email"],
        nickname=user_data.get("nickname"),
        created_at=datetime.fromisoformat(user_data["created_at"])
    )


@router.post("/change-password")
async def change_password(request: PasswordChange, user: dict = Depends(require_user)):
    """修改密码（修改后旧 Token 自动失效，返回新 Token）"""
    user_data = data_store.get_user_by_id(user["id"])
    if not user_data:
        raise HTTPException(status_code=404, detail="用户不存在")

    if not verify_password(request.old_password, user_data["password_hash"]):
        raise HTTPException(status_code=400, detail="原密码错误")

    new_hash = hash_password(request.new_password)
    new_token_version = (user_data.get("token_version", 1) or 1) + 1
    data_store.update_user(user["id"], {
        "password_hash": new_hash,
        "token_version": new_token_version
    })

    # 颁发新 Token，使所有旧 Token 失效
    new_token = create_access_token(
        data={
            "sub": user_data["id"],
            "username": user_data["username"],
            "token_version": new_token_version
        }
    )

    return {"success": True, "message": "密码修改成功", "access_token": new_token}
