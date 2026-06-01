import atexit
import gc
import json
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from middleware.permission import get_current_user
from routes.video_work_stream import (
    process_analyze_task,
    process_script_task,
    process_preview_frame_task,
    process_split_shots_task,
    process_render_task,
    generate_script_sync,
    translate_text_sync,
    regenerate_single_shot,
    restitch_videos,
)

import logging

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


def _check_memory_available(threshold=80):
    """Check if memory is sufficient. Returns False if above threshold."""
    try:
        import psutil
        mem = psutil.virtual_memory()
        if mem.percent > threshold:
            logger.warning(f"Memory usage too high: {mem.percent}% (threshold {threshold}%), rejecting new task")
            return False
    except ImportError:
        pass
    return True


# ==========================================
# Task Management
# ==========================================
TASK_EXPIRE_SECONDS = 1200  # Video tasks take longer, keep 20 min after completion
TASK_CLEANUP_INTERVAL = 60

TASK_DB: Dict[str, dict] = {}
db_lock = threading.Lock()
executor = ThreadPoolExecutor(max_workers=2)
_last_cleanup_time = time.time()

MAX_CONCURRENT_TASKS = 3
_task_semaphore = threading.Semaphore(MAX_CONCURRENT_TASKS)

TASK_DB_FILE = Path(__file__).parent.parent / "temp" / "video_tasks.json"


def _load_tasks():
    """Load tasks from disk on startup. Mark stale 'processing' tasks as failed."""
    global TASK_DB
    if TASK_DB_FILE.exists():
        try:
            with open(TASK_DB_FILE, "r", encoding="utf-8") as f:
                TASK_DB = json.load(f)
            recovered = 0
            for task_id, task_info in TASK_DB.items():
                if task_info.get("status") == "processing":
                    task_info["status"] = "failed"
                    task_info["error"] = "服务重启，任务中断，请重新提交"
                    task_info["_finished_at"] = time.time()
                    recovered += 1
            if recovered:
                logger.warning(f"Marked {recovered} stale processing video tasks as failed")
                _save_tasks(force=True)
            logger.info(f"Loaded {len(TASK_DB)} video tasks from disk")
        except Exception as e:
            logger.error(f"Failed to load task file: {e}")
            TASK_DB = {}


def _save_tasks(force=False):
    """Persist tasks to disk with 2-second throttle."""
    now = time.time()
    if not force and now - getattr(_save_tasks, "_last_save_time", 0) < 2:
        return
    try:
        TASK_DB_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TASK_DB_FILE, "w", encoding="utf-8") as f:
            json.dump(TASK_DB, f, ensure_ascii=False, indent=2)
        _save_tasks._last_save_time = now
    except Exception as e:
        logger.error(f"Failed to save task file: {e}")


_load_tasks()
atexit.register(lambda: _save_tasks(force=True))


def _cleanup_expired_tasks():
    """Remove expired completed/failed tasks to prevent memory growth."""
    global _last_cleanup_time
    now = time.time()
    if now - _last_cleanup_time < TASK_CLEANUP_INTERVAL:
        return
    _last_cleanup_time = now
    expired = []
    for task_id, task_info in TASK_DB.items():
        if task_info.get("status") in ("completed", "failed"):
            if now - task_info.get("_finished_at", 0) > TASK_EXPIRE_SECONDS:
                expired.append(task_id)
    for key in expired:
        del TASK_DB[key]
    if expired:
        _save_tasks()
        logger.info(f"Cleaned {len(expired)} expired video tasks, current TASK_DB size: {len(TASK_DB)}")


# ==========================================
# Pydantic Request Models
# ==========================================

class AnalyzeRequest(BaseModel):
    video_url: str
    duration: int = 15
    aspect_ratio: str = "16:9"
    max_segment_duration: int = 5


class ScriptRequest(BaseModel):
    video_url: str = ""
    script: str = ""
    duration: int = 15
    aspect_ratio: str = "16:9"
    max_segment_duration: int = 5


class PreviewFrameRequest(BaseModel):
    prompt: str = ""
    duration: int = 15
    aspect_ratio: str = "16:9"


class SplitShotsRequest(BaseModel):
    script: str
    duration: int = 15
    max_segment_duration: int = 5


class RenderRequest(BaseModel):
    shots: List[dict]
    duration: int = 15
    aspect_ratio: str = "16:9"
    first_frame_url: str = ""
    audio: bool = False
    stitch_mode: str = "crossfade"
    fade_duration: float = 0.5


class RestitchRequest(BaseModel):
    shots_hash: str
    stitch_mode: str = "crossfade"
    fade_duration: float = 0.5


class RegenShotRequest(BaseModel):
    shot_index: int
    prompt: str
    shot_duration: float = 3.0
    aspect_ratio: str = "16:9"
    reference_image: str = ""
    shots_hash: str = ""
    audio: bool = False


class GenerateScriptRequest(BaseModel):
    text: str
    duration: int = 15
    aspect_ratio: str = "16:9"
    max_segment_duration: int = 5


class TranslateRequest(BaseModel):
    text: str
    target: str = "en"


# ==========================================
# Task Submission Helper
# ==========================================

def _submit_task(task_id: str, data, worker_func) -> dict:
    """Common task submission flow: validate → create task → submit to executor."""
    if not _check_memory_available(threshold=80):
        logger.warning(f"任务 {task_id} 被拒绝: 内存不足")
        raise HTTPException(status_code=503, detail="服务器内存不足，请稍后再试")
    acquired = _task_semaphore.acquire(blocking=False)
    if not acquired:
        logger.warning(f"任务 {task_id} 被拒绝: 信号量耗尽 (活跃任务={MAX_CONCURRENT_TASKS - _task_semaphore._value})")
        raise HTTPException(status_code=503, detail="服务器繁忙，当前同时处理的任务已达上限，请稍后再试")

    with db_lock:
        TASK_DB[task_id] = {
            "status": "processing",
            "result": None,
            "input": data.model_dump(),
            "_created_at": time.time(),
        }
        _save_tasks()

    def _wrapped():
        try:
            worker_func()
        finally:
            _task_semaphore.release()
            gc.collect()

    executor.submit(_wrapped)
    logger.info(f"Video task {task_id} submitted")
    return {"code": 20000, "status": "success", "taskId": task_id, "message": "任务已开始处理"}


# ==========================================
# Stage 1: Analyze Reference Video
# ==========================================

@router.post("/video/analyze")
async def analyze_video(data: AnalyzeRequest):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: process_analyze_task(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.video_url, data.duration, data.aspect_ratio, data.max_segment_duration))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Stage 2: Generate Script
# ==========================================

@router.post("/video/script")
async def generate_script(data: ScriptRequest):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: process_script_task(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.video_url, data.script, data.duration, data.aspect_ratio, data.max_segment_duration))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Stage 3: Preview Frame
# ==========================================

@router.post("/video/preview-frame")
async def preview_frame(data: PreviewFrameRequest):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: process_preview_frame_task(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.prompt, data.duration, data.aspect_ratio))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Stage 4: Split Shots
# ==========================================

@router.post("/video/split-shots")
async def split_shots(data: SplitShotsRequest):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: process_split_shots_task(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.script, data.duration, data.max_segment_duration))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Stage 5: Render Video
# ==========================================

@router.post("/video/render")
async def render_video(data: RenderRequest):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: process_render_task(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.shots, data.duration, data.aspect_ratio, data.first_frame_url, data.audio,
            data.stitch_mode, data.fade_duration))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Regenerate Single Shot
# ==========================================

@router.post("/video/render/shot")
async def regenerate_shot(data: "RegenShotRequest"):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: regenerate_single_shot(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.shots_hash, data.shot_index, data.prompt,
            data.shot_duration, data.aspect_ratio, data.reference_image, data.audio))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Re-stitch existing clips
# ==========================================

@router.post("/video/render/stitch")
async def restitch_video(data: "RestitchRequest"):
    try:
        task_id = str(uuid.uuid4())
        return _submit_task(task_id, data, lambda: restitch_videos(
            task_id, TASK_DB, db_lock, _save_tasks,
            data.shots_hash, data.stitch_mode, data.fade_duration))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Sync: Generate Script from Text
# ==========================================

@router.post("/video/generate-script-from-text")
async def generate_script_from_text(data: GenerateScriptRequest):
    try:
        script = generate_script_sync(data.text, data.duration, data.aspect_ratio, data.max_segment_duration)
        return {"code": 20000, "script": script}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Sync: Translate Script
# ==========================================

@router.post("/video/translate")
async def translate_text(data: "TranslateRequest"):
    try:
        result = translate_text_sync(data.text, data.target)
        return {"code": 20000, "translated": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# Status Polling
# ==========================================

@router.get("/video/status/{task_id}")
async def get_video_status(task_id: str):
    with db_lock:
        _cleanup_expired_tasks()
        task = TASK_DB.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在，可能已过期")
    return {
        "code": 20000,
        "task_id": task_id,
        "status": task["status"],
        "result": task.get("result"),
        "message": task.get("error") if task["status"] == "failed" else (
            "任务执行成功" if task["status"] == "completed" else "任务处理中"
        ),
    }
