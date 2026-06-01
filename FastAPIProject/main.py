import asyncio
import gc
import logging
import logging.handlers
import sys
import threading
import time
import traceback
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from routes import generate
from routes import user
from routes import chat
from routes import upload
from routes import tikhub
from routes import video


# ==========================================
# 全局日志配置（必须在所有模块使用日志之前配置）
# ==========================================
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | "
    "PID:%(process)d | TID:%(thread)d | "
    "%(filename)s:%(lineno)d | %(funcName)s | %(message)s"
)

def setup_logging():
    """配置全局日志：控制台 + 文件轮转 + 错误分离"""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # 清除已有的 handler，避免重复
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(console_handler)

    # 主日志文件（按大小轮转，10MB一个文件，保留30个备份）
    app_log_path = LOG_DIR / "app.log"
    file_handler = logging.handlers.RotatingFileHandler(
        app_log_path, maxBytes=10 * 1024 * 1024, backupCount=30, encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(file_handler)

    # 错误日志文件（只记录 WARNING 及以上）
    error_log_path = LOG_DIR / "error.log"
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_path, maxBytes=10 * 1024 * 1024, backupCount=30, encoding="utf-8"
    )
    error_handler.setLevel(logging.WARNING)
    error_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(error_handler)

    # 请求访问日志
    access_log_path = LOG_DIR / "access.log"
    access_handler = logging.handlers.RotatingFileHandler(
        access_log_path, maxBytes=10 * 1024 * 1024, backupCount=10, encoding="utf-8"
    )
    access_handler.setLevel(logging.INFO)
    access_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    # 用独立的 logger 名字方便过滤
    access_logger = logging.getLogger("access")
    access_logger.setLevel(logging.INFO)
    access_logger.addHandler(access_handler)

    return root_logger


setup_logging()
logger = logging.getLogger(__name__)

# ==========================================
# 未捕获异常处理器（记录导致崩溃的异常）
# ==========================================
def handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    """捕获所有未处理的异常并写入日志"""
    if issubclass(exc_type, KeyboardInterrupt):
        # 保留 Ctrl+C 的默认行为
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    logger.critical(
        "未捕获的异常导致进程崩溃:\n%s",
        "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
        extra={"exc_info": False}  # 避免重复堆栈
    )

sys.excepthook = handle_uncaught_exception


def handle_thread_exception(args):
    """捕获线程中未处理的异常"""
    logger.critical(
        "线程中未捕获的异常 [线程:%s]:\n%s",
        args.thread.name if args.thread else "Unknown",
        "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
    )

threading.excepthook = handle_thread_exception

# ==========================================
# 系统资源监控
# ==========================================
async def system_monitor_loop():
    """后台协程：定期记录系统资源使用情况"""
    try:
        import psutil
    except ImportError:
        logger.warning("未安装 psutil，系统资源监控功能受限。建议执行: pip install psutil")
        psutil = None

    while True:
        try:
            await asyncio.sleep(2*60)  # 每 120 秒（2分钟）记录一次（低内存优化）

            # 主动触发任务清理（不再依赖前端请求）
            if hasattr(chat, "_cleanup_expired_tasks"):
                chat._cleanup_expired_tasks()
            if hasattr(generate, "_cleanup_expired_tasks"):
                generate._cleanup_expired_tasks()
            if hasattr(tikhub, "_cleanup_expired_tasks"):
                await tikhub._cleanup_expired_tasks()
            if hasattr(video, "_cleanup_expired_tasks"):
                video._cleanup_expired_tasks()

            # 内存
            mem_info = "未知"
            if psutil:
                mem = psutil.virtual_memory()
                mem_info = f"总:{mem.total//(1024*1024)}MB 已用:{mem.used//(1024*1024)}MB ({mem.percent}%)"

            # CPU - 使用 interval=1 获取准确的1秒平均值，避免阻塞
            cpu_info = "未知"
            if psutil:
                cpu_info = f"{psutil.cpu_percent(interval=1)}%"

            # 线程
            thread_count = threading.active_count()

            # 任务状态
            chat_task_count = len(chat.TASK_DB) if hasattr(chat, "TASK_DB") else 0
            gen_task_count = len(generate.TASK_DB) if hasattr(generate, "TASK_DB") else 0
            tikhub_task_count = len(tikhub.TASK_DB) if hasattr(tikhub, "TASK_DB") else 0
            video_task_count = len(video.TASK_DB) if hasattr(video, "TASK_DB") else 0

            logger.info(
                "[系统监控] 内存:%s | CPU:%s | 活跃线程:%d | "
                "Chat任务:%d | Gen任务:%d | TikHub任务:%d | Video任务:%d",
                mem_info, cpu_info, thread_count, chat_task_count, gen_task_count, tikhub_task_count, video_task_count
            )

            # 内存紧急回收：当内存使用率超过85%时，主动清理释放内存
            if psutil and mem.percent > 85:
                logger.warning(
                    f"[内存紧急回收] 内存使用率 {mem.percent}%，触发紧急清理"
                )
                # 强制清理所有已完成/失败的任务（无视过期时间）
                for task_db, db_lock_ref, name in [
                    (chat.TASK_DB, chat.db_lock, "Chat"),
                    (generate.TASK_DB, generate.db_lock, "Generate"),
                    (video.TASK_DB, video.db_lock, "Video"),
                ]:
                    with db_lock_ref:
                        keys_to_del = [
                            k for k, v in task_db.items()
                            if v.get("status") in ("completed", "failed")
                        ]
                        for k in keys_to_del:
                            del task_db[k]
                        if keys_to_del:
                            logger.warning(f"[内存紧急回收] 清理了 {len(keys_to_del)} 个{name}已完成任务")

                # 清空图片缓存
                if hasattr(chat, '_image_cache') and hasattr(chat, '_image_cache_lock'):
                    with chat._image_cache_lock:
                        for img in chat._image_cache.values():
                            try:
                                img.close()
                            except Exception:
                                pass
                        cleared = len(chat._image_cache)
                        chat._image_cache.clear()
                        if cleared:
                            logger.warning(f"[内存紧急回收] 清空了 {cleared} 个图片缓存")

                # 强制垃圾回收
                collected = gc.collect()
                logger.warning(f"[内存紧急回收] gc.collect() 回收了 {collected} 个对象")

        except Exception as e:
            logger.error(f"系统监控循环出错: {e}")


# ==========================================
# 生命周期管理
# ==========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化，关闭时清理资源"""
    logger.info("=" * 60)
    logger.info("应用启动中... 时间: %s", datetime.now().isoformat())
    logger.info("=" * 60)

    # 启动系统监控后台任务
    monitor_task = asyncio.create_task(system_monitor_loop())

    yield

    # 关闭时清理资源
    logger.info("应用关闭中，正在清理资源...")
    monitor_task.cancel()
    try:
        await monitor_task
    except asyncio.CancelledError:
        pass

    # 关闭 chat 模块的线程池
    chat.executor.shutdown(wait=False)
    logger.info("Chat 线程池已关闭")
    # 关闭 generate 模块的线程池
    generate.executor.shutdown(wait=False)
    logger.info("Generate 线程池已关闭")
    video.executor.shutdown(wait=False)
    logger.info("Video 线程池已关闭")
    logger.info("所有资源已清理完毕")


# ==========================================
# 创建 FastAPI 应用
# ==========================================
app = FastAPI(lifespan=lifespan)


# ==========================================
# 请求日志中间件（必须在 app 创建后注册）
# ==========================================
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录每个请求的详细信息，帮助定位问题请求"""
    start_time = time.time()
    client_host = request.client.host if request.client else "unknown"

    access_logger = logging.getLogger("access")
    access_logger.info(
        "[请求开始] %s %s | Client:%s",
        request.method, request.url.path, client_host
    )

    try:
        response = await call_next(request)
    except Exception as exc:
        process_time = (time.time() - start_time) * 1000
        access_logger.error(
            "[请求异常] %s %s | Client:%s | 耗时:%.2fms | 错误:%s",
            request.method, request.url.path, client_host, process_time, str(exc),
            exc_info=True
        )
        raise

    process_time = (time.time() - start_time) * 1000
    access_logger.info(
        "[请求完成] %s %s | Status:%d | 耗时:%.2fms | Client:%s",
        request.method, request.url.path, response.status_code, process_time, client_host
    )
    return response


# 配置静态文件服务
static_dir = Path(__file__).parent / "temp" / "generated_image"
upload_dir = Path(__file__).parent / "temp"
if static_dir.exists():
    app.mount("/temp", StaticFiles(directory=str(static_dir.parent)), name="temp")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 将不同模块的路由器注册到主应用中
app.include_router(generate.router)
app.include_router(user.router)
app.include_router(chat.router)
app.include_router(upload.router)
app.include_router(tikhub.router)
app.include_router(video.router)



# ==========================================
# 健康检查端点
# ==========================================
@app.get("/api/health")
async def health_check():
    """健康检查 + 运行时状态查看"""
    import threading
    try:
        import psutil
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=None)
        health_data = {
            "status": "ok",
            "timestamp": datetime.now().isoformat(),
            "memory": {
                "total_mb": mem.total // (1024 * 1024),
                "used_mb": mem.used // (1024 * 1024),
                "percent": mem.percent,
            },
            "cpu_percent": cpu,
            "active_threads": threading.active_count(),
            "chat_tasks": {
                "total": len(chat.TASK_DB),
                "processing": sum(1 for t in chat.TASK_DB.values() if t.get("status") == "processing"),
                "completed": sum(1 for t in chat.TASK_DB.values() if t.get("status") == "completed"),
                "failed": sum(1 for t in chat.TASK_DB.values() if t.get("status") == "failed"),
            },
            "generate_tasks": {
                "total": len(generate.TASK_DB),
                "processing": sum(1 for t in generate.TASK_DB.values() if t.get("status") == "processing"),
                "completed": sum(1 for t in generate.TASK_DB.values() if t.get("status") == "completed"),
                "failed": sum(1 for t in generate.TASK_DB.values() if t.get("status") == "failed"),
            },
            "video_tasks": {
                "total": len(video.TASK_DB),
                "processing": sum(1 for t in video.TASK_DB.values() if t.get("status") == "processing"),
                "completed": sum(1 for t in video.TASK_DB.values() if t.get("status") == "completed"),
                "failed": sum(1 for t in video.TASK_DB.values() if t.get("status") == "failed"),
            },
        }
    except ImportError:
        health_data = {
            "status": "ok (psutil未安装)",
            "timestamp": datetime.now().isoformat(),
            "active_threads": threading.active_count(),
            "chat_tasks_total": len(chat.TASK_DB),
            "generate_tasks_total": len(generate.TASK_DB),
            "video_tasks_total": len(video.TASK_DB),
        }
    return health_data


