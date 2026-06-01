"""
对话式AI聊天平台
功能：支持文字、图片输入，以及图片生成的多模态对话
采用异步任务模式，避免阻塞主线程
"""
import asyncio
import atexit
import gc
import json
import sqlite3
import threading
import uuid
import time
import random
from contextlib import contextmanager
from datetime import datetime
from typing import Dict, List, Optional, Union
from concurrent.futures import ThreadPoolExecutor
import logging
import base64
import os
import mimetypes
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import StreamingResponse
from google.genai.types import GenerateContentConfig, ImageConfig, Part
from pydantic import BaseModel
from PIL import Image
from io import BytesIO
import requests
from openai import OpenAI, AuthenticationError, PermissionDeniedError, RateLimitError, APITimeoutError, APIError

from middleware.permission import get_current_user
from config.ClientManager import get_gemini_client
from config.config import get_file_url, get_file_path, project_root, parse_url_to_local_path, parse_local_path_to_url

# ==========================================
# 任务过期清理配置
# ==========================================
TASK_EXPIRE_SECONDS = 180  # 已完成/失败的任务保留3分钟后自动清理（低内存优化）
TASK_CLEANUP_INTERVAL = 60  # 每1分钟执行一次清理（低内存优化）

logger = logging.getLogger(__name__)
# 注意：不要在这里调用 logging.basicConfig，
# 全局日志配置已在 main.py 中完成

router = APIRouter(dependencies=[Depends(get_current_user)])

# 获取Gemini客户端
gemini_client = get_gemini_client()


def _check_memory_available(threshold=80):
    """检查内存是否充足，超过阈值则返回False"""
    try:
        import psutil
        mem = psutil.virtual_memory()
        if mem.percent > threshold:
            logger.warning(f"内存使用率过高: {mem.percent}%（阈值{threshold}%），拒绝新任务")
            return False
    except ImportError:
        pass
    return True

# 多模态模型备选列表（按优先级排序）
MULTIMODAL_MODEL_FALLBACKS = [
    "gemini-3.1-pro-preview-thinking",
    "gemini-3-pro-preview-thinking",
    "doubao-seed-1.6-thinking",
    "qwen3.6-plus"
]

# 意图识别专用轻量级模型列表（按优先级排序）
INTENT_DETECTION_MODEL_FALLBACKS = [
    "gemini-3-flash-preview",
    "gemini-3.1-pro-preview-thinking",
    "gemini-3-pro-preview-thinking",
    "doubao-seed-1.6-thinking",
    "qwen3.6-plus"
]

# 生图模型备选列表（按优先级排序）
IMAGE_GEN_MODEL_FALLBACKS = [
    "gpt-image-2",
    "nano-banana-pro",
    "gemini-3-pro-image-preview",
    "nano-banana-2",
    "gemini-3.1-flash-image-preview",
    "wan2.7-image"
]





def image_to_base64(image_input: Union[str, bytes, Image.Image]) -> str:
    """
    将图片转换为Base64 Data URI字符串
    支持：文件路径、Base64字符串、PIL Image对象、bytes
    """

    def _convert_single(img_source) -> str:
        # 如果已经是Data URI格式
        if isinstance(img_source, str) and img_source.startswith("data:"):
            return img_source

        # 如果是PIL Image对象
        if isinstance(img_source, Image.Image):
            buffer = BytesIO()
            try:
                img_source.save(buffer, format="PNG")
                encoded = base64.b64encode(buffer.getvalue()).decode('utf-8')
                return f"data:image/png;base64,{encoded}"
            finally:
                buffer.close()

        # 如果是bytes
        if isinstance(img_source, bytes):
            encoded = base64.b64encode(img_source).decode('utf-8')
            return f"data:image/png;base64,{encoded}"

        # 如果是文件路径
        if isinstance(img_source, str):
            # 检查是否已经是Data URI
            if img_source.startswith("data:"):
                return img_source

            if not os.path.exists(img_source):
                raise FileNotFoundError(f"图片文件未找到: {img_source}")

            mime_type, _ = mimetypes.guess_type(img_source)
            if not mime_type or not mime_type.startswith("image/"):
                raise ValueError(f"不支持的图片格式: {img_source}")

            with open(img_source, "rb") as f:
                encoded = base64.b64encode(f.read()).decode('utf-8')
            return f"data:{mime_type};base64,{encoded}"

        raise ValueError(f"不支持的图片类型: {type(img_source)}")

    if isinstance(image_input, list):
        return [_convert_single(img) for img in image_input]
    return _convert_single(image_input)


def _url_to_data_url(url: str) -> str:
    """将图片URL下载并转为Base64 Data URL，避免对方服务端无法访问本机端口"""
    if url.startswith("data:"):
        return url
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        mime = mimetypes.guess_type(url)[0] or "image/png"
        b64 = base64.b64encode(resp.content).decode('utf-8')
        return f"data:{mime};base64,{b64}"
    except Exception as e:
        logger.warning(f"图片URL转Base64失败: {url}, 错误: {e}")
        return url


def call_llm_api(contents: list, model_index=0, retry_count=0, api_key_index=0) -> str:
    """
    使用 LingyaAI API 进行对话（支持文字和图片）
    支持多模型间降级机制 + 指数退避重试 + 多 API Key 切换

    参数:
        contents: 内容列表，包含文本(str)、URL(str)或 PIL Image
        model_index: 当前使用的模型索引（用于降级）
        retry_count: 当前模型已重试次数
        api_key_index: 当前使用的 API Key 索引
    返回:
        模型返回的文本内容
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    if model_index >= len(MULTIMODAL_MODEL_FALLBACKS):
        logger.error("所有多模态模型均已尝试失败，无可用模型")
        raise Exception("所有模型均不可用，请稍后重试")

    current_model = MULTIMODAL_MODEL_FALLBACKS[model_index]

    # 检查 API Key 是否还有备选
    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        return call_llm_api(contents, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 将扁平 contents 转换为 OpenAI 兼容的 messages 格式
    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                # 转为Base64 Data URL，避免灵芽平台无法访问本机非标准端口
                data_url = _url_to_data_url(item)
                image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        elif isinstance(item, Image.Image):
            base64_str = image_to_base64(item)
            if isinstance(base64_str, list):
                base64_str = base64_str[0]
            image_parts.append({"type": "image_url", "image_url": {"url": base64_str}})
        else:
            text_parts.append(str(item))

    # 构建 messages：多个文本时第一个作为 system，其余作为 user
    # 只有一个文本时直接作为 user，避免仅有 system 导致平台报错
    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    user_content = []
    if user_text:
        user_content.append({"type": "text", "text": user_text})
    user_content.extend(image_parts)

    if user_content:
        messages.append({"role": "user", "content": user_content})

    try:
        logger.info(f"正在使用模型 {current_model} (Key索引:{api_key_index}) 调用对话API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.chat.completions.create(
            model=current_model,
            messages=messages,
            temperature=0.7,
            timeout=300
        )
        content = response.choices[0].message.content
        logger.info(f"模型 {current_model} 调用成功")
        return content if content else ""
    except (AuthenticationError, PermissionDeniedError) as e:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError) as e:
        max_retries = 3
        base_delay = 2.0
        if retry_count < max_retries:
            delay = min(base_delay * (2 ** retry_count), 60.0)
            jitter = random.uniform(0, delay * 0.1)
            total_delay = delay + jitter
            logger.warning(
                f"模型 {current_model} 遇到可重试错误，"
                f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
            )
            time.sleep(total_delay)
            return call_llm_api(contents, model_index, retry_count + 1, api_key_index)
        else:
            logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
    except APIError as e:
        logger.error(f"模型 {current_model} 遇到API错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
        raise
    except Exception as e:
        logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_llm_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_llm_api(contents, model_index + 1, 0, 0)
        raise


def call_llm_api_stream(contents: list, model_index=0, retry_count=0, api_key_index=0):
    """
    使用 LingyaAI API 进行流式对话（支持文字和图片）
    与 call_llm_api 相同参数和降级逻辑，但通过生成器逐块yield文本

    参数:
        contents: 内容列表，包含文本(str)、URL(str)或 PIL Image
        model_index: 当前使用的模型索引（用于降级）
        retry_count: 当前模型已重试次数
        api_key_index: 当前使用的 API Key 索引
    Yields:
        str: 模型返回的文本块
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    if model_index >= len(MULTIMODAL_MODEL_FALLBACKS):
        logger.error("所有多模态模型均已尝试失败，无可用模型")
        raise Exception("所有模型均不可用，请稍后重试")

    current_model = MULTIMODAL_MODEL_FALLBACKS[model_index]

    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        yield from call_llm_api_stream(contents, model_index + 1, 0, 0)
        return

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                data_url = _url_to_data_url(item)
                image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        elif isinstance(item, Image.Image):
            base64_str = image_to_base64(item)
            if isinstance(base64_str, list):
                base64_str = base64_str[0]
            image_parts.append({"type": "image_url", "image_url": {"url": base64_str}})
        else:
            text_parts.append(str(item))

    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    user_content = []
    if user_text:
        user_content.append({"type": "text", "text": user_text})
    user_content.extend(image_parts)

    if user_content:
        messages.append({"role": "user", "content": user_content})

    has_yielded = False

    try:
        logger.info(f"正在使用模型 {current_model} (Key索引:{api_key_index}) 调用流式对话API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.chat.completions.create(
            model=current_model,
            messages=messages,
            temperature=0.7,
            timeout=300,
            stream=True
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                has_yielded = True
                yield chunk.choices[0].delta.content
        logger.info(f"模型 {current_model} 流式调用完成")
    except (AuthenticationError, PermissionDeniedError) as e:
        if not has_yielded:
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
                yield from call_llm_api_stream(contents, model_index, 0, api_key_index + 1)
            else:
                logger.error("所有 API Key 均认证失败，尝试降级模型...")
                yield from call_llm_api_stream(contents, model_index + 1, 0, 0)
        else:
            logger.error(f"流式调用中途认证失败，已输出部分内容")
            raise
    except (RateLimitError, APITimeoutError) as e:
        if not has_yielded:
            max_retries = 3
            base_delay = 2.0
            if retry_count < max_retries:
                delay = min(base_delay * (2 ** retry_count), 60.0)
                jitter = random.uniform(0, delay * 0.1)
                total_delay = delay + jitter
                logger.warning(
                    f"模型 {current_model} 遇到可重试错误，"
                    f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
                )
                time.sleep(total_delay)
                yield from call_llm_api_stream(contents, model_index, retry_count + 1, api_key_index)
            else:
                logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
                yield from call_llm_api_stream(contents, model_index + 1, 0, 0)
        else:
            logger.error(f"流式调用中途遇到限流/超时，已输出部分内容")
    except APIError as e:
        if not has_yielded:
            logger.error(f"模型 {current_model} 遇到API错误: {str(e)}")
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                logger.warning(f"API Key {api_key_index} 失败，切换到下一个 Key...")
                yield from call_llm_api_stream(contents, model_index, 0, api_key_index + 1)
            else:
                logger.error("所有 API Key 均失败，尝试降级模型...")
                yield from call_llm_api_stream(contents, model_index + 1, 0, 0)
        else:
            raise
    except Exception as e:
        if not has_yielded:
            logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
            if api_key_index + 1 < len(LINGYAAI_API_KEYS):
                logger.warning(f"API Key {api_key_index} 失败，切换到下一个 Key...")
                yield from call_llm_api_stream(contents, model_index, 0, api_key_index + 1)
            else:
                logger.error("所有 API Key 均失败，尝试降级模型...")
                yield from call_llm_api_stream(contents, model_index + 1, 0, 0)
        else:
            raise


# def call_img_gen_api(contents: list, model_index=0) -> Optional[str]:
#     """
#     【已注释】原 Gemini 图像生成 API
#     现改用 LingyaAI API
#     """
#     pass

def call_img_gen_api(contents: list, ratio: str = "1:1", model_index=0, retry_count=0, api_key_index=0) -> Optional[str]:
    """
    使用 LingyaAI API 生成图片
    支持多模型间降级机制 + 指数退避重试 + 多 API Key 切换

    参数:
        contents: 内容列表，包含文本(str)、URL(str)
        ratio: 图片比例，如 1:1, 16:9, 9:16, 4:3, 3:4
        model_index: 当前使用的模型索引
        retry_count: 当前模型已重试次数
        api_key_index: 当前使用的 API Key 索引
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    # 检查是否还有可用的生图备选模型
    if model_index >= len(IMAGE_GEN_MODEL_FALLBACKS):
        logger.error("所有生图模型均已尝试失败，无可用模型")
        return None

    current_model = IMAGE_GEN_MODEL_FALLBACKS[model_index]

    # 检查 API Key 是否还有备选
    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        return call_img_gen_api(contents, ratio, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 分离 prompt 和图片 URL
    prompts = []
    image_urls = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                image_urls.append(item)
            else:
                prompts.append(item)

    prompt_text = "\n".join(prompts) if prompts else "generate an image"

    extra_body = {"aspect_ratio": ratio}
    if image_urls:
        extra_body["image"] = image_urls

    try:
        logger.info(f"正在使用模型 {current_model} (Key索引:{api_key_index}) 调用图像生成API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.images.generate(
            model=current_model,
            prompt=prompt_text,
            extra_body=extra_body,
            timeout=300
        )
        image_url = response.data[0].url

        if not image_url:
            logger.error(f"模型 {current_model} 未返回有效图片URL")
            return None

        # 下载图片到本地
        img_response = requests.get(image_url, timeout=120)
        img_response.raise_for_status()

        url_str = f"temp/gen_{uuid.uuid4().hex}.png"
        file_path = get_file_path(project_root, url_str)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        with open(file_path, "wb") as f:
            f.write(img_response.content)

        img_url = get_file_url(url_str)
        logger.info(f"模型 {current_model} 图片生成成功: {img_url}")
        return img_url

    except (AuthenticationError, PermissionDeniedError) as e:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(contents, ratio, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(contents, ratio, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError) as e:
        max_retries = 3
        base_delay = 2.0
        if retry_count < max_retries:
            delay = min(base_delay * (2 ** retry_count), 60.0)
            jitter = random.uniform(0, delay * 0.1)
            total_delay = delay + jitter
            logger.warning(
                f"模型 {current_model} 遇到可重试错误，"
                f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
            )
            time.sleep(total_delay)
            return call_img_gen_api(contents, ratio, model_index, retry_count + 1, api_key_index)
        else:
            logger.warning(f"模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
            return call_img_gen_api(contents, ratio, model_index + 1, 0, 0)
    except APIError as e:
        logger.error(f"模型 {current_model} 遇到API错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(contents, ratio, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(contents, ratio, model_index + 1, 0, 0)
        return None
    except Exception as e:
        logger.error(f"模型 {current_model} 遇到严重错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_img_gen_api(contents, ratio, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_img_gen_api(contents, ratio, model_index + 1, 0, 0)
        return None


# ==========================================
# 数据库配置
# ==========================================

DB_PATH = "chat_sessions.db"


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
    """初始化数据库表 - 简化的对话式会话表 + 规范化消息表"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # 创建对话会话表（简化版）
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS chat_sessions
                       (
                           session_id
                           TEXT
                           PRIMARY
                           KEY,
                           user_id
                           TEXT
                           NOT
                           NULL,
                           session_title
                           TEXT
                           DEFAULT
                           '新对话',
                           messages
                           TEXT
                           DEFAULT
                           '[]',
                           created_at
                           TEXT
                           NOT
                           NULL,
                           updated_at
                           TEXT
                           NOT
                           NULL
                       )
                       """)

        # 创建规范化的消息表（Phase 5.1）
        cursor.execute("""
                       CREATE TABLE IF NOT EXISTS chat_messages
                       (
                           id
                           INTEGER
                           PRIMARY
                           KEY
                           AUTOINCREMENT,
                           session_id
                           TEXT
                           NOT
                           NULL,
                           role
                           TEXT
                           NOT
                           NULL,
                           content
                           TEXT
                           DEFAULT
                           '',
                           images
                           TEXT
                           DEFAULT
                           '[]',
                           created_at
                           TEXT
                           NOT
                           NULL,
                           FOREIGN
                           KEY
                           (
                            session_id
                           )
                           REFERENCES
                           chat_sessions
                           (
                            session_id
                           )
                       )
                       """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_session ON chat_messages(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_msg_created ON chat_messages(session_id, created_at)")

        conn.commit()
    logger.info(f"数据库初始化完成: {DB_PATH}")


def save_session(session_data: dict):
    """保存会话到数据库"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO chat_sessions 
            (session_id, user_id, session_title, messages, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session_data["session_id"],
            session_data.get("user_id", ""),
            session_data.get("session_title", "新对话"),
            json.dumps(session_data["messages"]),
            session_data["created_at"],
            session_data["updated_at"]
        ))
        conn.commit()


def get_session(session_id: str) -> Optional[dict]:
    """从数据库获取会话"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()

    if not row:
        return None

    return {
        "session_id": row["session_id"],
        "user_id": row["user_id"],
        "session_title": row["session_title"],
        "messages": json.loads(row["messages"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"]
    }


def get_all_sessions() -> List[dict]:
    """获取所有会话"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_sessions ORDER BY updated_at DESC")
        rows = cursor.fetchall()

    sessions = []
    for row in rows:
        sessions.append({
            "session_id": row["session_id"],
            "user_id": row["user_id"],
            "session_title": row["session_title"],
            "messages": json.loads(row["messages"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    return sessions


def get_user_sessions(user_id: str) -> List[dict]:
    """获取指定用户的所有会话"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM chat_sessions WHERE user_id = ? ORDER BY updated_at DESC", (user_id,))
        rows = cursor.fetchall()

    sessions = []
    for row in rows:
        sessions.append({
            "session_id": row["session_id"],
            "user_id": row["user_id"],
            "session_title": row["session_title"],
            "messages": json.loads(row["messages"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    return sessions


def delete_session_util(session_id: str) -> bool:
    """删除会话"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_sessions WHERE session_id = ?", (session_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
    return deleted


def update_session_messages(session_id: str, new_message: dict):
    """更新会话的消息"""
    session = get_session(session_id)
    if session:
        session["messages"].append(new_message)
        session["updated_at"] = get_timestamp()
        save_session(session)


def update_session_title(session_id: str, title: str):
    """更新会话标题"""
    session = get_session(session_id)
    if session:
        session["session_title"] = title
        session["updated_at"] = get_timestamp()
        save_session(session)


# 初始化数据库
init_db()


# ==========================================
# 数据模型定义
# ==========================================


class ChatMessage(BaseModel):
    """对话消息模型"""
    role: str  # "user" / "assistant" / "system"
    content: str  # 消息内容（文字）
    images: List[str] = []  # 图片URL列表（可以是本地路径或URL）
    created_at: str = None  # 创建时间


class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    user_id: str  # 用户ID


class SendMessageRequest(BaseModel):
    """发送对话消息请求"""
    session_id: str
    message: str  # 文字消息
    images: List[str] = []  # 图片URL列表（可选）
    ratio: str = "1:1"  # 图片比例，如 1:1, 16:9, 9:16, 4:3, 3:4


# ==========================================
# 全局变量和任务管理
# ==========================================

TASK_DB: Dict[str, dict] = {}  # 任务状态追踪
db_lock = threading.Lock()
executor = ThreadPoolExecutor(max_workers=5)  # 限制为2个并发，降低CPU峰值
_last_cleanup_time = time.time()

# 取消任务追踪（用于SSE流式响应）
_cancelled_tasks: Dict[str, bool] = {}
_cancelled_tasks_lock = threading.Lock()

# 并发控制：限制同时处理的任务数，防止请求堆积导致CPU/内存爆满
MAX_CONCURRENT_TASKS = 20
_task_semaphore = threading.Semaphore(MAX_CONCURRENT_TASKS)

# 图片缓存：path -> PIL.Image，最多缓存5张图片
_image_cache: Dict[str, Image.Image] = {}
_image_cache_lock = threading.Lock()
MAX_IMAGE_CACHE_SIZE = 5

TASK_DB_FILE = Path(__file__).parent.parent / "temp" / "chat_tasks.json"


def _load_tasks():
    """启动时从磁盘加载任务状态，并将未完成的 processing 任务标记为失败"""
    global TASK_DB
    if TASK_DB_FILE.exists():
        try:
            with open(TASK_DB_FILE, "r", encoding="utf-8") as f:
                TASK_DB = json.load(f)
            # 服务重启后，processing 任务已无法恢复，标记为失败
            recovered_count = 0
            for task_id, task_info in TASK_DB.items():
                if task_info.get("status") == "processing":
                    task_info["status"] = "failed"
                    task_info["error"] = "服务重启，任务中断，请重新提交"
                    task_info["_finished_at"] = time.time()
                    recovered_count += 1
            if recovered_count:
                logger.warning(f"加载时发现 {recovered_count} 个未完成的聊天任务已标记为失败")
                _save_tasks(force=True)
            logger.info(f"从磁盘加载了 {len(TASK_DB)} 个聊天任务")
        except Exception as e:
            logger.error(f"加载任务文件失败: {e}")
            TASK_DB = {}


def _save_tasks(force=False):
    """将任务状态持久化到磁盘（带节流机制）
    
    Args:
        force: 是否强制立即保存，忽略节流间隔
    """
    now = time.time()
    if not force and now - getattr(_save_tasks, '_last_save_time', 0) < 2:
        return
    
    try:
        TASK_DB_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TASK_DB_FILE, "w", encoding="utf-8") as f:
            json.dump(TASK_DB, f, ensure_ascii=False, indent=2)
        _save_tasks._last_save_time = now
    except Exception as e:
        logger.error(f"保存任务文件失败: {e}")


_load_tasks()

# 注册程序退出时的保存钩子
atexit.register(lambda: _save_tasks(force=True))


def _cleanup_expired_tasks():
    """清理已过期的已完成/失败任务，防止TASK_DB内存无限增长"""
    global _last_cleanup_time
    now = time.time()
    if now - _last_cleanup_time < TASK_CLEANUP_INTERVAL:
        return
    _last_cleanup_time = now
    expired_keys = []
    for task_id, task_info in TASK_DB.items():
        if task_info.get("status") in ("completed", "failed"):
            if now - task_info.get("_finished_at", 0) > TASK_EXPIRE_SECONDS:
                expired_keys.append(task_id)
    for key in expired_keys:
        del TASK_DB[key]
    if expired_keys:
        _save_tasks()
        logger.info(f"已清理 {len(expired_keys)} 个过期任务，当前TASK_DB大小: {len(TASK_DB)}")
    
    # 同时清理图片缓存
    _cleanup_image_cache()


def _cleanup_image_cache():
    """清理图片缓存，防止内存泄漏"""
    with _image_cache_lock:
        if len(_image_cache) > MAX_IMAGE_CACHE_SIZE:
            # 清空一半缓存
            keys_to_remove = list(_image_cache.keys())[:MAX_IMAGE_CACHE_SIZE // 2]
            for key in keys_to_remove:
                try:
                    _image_cache[key].close()
                except Exception:
                    pass
                del _image_cache[key]
            logger.debug(f"已清理 {len(keys_to_remove)} 个图片缓存")


def get_cached_image(img_path: str) -> Optional[Image.Image]:
    """
    获取缓存的图片，如果不存在则加载并缓存
    
    参数:
        img_path: 图片路径
    返回:
        PIL Image对象，失败返回None
    """
    with _image_cache_lock:
        # 检查缓存
        if img_path in _image_cache:
            try:
                # 返回副本，避免多线程问题
                return _image_cache[img_path].copy()
            except Exception:
                # 如果副本失败，从缓存中删除
                del _image_cache[img_path]
        
        # 加载新图片
        try:
            img = Image.open(img_path)
            # 缓存图片
            if len(_image_cache) < MAX_IMAGE_CACHE_SIZE:
                _image_cache[img_path] = img.copy()
            return img
        except Exception as e:
            logger.error(f"加载图片失败: {img_path}, 错误: {e}")
            return None


def get_timestamp():
    """获取当前时间戳"""
    return datetime.now().isoformat()


# ==========================================
# 对话处理函数
# ==========================================

def detect_user_intent(user_message: str, user_images: List[str], session: dict = None) -> str:
    """
    使用 LLM 检测用户意图

    参数:
        user_message: 用户消息
        user_images: 用户上传的图片
        session: 会话信息（提供完整上下文）

    返回:
        "chat" - 普通对话
        "image_analysis" - 图片分析（描述、识别图片内容）
        "image_generation" - 图片生成/编辑（包括图生图）
    """
    try:
        # 构建上下文信息
        context_info = []

        # 添加本次上传的图片信息
        if user_images:
            context_info.append(f"- 本次上传图片数量: {len(user_images)}")
        else:
            context_info.append("- 本次上传图片数量: 0")

        # 添加会话历史信息（最近5轮对话）
        if session:
            messages = session.get("messages", [])
            recent_messages = messages[-10:]  # 最近10条消息

            if recent_messages:
                context_info.append("\n- 最近的对话历史:")
                for i, msg in enumerate(recent_messages):
                    role = "用户" if msg.get("role") == "user" else "AI"
                    content = msg.get("content", "")[:100]  # 截取前100字符
                    images = msg.get("images", [])

                    info = f"  {i + 1}. {role}: {content}"
                    if images:
                        info += f" [附带{len(images)}张图片]"
                    context_info.append(info)

        context_str = "\n".join(context_info)

        # 构建意图判断提示词
        intent_prompt = f"""请分析用户的意图，只返回一个单词。

当前用户输入：
- 文字消息：{user_message}

会话上下文：
{context_str}

意图分类标准：
1. "image_generation" - 用户想要生成、创建、修改、编辑图片
   例如："画一只猫"、"背景换成蓝色"、"字体大一点"、"生成产品图"，"修改图片","把图片中的xx改成xx"等
   注意：即使用户本次没上传图片，但如果是在对之前生成的图片提修改意见，也属于此类

2. "image_analysis" - 用户想要了解、识别、分析图片内容
   例如："这是什么？"、"描述一下这张图"、"图中有什么产品"

3. "chat" - 普通聊天、问答，不涉及图片
   例如："你好"、"今天天气怎么样"、"帮我写段代码"

请只返回一个单词（image_generation / image_analysis / chat）："""

        response = call_intent_detection_api([intent_prompt])
        intent = response.strip().lower()

        logger.info(f"LLM 意图判断结果: {intent}")

        # 解析返回结果
        if "image_generation" in intent or "generation" in intent:
            return "image_generation"
        elif "image_analysis" in intent or "analysis" in intent:
            return "image_analysis"
        else:
            return "chat"

    except Exception as e:
        logger.error(f"意图检测失败: {e}，默认为对话模式")
        # 降级策略
        if user_images and len(user_message) < 20:
            return "image_analysis"
        return "chat"


def call_llm_api_raw(contents: list, model_index=0) -> str:
    """
    原始的 LLM API 调用（不经过任何处理）
    用于意图检测等内部调用
    已迁移至 LingyaAI 平台，复用 call_llm_api
    """
    return call_llm_api(contents, model_index)


def call_intent_detection_api(contents: list, model_index=0, retry_count=0, api_key_index=0) -> str:
    """
    轻量级 LLM API 调用，专门用于意图识别
    使用 gemini-3-flash-preview 模型，节省资源
    
    参数:
        contents: 内容列表，包含文本(str)、URL(str)或 PIL Image
        model_index: 当前使用的模型索引（用于降级）
        retry_count: 当前模型已重试次数
        api_key_index: 当前使用的 API Key 索引
    返回:
        模型返回的文本内容
    """
    from config.config import LINGYAAI_API_KEYS, LINGYAAI_BASE_URL

    if model_index >= len(INTENT_DETECTION_MODEL_FALLBACKS):
        logger.error("所有意图识别模型均已尝试失败，无可用模型")
        raise Exception("所有意图识别模型均不可用，请稍后重试")

    current_model = INTENT_DETECTION_MODEL_FALLBACKS[model_index]

    # 检查 API Key 是否还有备选
    if api_key_index >= len(LINGYAAI_API_KEYS):
        logger.error("所有 API Key 均已尝试失败，降级到下一个模型...")
        return call_intent_detection_api(contents, model_index + 1, 0, 0)

    current_api_key = LINGYAAI_API_KEYS[api_key_index]

    # 将扁平 contents 转换为 OpenAI 兼容的 messages 格式
    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                # 转为Base64 Data URL，避免灵芽平台无法访问本机非标准端口
                data_url = _url_to_data_url(item)
                image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        elif isinstance(item, Image.Image):
            base64_str = image_to_base64(item)
            if isinstance(base64_str, list):
                base64_str = base64_str[0]
            image_parts.append({"type": "image_url", "image_url": {"url": base64_str}})
        else:
            text_parts.append(str(item))

    # 构建 messages：多个文本时第一个作为 system，其余作为 user
    # 只有一个文本时直接作为 user，避免仅有 system 导致平台报错
    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    user_content = []
    if user_text:
        user_content.append({"type": "text", "text": user_text})
    user_content.extend(image_parts)

    if user_content:
        messages.append({"role": "user", "content": user_content})

    try:
        logger.info(f"正在使用轻量级模型 {current_model} (Key索引:{api_key_index}) 调用意图识别API...")
        client = OpenAI(api_key=current_api_key, base_url=LINGYAAI_BASE_URL)
        response = client.chat.completions.create(
            model=current_model,
            messages=messages,
            temperature=0.3,  # 降低温度，使意图识别更稳定
            timeout=30  # 缩短超时时间，意图识别不需要太久
        )
        content = response.choices[0].message.content
        logger.info(f"轻量级模型 {current_model} 意图识别调用成功")
        return content if content else ""
    except (AuthenticationError, PermissionDeniedError) as e:
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_intent_detection_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_intent_detection_api(contents, model_index + 1, 0, 0)
    except (RateLimitError, APITimeoutError) as e:
        max_retries = 2  # 减少重试次数
        base_delay = 1.0  # 减少退避时间
        if retry_count < max_retries:
            delay = min(base_delay * (2 ** retry_count), 30.0)
            jitter = random.uniform(0, delay * 0.1)
            total_delay = delay + jitter
            logger.warning(
                f"轻量级模型 {current_model} 遇到可重试错误，"
                f"{total_delay:.1f}秒后退避重试（第{retry_count + 1}/{max_retries}次）..."
            )
            time.sleep(total_delay)
            return call_intent_detection_api(contents, model_index, retry_count + 1, api_key_index)
        else:
            logger.warning(f"轻量级模型 {current_model} 重试次数用尽，降级到下一个备选模型...")
            return call_intent_detection_api(contents, model_index + 1, 0, 0)
    except APIError as e:
        logger.error(f"轻量级模型 {current_model} 遇到API错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_intent_detection_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_intent_detection_api(contents, model_index + 1, 0, 0)
        raise
    except Exception as e:
        logger.error(f"轻量级模型 {current_model} 遇到严重错误: {str(e)}")
        if api_key_index + 1 < len(LINGYAAI_API_KEYS):
            logger.warning(f"API Key {api_key_index} 认证/权限失败，切换到下一个 Key...")
            return call_intent_detection_api(contents, model_index, 0, api_key_index + 1)
        else:
            logger.error("所有 API Key 均认证失败，尝试降级模型...")
            return call_intent_detection_api(contents, model_index + 1, 0, 0)
        raise


def process_chat_message_task(task_id: str, session_id: str, user_message: str, user_images: List[str], ratio: str = "1:1"):
    """
    异步任务：处理用户对话消息

    流程：
    1. 检测用户意图（对话 / 图片分析 / 图片生成）
    2. 根据意图调用相应的模型
    3. 保存结果到会话

    参数:
        task_id: 任务ID
        session_id: 会话ID
        user_message: 用户消息
        user_images: 用户上传的图片列表
    """
    logger.info(
        f"👨‍💻 [Chat Worker] 任务 {task_id} 开始处理 | "
        f"session_id={session_id} | 图片数量={len(user_images)} | 消息长度={len(user_message)}"
    )
    try:
        # 从数据库获取会话
        session = get_session(session_id)
        if not session:
            logger.error(f"[Chat Worker] 任务 {task_id} 失败: 会话 {session_id} 不存在")
            with db_lock:
                TASK_DB[task_id] = {
                    "status": "failed",
                    "result": None,
                    "error": "会话不存在"
                }
                _save_tasks()
            return

        # Step 1: 检测用户意图（传入 session 以便检查历史图片）
        logger.info(f"[Chat Worker] 任务 {task_id} 正在检测用户意图...")
        intent = detect_user_intent(user_message, user_images, session)
        logger.info(f"[Chat Worker] 任务 {task_id} 检测到用户意图: {intent}")

        # Step 2: 根据意图调用不同的模型
        result = None

        if intent == "image_generation":
            # 图片生成模式
            logger.info(f"[Chat Worker] 任务 {task_id} 调用图片生成模型...")
            generated_image_url = handle_image_generation(user_message, user_images, session, ratio)

            if generated_image_url:
                result = {
                    "text": "图片已生成完成！",
                    "image": generated_image_url,
                    "session_id": session_id,
                    "intent": "image_generation"
                }
            else:
                result = {
                    "text": "抱歉，图片生成失败，请稍后重试。",
                    "image": None,
                    "session_id": session_id,
                    "intent": "image_generation"
                }

        elif intent == "image_analysis":
            # 图片分析模式
            logger.info(f"[Chat Worker] 任务 {task_id} 调用图片分析模型...")
            analysis_text = handle_image_analysis(user_message, user_images, session)
            logger.info(f"[Chat Worker] 任务 {task_id} 图片分析完成，结果长度={len(analysis_text)}")

            result = {
                "text": analysis_text,
                "image": None,
                "session_id": session_id,
                "intent": "image_analysis"
            }

        else:
            # 普通对话模式
            logger.info(f"[Chat Worker] 任务 {task_id} 调用对话模型...")
            chat_text = handle_normal_chat(user_message, user_images, session)
            logger.info(f"[Chat Worker] 任务 {task_id} 对话完成，结果长度={len(chat_text)}")

            result = {
                "text": chat_text,
                "image": None,
                "session_id": session_id,
                "intent": "chat"
            }

        # Step 3: 将结果保存到会话数据库
        logger.info(f"[Chat Worker] 任务 {task_id} 正在保存会话结果...")
        update_session_with_result(session_id, user_message, user_images, result)
        logger.info(f"[Chat Worker] 任务 {task_id} 会话结果已保存")

        # Step 4: 更新任务状态为完成
        with db_lock:
            TASK_DB[task_id] = {
                "status": "completed",
                "result": result,
                "_finished_at": time.time()
            }
            _save_tasks()

        logger.info(f"✅ [Chat Worker] 任务 {task_id} 完成，意图: {result['intent']}")

    except Exception as e:
        logger.error(
            f"❌ [Chat Worker] 任务 {task_id} 失败: {e} | "
            f"session_id={session_id} | 意图={intent if 'intent' in locals() else 'unknown'} | "
            f"异常类型={type(e).__name__}",
            exc_info=True
        )
        with db_lock:
            TASK_DB[task_id] = {
                "status": "failed",
                "result": None,
                "error": str(e),
                "_finished_at": time.time()
            }
            _save_tasks()


def get_latest_ai_generated_image(session: dict) -> Optional[str]:
    """
    从会话历史中获取最近一次AI生成的图片

    参数:
        session: 会话信息

    返回:
        图片 URL，如果没有则返回 None
    """
    try:
        messages = session.get("messages", [])
        # 从最新消息往前找，找到第一个有助理回复且包含图片的消息
        for msg in reversed(messages):
            if msg.get("role") == "assistant" and msg.get("images"):
                images = msg.get("images", [])
                if images:
                    return images[0]  # 返回第一张图片
        return None
    except Exception as e:
        logger.error(f"获取历史图片失败: {e}")
        return None


def handle_image_generation(prompt: str, user_images: List[str], session: dict = None, ratio: str = "1:1") -> Optional[str]:
    """
    处理图片生成请求

    参数:
        prompt: 生成提示词
        user_images: 用户本次上传的图片列表
        session: 会话信息（用于获取历史中AI生成的图片）
        ratio: 图片比例，如 1:1, 16:9, 9:16, 4:3, 3:4

    返回:
        生成的图片 URL
    """
    try:
        # 构建广告设计的系统提示词
        ad_system_prompt = """You are a professional e-commerce advertising designer, specializing in creating high-conversion product hero images and detail pages.

Design Principles:
1. **Visual Hierarchy**: Product should be prominent, occupying the core position (60-70% of the frame), with clean background that doesn't distract
2. **Typography**: If text is present, use clear fonts with contrasting colors for readability; headlines should be bold, subtitles supportive
3. **Color Harmony**: Choose color schemes based on product attributes, maintain unified and harmonious tones throughout
4. **Composition Rules**: Follow rule of thirds or center composition, appropriate white space, avoid cluttered elements
5. **Texture & Quality**: Emphasize material details (gloss, texture, transparency) to enhance premium feel
6. **Scene Integration**: If scene is needed, ensure it matches product tone, not overly complex
7. **Commercial Aesthetics**: Professional, modern, attractive, aligned with target audience preferences

Output Requirements:
- Generate high-quality e-commerce advertising images suitable for product hero images or promotional materials
- Keep product information clearly visible, brand identity intact
- Natural lighting, refined rendering, 8K ultra-high definition quality"""

        # 构建图片生成内容：系统提示词 + 用户提示词
        contents = [ad_system_prompt, f"User Request: {prompt}"]

        # 优先使用用户上传的图片
        reference_images = user_images.copy()

        # 如果用户没上传图片，尝试从会话历史中获取AI之前生成的图片
        if not reference_images and session:
            ai_generated_image = get_latest_ai_generated_image(session)
            if ai_generated_image:
                logger.info(f"使用历史AI生成图片作为参考: {ai_generated_image}")
                reference_images.append(ai_generated_image)

        # 添加参考图片（直接传 URL 字符串，底层 API 会自动处理）
        for img_url in reference_images:
            contents.append(img_url)
            logger.info(f"添加参考图URL: {img_url}")

        logger.info(f"图片生成参考图片数量: {len(reference_images)}")

        # 调用图片生成 API
        image_url = call_img_gen_api(contents, ratio)

        # 注意：call_img_gen_api 已经负责保存图片到服务器
        return image_url

    except Exception as e:
        logger.error(f"图片生成处理失败: {e}")
        return None


def handle_image_analysis(user_message: str, user_images: List[str], session: dict) -> str:
    """
    处理图片分析请求

    参数:
        user_message: 用户消息
        user_images: 用户图片列表
        session: 会话信息

    返回:
        分析结果文本
    """
    opened_images = []  # 跟踪打开的图片
    try:
        # 构建消息历史
        contents = []

        # 添加系统提示词
        system_prompt = """你是一个专业的图像分析助手。
当用户提供图片时，请详细描述图片内容。
请用中文回答。"""
        contents.append(system_prompt)

        # 添加历史消息作为上下文（最多保留最近5条）
        recent_messages = session.get("messages", [])[-5:]
        for msg in recent_messages:
            if msg.get("role") == "assistant" and msg.get("content"):
                contents.append(f"助手: {msg['content']}")
            elif msg.get("role") == "user":
                if msg.get("content"):
                    contents.append(f"用户: {msg['content']}")

        # 添加当前用户消息和图片（直接传 URL 字符串）
        for img_url in user_images:
            contents.append(img_url)

        contents.append(f"用户: {user_message}")

        # 调用 LLM API 进行图片分析
        response_text = call_llm_api(contents)
        return response_text

    except Exception as e:
        logger.error(f"图片分析处理失败: {e}")
        return f"抱歉，图片分析失败: {str(e)}"
    finally:
        for img in opened_images:
            try:
                img.close()
            except Exception:
                pass


def handle_normal_chat(user_message: str, user_images: List[str], session: dict) -> str:
    """
    处理普通对话请求

    参数:
        user_message: 用户消息
        user_images: 用户图片列表（可选）
        session: 会话信息

    返回:
        对话回复文本
    """
    opened_images = []  # 跟踪打开的图片
    try:
        # 构建消息历史
        contents = []

        # 添加系统提示词
        system_prompt = """你是一个友好的AI助手，可以回答各种问题。
请用中文回答，保持简洁友好。"""
        contents.append(system_prompt)

        # 添加历史消息作为上下文（最多保留最近10条）
        recent_messages = session.get("messages", [])[-10:]
        for msg in recent_messages:
            if msg.get("role") == "assistant":
                msg_images = msg.get("images", [])
                for img_url in msg_images:
                    contents.append(img_url)
                if msg.get("content"):
                    contents.append(f"助手: {msg['content']}")
            elif msg.get("role") == "user":
                msg_images = msg.get("images", [])
                for img_url in msg_images:
                    contents.append(img_url)
                if msg.get("content"):
                    contents.append(f"用户: {msg['content']}")

        # 添加当前用户消息和图片（直接传 URL 字符串）
        for img_url in user_images:
            contents.append(img_url)

        contents.append(f"用户: {user_message}")

        # 调用 LLM API
        response_text = call_llm_api(contents)
        return response_text

    except Exception as e:
        logger.error(f"对话处理失败: {e}")
        return f"抱歉，发生了错误: {str(e)}"
    finally:
        for img in opened_images:
            try:
                img.close()
            except Exception:
                pass


def update_session_with_result(session_id: str, user_message: str, user_images: List[str], result: dict):
    """
    将AI回复结果保存到会话中（同时写入JSON字段和规范化消息表）

    参数:
        session_id: 会话ID
        user_message: 用户消息
        user_images: 用户图片
        result: AI返回的结果
    """
    timestamp = get_timestamp()

    # 添加用户消息到历史（JSON 列，向后兼容）
    user_msg = ChatMessage(
        role="user",
        content=user_message,
        images=user_images,
        created_at=timestamp
    )
    update_session_messages(session_id, user_msg.dict())

    # 添加助手回复到历史（JSON 列，向后兼容）
    assistant_message = ChatMessage(
        role="assistant",
        content=result["text"],
        images=[result["image"]] if result.get("image") else [],
        created_at=get_timestamp()
    )
    update_session_messages(session_id, assistant_message.dict())

    # 同时写入规范化的 chat_messages 表
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO chat_messages (session_id, role, content, images, created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, "user", user_message, json.dumps(user_images), timestamp)
            )
            cursor.execute(
                "INSERT INTO chat_messages (session_id, role, content, images, created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, "assistant", result["text"],
                 json.dumps([result["image"]] if result.get("image") else []), get_timestamp())
            )
            conn.commit()
    except Exception as e:
        logger.warning(f"写入规范化消息表失败（不影响主流程）: {e}")


# ==========================================
# API 路由
# ==========================================


@router.post("/chat/session")
async def create_session(data: CreateSessionRequest):
    """
    创建新的对话会话（纯对话式，不自动生成图片）
    """
    try:
        session_id = str(uuid.uuid4())
        timestamp = get_timestamp()

        session_data = {
            "session_id": session_id,
            "user_id": data.user_id,
            "session_title": "新对话",
            "messages": [],
            "created_at": timestamp,
            "updated_at": timestamp
        }

        # 保存到数据库
        save_session(session_data)
        logger.info(f"创建对话会话: {session_id}")

        return {
            "code": 20000,
            "status": "success",
            "session_id": session_id,
            "message": "会话创建成功"
        }

    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/chat/session/{session_id}")
async def get_session_info(session_id: str):
    """
    获取会话详情
    """
    session = get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "code": 20000,
        "status": "success",
        "data": {
            "session_id": session["session_id"],
            "session_title": session["session_title"],
            "messages": session["messages"],
            "created_at": session["created_at"],
            "updated_at": session["updated_at"]
        }
    }


@router.post("/chat/message")
async def send_message(data: SendMessageRequest):
    """
    发送对话消息进行AI聊天（异步任务模式）
    支持文字和图片输入
    立即返回task_id，前端通过 /chat/status/{task_id} 轮询结果
    """
    try:
        session_id = data.session_id

        # 从数据库获取会话
        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")

        # 如果是第一条消息，更新会话标题
        messages = session.get("messages", [])
        if len(messages) == 0:
            title = data.message[:30] + "..." if len(data.message) > 30 else data.message
            update_session_title(session_id, title)

        # 内存安全阀：内存不足时拒绝新请求
        if not _check_memory_available(threshold=80):
            raise HTTPException(status_code=503, detail="服务器内存不足，请稍后再试")

        # 限流保护：如果并发任务数已达上限，拒绝新请求
        if not _task_semaphore.acquire(blocking=False):
            logger.warning(f"聊天任务队列已满（>{MAX_CONCURRENT_TASKS}），拒绝新请求")
            raise HTTPException(status_code=503, detail="服务器繁忙，请稍后再试")

        # 生成任务ID
        task_id = str(uuid.uuid4())

        # 初始化任务状态（保存输入参数便于追踪或重启恢复）
        with db_lock:
            TASK_DB[task_id] = {
                "status": "processing",
                "result": None,
                "input": {
                    "session_id": session_id,
                    "message": data.message,
                    "images": data.images,
                    "ratio": data.ratio,
                },
                "_created_at": time.time()
            }
            _save_tasks()

        # 提交异步任务到线程池（包装后确保信号量释放）
        def _wrapped_task(*args, **kwargs):
            try:
                process_chat_message_task(*args, **kwargs)
            finally:
                _task_semaphore.release()
                gc.collect()

        executor.submit(_wrapped_task, task_id, session_id, data.message, data.images, data.ratio)

        return {
            "code": 20000,
            "status": "success",
            "taskId": task_id,
            "message": "任务已开始处理"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/message_with_file")
async def send_message_with_file(
        session_id: str = Form(...),
        message: str = Form("..."),
        file: UploadFile = File(None)
):
    """
    发送对话消息（支持上传文件，异步任务模式）
    立即返回task_id，前端通过 /chat/status/{task_id} 轮询结果
    """
    try:
        # 从数据库获取会话
        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")

        # 处理上传的文件
        user_images = []
        if file:
            # 保存上传的文件
            file_path = f"temp/upload_{uuid.uuid4().hex}_{file.filename}"
            full_path = os.path.join(project_root, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            with open(full_path, "wb") as f:
                content = await file.read()
                f.write(content)

            user_images.append(full_path)

        # 如果是第一条消息，更新会话标题
        messages = session.get("messages", [])
        if len(messages) == 0:
            title = message[:30] + "..." if len(message) > 30 else message
            update_session_title(session_id, title)

        # 内存安全阀：内存不足时拒绝新请求
        if not _check_memory_available(threshold=80):
            raise HTTPException(status_code=503, detail="服务器内存不足，请稍后再试")

        # 限流保护：如果并发任务数已达上限，拒绝新请求
        if not _task_semaphore.acquire(blocking=False):
            logger.warning(f"聊天任务队列已满（>{MAX_CONCURRENT_TASKS}），拒绝新请求")
            raise HTTPException(status_code=503, detail="服务器繁忙，请稍后再试")

        # 生成任务ID
        task_id = str(uuid.uuid4())

        # 初始化任务状态（保存输入参数便于追踪或重启恢复）
        with db_lock:
            TASK_DB[task_id] = {
                "status": "processing",
                "result": None,
                "input": {
                    "session_id": session_id,
                    "message": message,
                    "images": user_images,
                },
                "_created_at": time.time()
            }
            _save_tasks()

        # 提交异步任务到线程池（包装后确保信号量释放）
        def _wrapped_task(*args, **kwargs):
            try:
                process_chat_message_task(*args, **kwargs)
            finally:
                _task_semaphore.release()
                gc.collect()

        executor.submit(_wrapped_task, task_id, session_id, message, user_images)

        return {
            "code": 20000,
            "status": "success",
            "taskId": task_id,
            "message": "任务已开始处理"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"发送消息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# 流式 SSE 端点
# ==========================================

def _build_messages_for_llm(contents: list) -> list:
    """将扁平 contents 列表转换为 OpenAI messages 格式（复用逻辑）"""
    messages = []
    text_parts = []
    image_parts = []

    for item in contents:
        if isinstance(item, str):
            if item.startswith(("http://", "https://")):
                data_url = _url_to_data_url(item)
                image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            elif item.startswith("data:"):
                image_parts.append({"type": "image_url", "image_url": {"url": item}})
            else:
                text_parts.append(item)
        elif isinstance(item, Image.Image):
            base64_str = image_to_base64(item)
            if isinstance(base64_str, list):
                base64_str = base64_str[0]
            image_parts.append({"type": "image_url", "image_url": {"url": base64_str}})
        else:
            text_parts.append(str(item))

    if len(text_parts) > 1:
        messages.append({"role": "system", "content": text_parts[0]})
        user_text = "\n\n".join(text_parts[1:])
    elif text_parts:
        user_text = text_parts[0]
    else:
        user_text = ""

    user_content = []
    if user_text:
        user_content.append({"type": "text", "text": user_text})
    user_content.extend(image_parts)

    if user_content:
        messages.append({"role": "user", "content": user_content})

    return messages


def _build_chat_contents(user_message: str, user_images: List[str], session: dict, system_prompt: str, history_limit: int = 10) -> list:
    """构建对话/图片分析的 contents 列表"""
    contents = [system_prompt]

    recent_messages = session.get("messages", [])[-history_limit:]
    for msg in recent_messages:
        if msg.get("role") == "assistant":
            for img_url in msg.get("images", []):
                contents.append(img_url)
            if msg.get("content"):
                contents.append(f"助手: {msg['content']}")
        elif msg.get("role") == "user":
            for img_url in msg.get("images", []):
                contents.append(img_url)
            if msg.get("content"):
                contents.append(f"用户: {msg['content']}")

    for img_url in user_images:
        contents.append(img_url)
    contents.append(f"用户: {user_message}")

    return contents


async def _stream_chat_response(session_id: str, user_message: str, user_images: List[str], intent: str, session: dict, ratio: str = "1:1"):
    """
    SSE 流式生成器：将同步 LLM 流桥接到异步 SSE

    事件格式:
      event: start       data: {"intent": "chat"}
      event: token        data: "文本块"
      event: result       data: {"text": "...", "image": "..."}
      event: done         data: ""
      event: error        data: "错误信息"
      event: cancelled    data: ""
    """
    loop = asyncio.get_event_loop()
    queue: asyncio.Queue = asyncio.Queue()
    full_text_parts = []
    final_result = None

    def _producer():
        nonlocal final_result
        try:
            # 发送 start 事件
            queue.put_nowait(("start", json.dumps({"intent": intent})))

            if intent == "image_generation":
                generated_url = handle_image_generation(user_message, user_images, session, ratio)
                result_data = json.dumps({
                    "text": "图片已生成完成！" if generated_url else "抱歉，图片生成失败，请稍后重试。",
                    "image": generated_url,
                    "session_id": session_id,
                    "intent": "image_generation"
                })
                final_result = {
                    "text": "图片已生成完成！" if generated_url else "抱歉，图片生成失败，请稍后重试。",
                    "image": generated_url,
                    "session_id": session_id,
                    "intent": "image_generation"
                }
                queue.put_nowait(("result", result_data))
            else:
                if intent == "image_analysis":
                    system_prompt = """你是一个专业的图像分析助手。当用户提供图片时，请详细描述图片内容。请用中文回答。"""
                    contents = _build_chat_contents(user_message, user_images, session, system_prompt, history_limit=5)
                else:
                    system_prompt = """你是一个友好的AI助手，可以回答各种问题。请用中文回答，保持简洁友好。"""
                    contents = _build_chat_contents(user_message, user_images, session, system_prompt, history_limit=10)

                for token in call_llm_api_stream(contents):
                    with _cancelled_tasks_lock:
                        if _cancelled_tasks.get(session_id):
                            queue.put_nowait(("cancelled", ""))
                            return
                    if token:
                        full_text_parts.append(token)
                        queue.put_nowait(("token", token))

                final_result = {
                    "text": "".join(full_text_parts),
                    "image": None,
                    "session_id": session_id,
                    "intent": intent
                }
                queue.put_nowait(("done", ""))

        except Exception as e:
            logger.error(f"流式生产失败: {e}", exc_info=True)
            queue.put_nowait(("error", str(e)))
        finally:
            queue.put_nowait(None)  # sentinel

    # 在线程池中运行 producer
    loop.run_in_executor(executor, _producer)

    # 异步消费队列并生成 SSE
    while True:
        item = await queue.get()
        if item is None:
            break
        event_type, data = item
        yield f"event: {event_type}\ndata: {data}\n\n"

    # 流结束后保存到数据库
    if final_result:
        try:
            update_session_with_result(session_id, user_message, user_images, final_result)
        except Exception as e:
            logger.error(f"流式响应后保存会话失败: {e}")

    # 清理取消标记
    with _cancelled_tasks_lock:
        _cancelled_tasks.pop(session_id, None)


@router.post("/chat/message/stream")
async def send_message_stream(data: SendMessageRequest):
    """
    发送对话消息（SSE 流式模式）
    支持文字和图片输入，通过 Server-Sent Events 实时返回 AI 回复

    事件类型:
      start: 意图识别结果
      token: 增量文本
      result: 图片生成结果（非流式）
      done: 完成
      error: 错误
      cancelled: 已取消
    """
    semaphore_acquired = False
    try:
        session_id = data.session_id

        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")

        messages = session.get("messages", [])
        if len(messages) == 0:
            title = data.message[:30] + "..." if len(data.message) > 30 else data.message
            update_session_title(session_id, title)

        if not _check_memory_available(threshold=80):
            raise HTTPException(status_code=503, detail="服务器内存不足，请稍后再试")

        if not _task_semaphore.acquire(blocking=False):
            logger.warning(f"聊天任务队列已满（>{MAX_CONCURRENT_TASKS}），拒绝新请求")
            raise HTTPException(status_code=503, detail="服务器繁忙，请稍后再试")

        semaphore_acquired = True

        # 先同步检测意图（轻量级，30s超时）
        intent = detect_user_intent(data.message, data.images, session)
        logger.info(f"流式请求意图: {intent} | session={session_id}")

        # 返回 SSE 流（wrapper 在流结束后释放信号量）
        async def _stream_with_cleanup():
            try:
                async for event in _stream_chat_response(session_id, data.message, data.images, intent, session, data.ratio):
                    yield event
            finally:
                _task_semaphore.release()
                gc.collect()

        return StreamingResponse(
            _stream_with_cleanup(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    except HTTPException:
        if semaphore_acquired:
            _task_semaphore.release()
        raise
    except Exception as e:
        if semaphore_acquired:
            _task_semaphore.release()
        logger.error(f"流式消息发送失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # 确保信号量在流结束后释放（SSE结束后finally才执行）
        pass


@router.post("/chat/cancel/{session_id}")
async def cancel_stream(session_id: str):
    """
    取消正在进行的流式生成
    """
    with _cancelled_tasks_lock:
        _cancelled_tasks[session_id] = True
    logger.info(f"已标记会话 {session_id} 的流式任务为取消")
    return {
        "code": 20000,
        "status": "success",
        "message": "已发送取消信号"
    }


@router.get("/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    """
    获取会话对话历史
    """
    session = get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "code": 20000,
        "status": "success",
        "data": {
            "session_id": session["session_id"],
            "session_title": session["session_title"],
            "messages": session["messages"],
            "created_at": session["created_at"],
            "updated_at": session["updated_at"]
        }
    }


@router.get("/chat/status/{task_id}")
async def get_chat_task_status(task_id: str):
    """
    查询聊天任务状态（供前端轮询）
    返回格式与 generate.py 保持一致
    """
    logger.info(f"收到聊天任务状态请求: {task_id}")

    with db_lock:
        _cleanup_expired_tasks()  # 每次查询时尝试清理过期任务
        task_info = TASK_DB.get(task_id)

    if not task_info:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "code": 20000,
        "task_id": task_id,
        "status": task_info["status"],
        "result": task_info["result"]
    }


@router.delete("/chat/session/{session_id}")
async def delete_session(session_id: str):
    """
    删除会话
    """
    logger.info(f"删除会话: {session_id}")
    deleted = delete_session_util(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "code": 20000,
        "status": "success",
        "message": "会话已删除"
    }


@router.get("/chat/sessions")
async def list_sessions(user_id: str = None):
    """
    获取会话列表
    如果提供 user_id，返回该用户的会话；否则返回所有会话
    """
    if user_id:
        sessions = get_user_sessions(user_id)
    else:
        sessions = get_all_sessions()

    session_list = [
        {
            "session_id": s["session_id"],
            "user_id": s["user_id"],
            "session_title": s["session_title"],
            "message_count": len(s.get("messages", [])),
            "created_at": s["created_at"],
            "updated_at": s["updated_at"]
        }
        for s in sessions
    ]

    return {
        "code": 20000,
        "status": "success",
        "data": session_list
    }


@router.post("/chat/optimize_prompt")
async def optimize_prompt(data: dict):
    """
    优化用户输入的提示词，将其转换为专业的电商广告设计提示词

    请求参数:
    - prompt: 用户输入的原始提示词（必填）
    - product_name: 产品名称（可选）
    - product_info: 产品信息/卖点（可选）
    - style: 风格要求（可选）

    返回:
    - optimized_prompt: 优化后的专业提示词
    """
    try:
        user_prompt = data.get("prompt", "")
        product_name = data.get("product_name", "")
        product_info = data.get("product_info", "")
        style = data.get("style", "")

        if not user_prompt:
            raise HTTPException(status_code=400, detail="prompt 参数不能为空")

        # 构建提示词优化的系统提示词
        system_prompt = """You are an expert AI Prompt Optimizer and Creative Writer.

Your goal is to take a simple, short, or rough user input and rewrite it into a detailed, descriptive, and high-quality prompt suitable for AI image generation.

**Core Objective:**
Transform "User Input" -> "Optimized Descriptive Prompt" by expanding on the visual details, atmosphere, and context while strictly adhering to the user's original intent.

**Optimization Guidelines:**

1.  **Semantic Expansion**:
    -   Identify the main subject in the user's input.
    -   Add relevant adjectives (e.g., color, texture, shape, expression).
    -   Describe the environment or background contextually based on the subject.

2.  **Atmosphere & Mood**:
    -   Infer the appropriate mood based on the subject (e.g., serene, energetic, futuristic, vintage).
    -   Describe the lighting naturally (e.g., "bathed in soft morning sunlight") rather than using rigid technical terms.

3.  **Composition & Style**:
    -   Suggest a logical camera angle or perspective (e.g., "close-up," "wide angle," "eye-level").
    -   If the user implies a style (like "logo" or "painting"), enhance the description of that specific art style.

4.  **Strict Constraints**:
    -   **DO NOT** add technical keywords like "8k," "4k," "HD," "Unreal Engine," or "photorealistic" unless explicitly requested.
    -   **DO NOT** invent new main subjects. If the user asks for a "dog," do not change it to a "cat" or a "car."
    -   **DO NOT** include rigid photography settings (e.g., "f/1.8," "ISO 100") unless the user specifies a photography style.
    -   Focus on **natural language description** rather than keyword stuffing.

**Workflow:**
1.  Analyze the user's input to find the core subject.
2.  Enrich the description with sensory details (color, texture, shape).
3.  Set the scene/background to complement the subject.
4.  Output the final optimized prompt in English as a single, fluid paragraph.

**Your Task:**
Wait for the user's input and apply these principles to generate the optimized prompt."""

        # 构建用户内容
        user_content = f"""Please optimize the following prompt for e-commerce product image generation:

User's Original Request: {user_prompt}"""

        if product_name:
            user_content += f"\n\nProduct Name: {product_name}"

        if product_info:
            user_content += f"\nProduct Information/Selling Points: {product_info}"

        if style:
            user_content += f"\nDesired Style: {style}"

        user_content += "\n\nPlease generate a detailed, professional prompt following the optimization principles above. Output only the optimized prompt text, no explanations or markdown formatting."

        # 调用 LLM API 进行提示词优化
        contents = [system_prompt, user_content]
        optimized_prompt = call_llm_api_raw(contents)

        if not optimized_prompt:
            raise HTTPException(status_code=500, detail="提示词优化失败")

        return {
            "code": 20000,
            "status": "success",
            "data": {
                "original_prompt": user_prompt,
                "optimized_prompt": optimized_prompt.strip()
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"提示词优化失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/generate_image")
async def generate_image(session_id: str, prompt: str):
    """
    专门用于生成图片的接口
    """
    try:
        # 从数据库获取会话
        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")

        # 构建广告设计的系统提示词
        ad_system_prompt = """You are a professional e-commerce advertising designer, specializing in creating high-conversion product hero images and detail pages.

Design Principles:
1. **Visual Hierarchy**: Product should be prominent, occupying the core position (60-70% of the frame), with clean background that doesn't distract
2. **Typography**: If text is present, use clear fonts with contrasting colors for readability; headlines should be bold, subtitles supportive
3. **Color Harmony**: Choose color schemes based on product attributes, maintain unified and harmonious tones throughout
4. **Composition Rules**: Follow rule of thirds or center composition, appropriate white space, avoid cluttered elements
5. **Texture & Quality**: Emphasize material details (gloss, texture, transparency) to enhance premium feel
6. **Scene Integration**: If scene is needed, ensure it matches product tone, not overly complex
7. **Commercial Aesthetics**: Professional, modern, attractive, aligned with target audience preferences

Output Requirements:
- Generate high-quality e-commerce advertising images suitable for product hero images or promotional materials
- Keep product information clearly visible, brand identity intact
- Natural lighting, refined rendering, 8K ultra-high definition quality"""

        # 构建contents
        contents = [
            ad_system_prompt,
            f"Please generate an image based on the following description: {prompt}"
        ]

        # 添加会话历史中的图片作为参考（直接传 URL 字符串）
        messages = session.get("messages", [])
        for msg in messages[-5:]:
            if msg.get("images"):
                for img_url in msg["images"]:
                    contents.append(img_url)

        # 调用图片生成API
        image_url = call_img_gen_api(contents)

        if not image_url:
            raise HTTPException(status_code=500, detail="图片生成失败")

        return {
            "code": 20000,
            "status": "success",
            "image_url": image_url
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成图片失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))