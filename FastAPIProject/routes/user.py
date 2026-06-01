"""
用户管理模块
功能：用户注册、登录、信息管理、JWT Token认证
"""
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta
from typing import Optional
import hashlib
import json

import jwt
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel

from config.config import SECRET_KEY, ALGORITHM, AVAILABLE_ROLES
from middleware.permission import get_current_user, require_roles

router = APIRouter()

# ==========================================
# 1. JWT配置
# ==========================================

ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24小时

# ==========================================
# 2. 数据库配置
# ==========================================

DB_PATH = "users.db"
db_lock = threading.Lock()



@contextmanager
def get_db_connection():
    """获取数据库连接（上下文管理器，确保连接一定关闭）"""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """初始化用户数据库表"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 创建用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nickname TEXT DEFAULT '',
                email TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                avatar TEXT DEFAULT '',
                roles TEXT DEFAULT '["user"]',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.commit()


def get_timestamp():
    """获取当前时间戳"""
    return datetime.now().isoformat()


def hash_password(password: str) -> str:
    """密码哈希"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """验证密码"""
    return hash_password(password) == hashed


# ==========================================
# 3. Token函数
# ==========================================

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    """验证令牌"""
    import traceback
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print(f"[Token验证] 解析成功: {payload}")
        return payload
    except jwt.ExpiredSignatureError:
        print(f"[Token验证] Token已过期")
        return None
    except jwt.InvalidTokenError as e:
        print(f"[Token验证] Token无效: {e}")
        print(f"[Token验证] 当前SECRET_KEY: [{SECRET_KEY}]")
        return None
    except Exception as e:
        print(f"[Token验证] 其他异常: {e}")
        print(traceback.format_exc())
        return None


# 初始化数据库
init_db()


# ==========================================
# 2. 数据模型
# ==========================================


class RegisterRequest(BaseModel):
    """注册请求"""
    username: str
    password: str
    nickname: str = ""
    email: str = ""
    phone: str = ""


class LoginRequest(BaseModel):
    """登录请求"""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str = "bearer"


class ChangePasswordRequest(BaseModel):
    """修改密码请求"""
    old_password: str
    new_password: str


class UpdateUserRequest(BaseModel):
    """更新用户信息请求"""
    nickname: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar: Optional[str] = None


# ==========================================
# 3. 数据库操作函数
# ==========================================


def create_user(user_data: dict) -> bool:
    """创建用户"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users 
                (user_id, username, password, nickname, email, phone, avatar, roles, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                user_data["user_id"],
                user_data["username"],
                user_data["password"],
                user_data.get("nickname", ""),
                user_data.get("email", ""),
                user_data.get("phone", ""),
                user_data.get("avatar", ""),
                user_data.get("roles", json.dumps(["user"])),
                user_data["created_at"],
                user_data["updated_at"]
            ))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def get_user_by_username(username: str) -> Optional[dict]:
    """根据用户名获取用户"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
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


def get_user_by_id(user_id: str) -> Optional[dict]:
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


def update_user(user_id: str, update_data: dict) -> bool:
    """更新用户信息"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        set_clauses = []
        values = []

        if "nickname" in update_data and update_data["nickname"] is not None:
            set_clauses.append("nickname = ?")
            values.append(update_data["nickname"])
        if "email" in update_data and update_data["email"] is not None:
            set_clauses.append("email = ?")
            values.append(update_data["email"])
        if "phone" in update_data and update_data["phone"] is not None:
            set_clauses.append("phone = ?")
            values.append(update_data["phone"])
        if "avatar" in update_data and update_data["avatar"] is not None:
            set_clauses.append("avatar = ?")
            values.append(update_data["avatar"])

        if not set_clauses:
            return False

        set_clauses.append("updated_at = ?")
        values.append(get_timestamp())
        values.append(user_id)

        cursor.execute(
            f"UPDATE users SET {', '.join(set_clauses)} WHERE user_id = ?",
            values
        )
        conn.commit()
        updated = cursor.rowcount > 0
        return updated


def delete_user(user_id: str) -> bool:
    """删除用户"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        return deleted


def get_all_users() -> list:
    """获取所有用户"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, username, nickname, email, phone, avatar, roles, created_at, updated_at FROM users ORDER BY created_at DESC")
        rows = cursor.fetchall()

    users = []
    for row in rows:
        users.append({
            "user_id": row["user_id"],
            "username": row["username"],
            "nickname": row["nickname"],
            "email": row["email"],
            "phone": row["phone"],
            "avatar": row["avatar"] or "https://wpimg.wallstcn.com/f778738c-e4f8-4870-b634-56703b4acafe.gif",
            "roles": json.loads(row["roles"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    return users


# ==========================================
# 4. API 路由
# ==========================================


@router.post("/user/register")
async def register(data: RegisterRequest):
    """
    用户注册接口
    """
    # 检查用户名是否已存在
    existing_user = get_user_by_username(data.username)
    if existing_user:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user_id = str(uuid.uuid4())
    timestamp = get_timestamp()

    user_data = {
        "user_id": user_id,
        "username": data.username,
        "password": hash_password(data.password),
        "nickname": data.nickname or data.username,
        "email": data.email,
        "phone": data.phone,
        "created_at": timestamp,
        "updated_at": timestamp
    }

    success = create_user(user_data)
    if not success:
        raise HTTPException(status_code=500, detail="注册失败")

    return {
        "code": 20000,
        "status": "success",
        "message": "注册成功",
        "data": {"user_id": user_id}
    }



@router.post("/user/login")
async def login(data: LoginRequest):
    """
    用户登录接口
    """
    user = get_user_by_username(data.username)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not verify_password(data.password, user["password"]):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 创建 JWT Token
    access_token = create_access_token(data={"sub": user["user_id"]})
    print("生成的访问令牌:", access_token)

    return {
        "code": 20000,
        "message": "登录成功",
        "data": {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": user["user_id"],
            "username": user["username"],
            "nickname": user["nickname"],
            "avatar": user["avatar"] or "https://wpimg.wallstcn.com/f778738c-e4f8-4870-b634-56703b4acafe.gif",
            "roles": user["roles"]
        }
    }


@router.get("/user/info")
async def get_user_info(current_user: dict = Depends(get_current_user)):
    """
    获取当前用户信息接口（需要认证）
    """
    return {
        "code": 20000,
        "message": "获取成功",
        "data": {
            "user_id": current_user["user_id"],
            "username": current_user["username"],
            "nickname": current_user["nickname"],
            "email": current_user["email"],
            "phone": current_user["phone"],
            "avatar": current_user["avatar"] or "https://wpimg.wallstcn.com/f778738c-e4f8-4870-b634-56703b4acafe.gif",
            "roles": current_user["roles"],
            "created_at": current_user["created_at"]
        }
    }


@router.put("/user/profile")
async def update_profile(data: UpdateUserRequest, current_user: dict = Depends(get_current_user)):
    """
    更新当前用户信息接口（需要认证）
    """
    user_id = current_user["user_id"]

    update_data = {}
    if data.nickname is not None:
        update_data["nickname"] = data.nickname
    if data.email is not None:
        update_data["email"] = data.email
    if data.phone is not None:
        update_data["phone"] = data.phone
    if data.avatar is not None:
        update_data["avatar"] = data.avatar

    success = update_user(user_id, update_data)
    if not success:
        raise HTTPException(status_code=500, detail="更新失败")

    return {
        "code": 20000,
        "status": "success",
        "message": "更新成功"
    }


@router.post("/user/change-password")
async def change_password(data: ChangePasswordRequest, current_user: dict = Depends(get_current_user)):
    """修改密码接口（需要认证）"""
    user_id = current_user["user_id"]
    if not verify_password(data.old_password, current_user["password"]):
        raise HTTPException(status_code=400, detail="原密码错误")
    success = update_user(user_id, {"password": hash_password(data.new_password)})
    if not success:
        raise HTTPException(status_code=500, detail="密码修改失败")
    return {"code": 20000, "status": "success", "message": "密码修改成功"}


@router.delete("/user/account/{user_id}")
async def delete_user_account(user_id: str, current_user: dict = Depends(get_current_user)):
    """删除用户账号（需要认证，只能删除自己或管理员删除任意用户）"""
    # 权限校验：只能删除自己，或者管理员可以删除任意用户
    if current_user["user_id"] != user_id and "admin" not in current_user.get("roles", []):
        raise HTTPException(status_code=403, detail="无权删除其他用户")

    success = delete_user(user_id)
    if not success:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"code": 20000, "status": "success", "message": "删除成功"}


@router.get("/user/list", dependencies=[Depends(require_roles("admin"))])
async def list_users():
    """
    获取用户列表（管理员用）
    """
    users = get_all_users()
    return {
        "code": 20000,
        "status": "success",
        "data": users
    }


@router.put("/user/{user_id}/roles", dependencies=[Depends(require_roles("admin"))])
async def update_user_roles(user_id: str, roles: list[str]):
    """修改用户角色（仅 admin）"""
    # 验证 roles 中的每个角色是否在 AVAILABLE_ROLES 中
    for role in roles:
        if role not in AVAILABLE_ROLES:
            raise HTTPException(status_code=400, detail=f"无效的角色: {role}")

    # 更新数据库中该用户的 roles 字段
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET roles = ?, updated_at = ? WHERE user_id = ?",
            (json.dumps(roles), get_timestamp(), user_id)
        )
        conn.commit()
        updated = cursor.rowcount > 0

    if not updated:
        raise HTTPException(status_code=404, detail="用户不存在")

    user = get_user_by_id(user_id)
    return {
        "code": 20000,
        "status": "success",
        "message": "角色更新成功",
        "data": {
            "user_id": user["user_id"],
            "username": user["username"],
            "roles": user["roles"]
        }
    }


@router.get("/user/roles", dependencies=[Depends(require_roles("admin"))])
async def get_available_roles():
    """获取所有可用角色列表"""
    return {"code": 200, "data": AVAILABLE_ROLES}


@router.post("/user/logout")
async def logout():
    """
    用户登出接口
    """
    return {"code": 200, "message": "登出成功", "data": None}