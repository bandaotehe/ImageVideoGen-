import sqlite3
import json
import threading
from contextlib import contextmanager
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from config.config import SECRET_KEY, ALGORITHM

DB_PATH = "users.db"
db_lock = threading.Lock()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")


@contextmanager
def get_db_connection():
    """获取数据库连接（上下文管理器，确保连接一定关闭）"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def get_user_by_id(user_id: str):
    """根据用户ID获取用户"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()

    if not row:
        return None

    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "password": row["password"],
        "nickname": row["nickname"],
        "email": row["email"],
        "phone": row["phone"],
        "avatar": row["avatar"],
        "roles": json.loads(row["roles"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"]
    }


async def get_current_user(token: str = Depends(oauth2_scheme)):
    """从 Token 中获取当前用户信息，验证 Token 有效性"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的令牌",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise credentials_exception

    user = get_user_by_id(user_id)
    if user is None:
        raise credentials_exception
    return user


def require_roles(*required_roles):
    """创建一个依赖，检查用户是否拥有指定角色之一"""
    async def role_checker(current_user: dict = Depends(get_current_user)):
        user_roles = current_user.get("roles", [])
        if not any(role in user_roles for role in required_roles):
            raise HTTPException(status_code=403, detail="权限不足")
        return current_user
    return role_checker
