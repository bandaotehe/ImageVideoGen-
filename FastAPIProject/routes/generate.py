import atexit
import gc
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import uuid
import requests
from fastapi import HTTPException, UploadFile, Depends
from typing import Dict, List, Optional
import logging
from fastapi import APIRouter
from pydantic import BaseModel
from pathlib import Path
from middleware.permission import get_current_user
from routes.generate_work_stream import *
from config.config import parse_url_to_local_path


def _check_memory_available(threshold=80):
    """检查内存是否充足，超过阈值则返回False"""
    try:
        import psutil
        mem = psutil.virtual_memory()
        if mem.percent > threshold:
            logging.getLogger(__name__).warning(
                f"内存使用率过高: {mem.percent}%（阈值{threshold}%），拒绝新任务"
            )
            return False
    except ImportError:
        pass
    return True


# --- 1. 路由与基础配置 ---
router = APIRouter(dependencies=[Depends(get_current_user)])
# 注意：不要在这里调用 logging.basicConfig，
# 全局日志配置已在 main.py 中完成
logger = logging.getLogger(__name__)

# ==========================================
# 任务过期清理配置
# ==========================================
TASK_EXPIRE_SECONDS = 180  # 已完成/失败的任务保留3分钟后自动清理（低内存优化）
TASK_CLEANUP_INTERVAL = 60  # 每1分钟执行一次清理（低内存优化）


# --- 2. 数据模型定义 (保持与旧接口兼容) ---
class ImageGenerationRequest(BaseModel):
    product_imgs: List[str] = []  # 产品图 URL 或 Base64
    ref_imgs: List[str] = []  # 参考图 URL 或 Base64
    product_name: str  # 产品名称
    product_info: str = ""  # 产品信息
    style: str = ""  # 风格
    language: str = "中文"  # 语言
    is_detail: bool = False  # 是否生成详情图
    type: int = 1  # 1:生成主图 2:生成详情图 3:抠图
    details_number: int = 1  # 详情图数量
    number: int = 1  # 生成数量
    target_audience: str = ""  # 目标人群
    details_imgs: List[str] = []  # 详情图列表


class TaskResponse(BaseModel):
    task_id: str
    status: str
    result: str = None
    message: str = None


TASK_DB: Dict[str, dict] = {}
db_lock = threading.Lock()
executor = ThreadPoolExecutor(max_workers=2)  # 限制为2个并发，降低CPU峰值
_last_cleanup_time = time.time()

# 并发控制：限制同时处理的任务数，防止请求堆积导致CPU/内存爆满
MAX_CONCURRENT_TASKS = 2
_task_semaphore = threading.Semaphore(MAX_CONCURRENT_TASKS)

TASK_DB_FILE = Path(__file__).parent.parent / "temp" / "generate_tasks.json"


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
                logger.warning(f"加载时发现 {recovered_count} 个未完成的生成任务已标记为失败")
                _save_tasks(force=True)
            logger.info(f"从磁盘加载了 {len(TASK_DB)} 个生成任务")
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


def generate_image_work(task_id: str, workflow_input):
    """
    队列工作函数：接收 WorkflowInput 对象并执行
    """
    logger.info(
        f"👨‍🍳 [Gen Worker] 任务 {task_id} 开始处理 | "
        f"产品={workflow_input.product_name} | 类型={workflow_input.type} | "
        f"产品图数={len(workflow_input.product_imgs)} | 参考图数={len(workflow_input.ref_imgs)}"
    )
    try:
        # 1. 初始化工作流
        logger.info(f"[Gen Worker] 任务 {task_id} 初始化工作流...")
        workflow = Workflow(input_data=workflow_input)

        # 2. 执行工作流
        logger.info(f"[Gen Worker] 任务 {task_id} 执行工作流...")
        result = workflow.run()
        result_data = result
        logger.info(
            f"[Gen Worker] 任务 {task_id} 工作流执行完成，结果数={len(result_data) if isinstance(result_data, list) else 1}")

        # 4. 更新状态为完成
        with db_lock:
            TASK_DB[task_id] = {
                "status": "completed",
                "result": result_data,
                "error": None,
                "error_type": None,
                "_finished_at": time.time()
            }
            _save_tasks()
        logger.info(f"✅ [Gen Worker] 任务 {task_id} 完成")

    except Exception as e:
        error_msg = str(e)
        error_type = type(e).__name__
        logger.error(
            f"❌ [Gen Worker] 任务 {task_id} 失败: {error_msg} | 异常类型={error_type}",
            exc_info=True
        )
        with db_lock:
            TASK_DB[task_id] = {
                "status": "failed",
                "result": None,
                "error": error_msg,
                "error_type": error_type,
                "_finished_at": time.time()
            }
            _save_tasks()


@router.post("/generate/image")
async def generate_image(data: ImageGenerationRequest):
    """
    API 接口：接收请求，映射数据，提交到线程池
    """
    try:
        logger.info(f"收到生成请求: {data.product_name}")

        # --- 解析网络路径为本地的相对路径 ---
        def parse_paths(paths: List[str]) -> List[str]:
            """解析网络路径列表，转换为本地路径"""
            print("解析路径列表:", paths)
            if not paths:
                return paths
            return [parse_url_to_local_path(p) for p in paths]

        # --- 构建 WorkflowInput 对象 ---
        input_data = WorkflowInput(
            product_imgs=data.product_imgs,
            ref_imgs=data.ref_imgs,
            product_name=data.product_name,
            product_info=data.product_info,
            style=data.style,
            language=data.language,
            is_detail=data.is_detail,
            type=data.type,
            details_number=data.details_number,
            number=data.number,
            target_audience=data.target_audience,
            details_imgs=data.details_imgs
        )

        # 内存安全阀：内存不足时拒绝新请求
        if not _check_memory_available(threshold=80):
            raise HTTPException(status_code=503, detail="服务器内存不足，请稍后再试")

        # 限流保护：如果并发任务数已达上限，拒绝新请求
        if not _task_semaphore.acquire(blocking=False):
            logger.warning(f"生成任务队列已满（>{MAX_CONCURRENT_TASKS}），拒绝新请求")
            raise HTTPException(status_code=503, detail="服务器繁忙，请稍后再试")

        task_id = str(uuid.uuid4())

        # 保存任务输入参数，便于后续追踪或重启恢复
        task_input = {
            "product_imgs": input_data.product_imgs,
            "ref_imgs": input_data.ref_imgs,
            "product_name": input_data.product_name,
            "product_info": input_data.product_info,
            "style": input_data.style,
            "language": input_data.language,
            "is_detail": input_data.is_detail,
            "type": input_data.type,
            "details_number": input_data.details_number,
            "number": input_data.number,
            "target_audience": input_data.target_audience,
            "details_imgs": input_data.details_imgs,
        }

        with db_lock:
            TASK_DB[task_id] = {
                "status": "processing",
                "result": None,
                "input": task_input,
                "_created_at": time.time()
            }
            _save_tasks()

        # 提交异步任务到线程池（包装后确保信号量释放）
        def _wrapped_task(*args, **kwargs):
            try:
                generate_image_work(*args, **kwargs)
            finally:
                _task_semaphore.release()
                gc.collect()

        executor.submit(_wrapped_task, task_id, input_data)

        return {
            "code": 20000,
            "status": "success",
            "taskId": task_id,
            "message": "任务已开始处理"
        }

    except Exception as e:
        logger.error(f"Error generating image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Server internal error: {str(e)}")


@router.get("/status/{task_id}")
async def get_status(task_id: str):
    logger.info(f"收到状态请求")
    with db_lock:
        _cleanup_expired_tasks()  # 每次查询时尝试清理过期任务
        task_info = TASK_DB.get(task_id)
    if not task_info:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 构建统一的响应格式
    response = {
        "code": 20000,
        "task_id": task_id,
        "status": task_info["status"],
        "result": task_info.get("result")
    }

    # 如果任务失败，添加详细错误信息
    if task_info["status"] == "failed":
        error_msg = task_info.get("error", "未知错误")
        error_type = task_info.get("error_type", "UnknownError")
        response["error"] = error_msg
        response["error_type"] = error_type
        response["message"] = f"任务执行失败: {error_msg}"
    elif task_info["status"] == "completed":
        response["message"] = "任务执行成功"
    else:
        response["message"] = "任务处理中"

    return response





















