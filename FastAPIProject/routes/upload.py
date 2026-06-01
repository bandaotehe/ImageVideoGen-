import os
import asyncio
import uuid
import json
from datetime import datetime, timedelta
from pathlib import Path

from PIL.ImageOps import colorize
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from middleware.permission import get_current_user
from config.config import get_file_url

import logging
logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])

UPLOAD_DIR = "temp/upload"
METADATA_FILE = os.path.join(UPLOAD_DIR, "files_metadata.json")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class FileManager:
    """文件管理器，负责文件的元数据记录和定时清理"""

    def __init__(self, cleanup_interval: int = 120):
        """
        Args:
            cleanup_interval: 清理检查间隔（秒）
        """
        self.metadata = {}
        self.cleanup_interval = cleanup_interval
        self.cleanup_task = None
        self._load_metadata()

    def _load_metadata(self):
        """从文件加载元数据（程序重启后恢复）"""
        try:
            if os.path.exists(METADATA_FILE):
                with open(METADATA_FILE, 'r') as f:
                    self.metadata = json.load(f)
                # 清理已经不存在的文件记录
                self._clean_metadata()
        except Exception as e:
            print(f"加载元数据失败: {e}")
            self.metadata = {}

    def _save_metadata(self):
        """保存元数据到文件"""
        try:
            with open(METADATA_FILE, 'w') as f:
                json.dump(self.metadata, f)
        except Exception as e:
            print(f"保存元数据失败: {e}")

    def _clean_metadata(self):
        """清理无效的元数据记录"""
        changed = False
        for filepath in list(self.metadata.keys()):
            if not os.path.exists(filepath):
                del self.metadata[filepath]
                changed = True
        if changed:
            self._save_metadata()

    def add_file(self, filepath: str, expire_minutes: int = 60*24):
        """记录新文件"""
        expire_time = datetime.now() + timedelta(minutes=expire_minutes)
        self.metadata[filepath] = {
            'expire_time': expire_time.isoformat(),
            'created_time': datetime.now().isoformat()
        }
        self._save_metadata()

    async def cleanup_expired_files(self):
        """清理过期文件（由一个后台任务执行）"""
        while True:
            try:
                await asyncio.sleep(self.cleanup_interval)
                now = datetime.now()
                to_delete = []

                for filepath, info in self.metadata.items():
                    expire_time = datetime.fromisoformat(info['expire_time'])
                    if now >= expire_time:
                        to_delete.append(filepath)

                # 删除过期文件
                for filepath in to_delete:
                    try:
                        if os.path.exists(filepath):
                            os.remove(filepath)
                            print(f"已删除过期文件: {filepath}")
                        del self.metadata[filepath]
                    except Exception as e:
                        print(f"删除文件失败 {filepath}: {e}")

                if to_delete:
                    self._save_metadata()
                    print(f"本轮清理完成，共删除 {len(to_delete)} 个文件")

            except Exception as e:
                print(f"清理任务出错: {e}")

    def start_cleanup_task(self):
        """启动清理任务（在应用启动时调用一次）"""
        if self.cleanup_task is None:
            self.cleanup_task = asyncio.create_task(self.cleanup_expired_files())
            print(f"文件清理任务已启动，清理间隔: {self.cleanup_interval}秒")

    def get_file_info(self, filepath: str):
        """获取文件信息"""
        return self.metadata.get(filepath)


# 创建全局文件管理器实例
file_manager = FileManager(cleanup_interval=60)  # 每分钟检查一次


@router.on_event("startup")
async def startup_event():
    """应用启动时启动清理任务"""
    file_manager.start_cleanup_task()


@router.post("/uploadImg")
async def upload_img(file: UploadFile = File(...)):
    """上传图片接口"""

    print(f"上传文件: {file.filename}")
    print("成功上传文件")

    # 验证文件类型
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/gif", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型。仅支持: {', '.join(allowed_types)}"
        )

    try:
        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1].lower()
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)

        # 保存文件
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        # 记录到文件管理器
        file_manager.add_file(file_path, expire_minutes=30)

        # 计算过期时间
        expire_time = datetime.now() + timedelta(minutes=30)

        # 转换为网络访问地址
        # temp/upload/xxx.png -> /temp/upload/xxx.png
        relative_path = os.path.join("temp", "upload", unique_filename)
        file_url = get_file_url(relative_path)

        # 打印生成的URL，方便调试和查看
        print(f"✅ 文件上传成功！")
        print(f"📁 本地路径: {file_path}")
        print(f"🌐 访问URL: {file_url}")
        print(f"⏰ 过期时间: {expire_time.strftime('%Y-%m-%d %H:%M:%S')}")

        return {
                "code": 20000,
                "message": "图片上传成功",
                "filename": unique_filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "file_url": file_url,
                "file_size": len(content),
                "content_type": file.content_type,
                "expire_time": expire_time.strftime("%Y-%m-%d %H:%M:%S"),
                "expire_in_minutes": 30
            }


    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件保存失败: {str(e)}")


@router.post("/uploadVideo")
async def upload_video(file: UploadFile = File(...)):
    """Upload reference video for video generation workflow."""
    logger.info(f"收到视频上传请求: {file.filename}, 大小={file.size}, 类型={file.content_type}")
    allowed_types = ["video/mp4", "video/quicktime", "video/x-msvideo", "video/webm"]
    allowed_extensions = [".mp4", ".mov", ".avi", ".webm"]
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file.content_type not in allowed_types and file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="不支持的文件类型。仅支持: mp4, mov, avi, webm")

    try:
        content = await file.read()
        max_size = 200 * 1024 * 1024
        if len(content) > max_size:
            raise HTTPException(status_code=413, detail="文件大小超过200MB限制")

        video_dir = os.path.join(UPLOAD_DIR, "video")
        os.makedirs(video_dir, exist_ok=True)

        file_extension = file_ext if file_ext in allowed_extensions else ".mp4"
        unique_filename = f"video_{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(video_dir, unique_filename)

        with open(file_path, "wb") as f:
            f.write(content)

        file_manager.add_file(file_path, expire_minutes=120)

        relative_path = os.path.join("temp", "upload", "video", unique_filename)
        file_url = get_file_url(relative_path)

        return {
            "code": 20000,
            "message": "视频上传成功",
            "filename": unique_filename,
            "original_filename": file.filename,
            "file_path": file_path,
            "file_url": file_url,
            "file_size": len(content),
            "content_type": file.content_type,
            "expire_in_minutes": 120,
        }
    except HTTPException:
        raise
    except Exception as e:
        if 'file_path' in locals() and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        raise HTTPException(status_code=500, detail=f"视频保存失败: {str(e)}")

