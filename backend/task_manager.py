"""异步下载任务管理器（ZIP临时存储，自动清理）"""
import asyncio
import time
import uuid
import logging
import zipfile
import tempfile
import os
import httpx
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

from config import get_config
from ncm_client import get_song_url, get_effective_quality
from cache import get_cache_path, is_cached, enforce_cache_limit

logger = logging.getLogger(__name__)

# ZIP临时文件保留时间（秒），默认30分钟
ZIP_EXPIRE_SECONDS = 30 * 60


@dataclass
class DownloadItem:
    song_id: int
    song_name: str
    artist_names: str
    quality: str = "standard"
    status: str = "pending"  # pending / downloading / completed / failed
    progress: int = 0
    error: str = ""
    file_name: str = ""


@dataclass
class DownloadTask:
    task_id: str
    task_type: str  # playlist / random
    name: str
    items: List[DownloadItem] = field(default_factory=list)
    status: str = "pending"  # pending / running / packaging / completed / failed
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    total: int = 0
    completed: int = 0
    failed: int = 0
    zip_path: str = ""
    zip_size: int = 0
    zip_expire_at: float = 0


class TaskManager:
    def __init__(self):
        self.tasks: Dict[str, DownloadTask] = {}
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._download_history: List[Dict[str, Any]] = []
        self._temp_dir = tempfile.mkdtemp(prefix="music163_zip_")

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            config = get_config()
            self._semaphore = asyncio.Semaphore(config.max_concurrent_downloads)
        return self._semaphore

    def create_task(self, task_type: str, name: str, songs: List[Dict[str, Any]], quality: str = "standard") -> str:
        """创建下载任务"""
        task_id = str(uuid.uuid4())[:8]
        effective_quality = get_effective_quality(quality)
        items = [
            DownloadItem(
                song_id=s["id"],
                song_name=s["name"],
                artist_names=s.get("artist_names", ""),
                quality=effective_quality,
            )
            for s in songs
        ]
        task = DownloadTask(
            task_id=task_id,
            task_type=task_type,
            name=name,
            items=items,
            total=len(items),
        )
        self.tasks[task_id] = task
        logger.info(f"创建下载任务 {task_id} ({task_type}), 共 {len(items)} 首, 音质={effective_quality}")
        return task_id

    def get_task(self, task_id: str) -> Optional[DownloadTask]:
        return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        return [self._task_to_dict(t) for t in self.tasks.values()]

    def get_download_history(self) -> List[Dict[str, Any]]:
        return self._download_history[-100:]

    def add_to_history(self, song: Dict[str, Any], quality: str, size: int = 0):
        self._download_history.append({
            "song_id": song["id"],
            "song_name": song["name"],
            "artist_names": song.get("artist_names", ""),
            "quality": quality,
            "size": size,
            "downloaded_at": time.time(),
        })

    async def run_task(self, task_id: str):
        """运行下载任务：下载所有歌曲到临时目录，然后打包ZIP"""
        task = self.tasks.get(task_id)
        if not task:
            return

        task.status = "running"
        sem = self._get_semaphore()

        # 临时下载目录
        task_temp_dir = os.path.join(self._temp_dir, task_id)
        os.makedirs(task_temp_dir, exist_ok=True)

        async def download_item(item: DownloadItem):
            async with sem:
                item.status = "downloading"
                try:
                    # 检查缓存
                    if is_cached(item.song_id, item.quality):
                        cache_path = get_cache_path(item.song_id, item.quality)
                        item.file_name = f"{item.song_id}_{item.quality}{cache_path.suffix}"
                        item.status = "completed"
                        item.progress = 100
                        task.completed += 1
                        # 复制到临时目录
                        import shutil
                        dest = os.path.join(task_temp_dir, item.file_name)
                        shutil.copy2(str(cache_path), dest)
                        logger.info(f"任务 {task_id}: 歌曲 {item.song_id} 从缓存获取")
                        return

                    # 获取播放地址
                    url = get_song_url(item.song_id, item.quality)
                    if not url:
                        raise ValueError("无法获取播放地址")

                    # 确定文件扩展名
                    ext = ".flac" if item.quality == "lossless" else ".m4a"
                    item.file_name = f"{item.song_id}_{item.quality}{ext}"
                    dest_path = os.path.join(task_temp_dir, item.file_name)

                    # 下载文件到临时目录
                    await self._download_file(url, dest_path, item)

                    item.status = "completed"
                    item.progress = 100
                    task.completed += 1

                    # 写入缓存（加速后续下载）
                    try:
                        cache_path = get_cache_path(item.song_id, item.quality)
                        import shutil
                        shutil.copy2(dest_path, str(cache_path))
                        enforce_cache_limit()
                    except Exception as e:
                        logger.warning(f"写入缓存失败: {e}")

                    # 记录历史
                    size = os.path.getsize(dest_path) if os.path.exists(dest_path) else 0
                    self.add_to_history(
                        {"id": item.song_id, "name": item.song_name, "artist_names": item.artist_names},
                        item.quality, size,
                    )
                    logger.info(f"任务 {task_id}: 歌曲 {item.song_id} 下载完成")

                except Exception as e:
                    item.status = "failed"
                    item.error = str(e)
                    task.failed += 1
                    logger.error(f"任务 {task_id}: 歌曲 {item.song_id} 下载失败: {e}")

        # 并发下载所有歌曲
        await asyncio.gather(*[download_item(item) for item in task.items])

        # 打包ZIP
        if task.completed > 0:
            task.status = "packaging"
            zip_path = os.path.join(self._temp_dir, f"{task_id}.zip")
            try:
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for item in task.items:
                        if item.status == "completed" and item.file_name:
                            file_path = os.path.join(task_temp_dir, item.file_name)
                            if os.path.exists(file_path):
                                # ZIP内文件名：歌曲名_歌手.ext
                                safe_name = f"{item.song_name}_{item.artist_names}".replace('/', '_').replace('\\', '_')[:50]
                                ext = os.path.splitext(item.file_name)[1]
                                arcname = f"{safe_name}{ext}"
                                zf.write(file_path, arcname)
                task.zip_path = zip_path
                task.zip_size = os.path.getsize(zip_path)
                task.zip_expire_at = time.time() + ZIP_EXPIRE_SECONDS
                logger.info(f"任务 {task_id}: ZIP打包完成，大小={_format_size(task.zip_size)}")
            except Exception as e:
                logger.error(f"任务 {task_id}: ZIP打包失败: {e}")
                task.status = "failed"

            # 清理临时下载目录
            try:
                import shutil
                shutil.rmtree(task_temp_dir, ignore_errors=True)
            except Exception:
                pass

        task.status = "completed"
        task.completed_at = time.time()
        logger.info(f"任务 {task_id} 完成: 成功 {task.completed}/{task.total}, 失败 {task.failed}")

    async def _download_file(self, url: str, dest_path: str, item: DownloadItem):
        """下载文件到临时目录"""
        async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                total = int(response.headers.get("content-length", 0))
                downloaded = 0
                with open(dest_path, "wb") as f:
                    async for chunk in response.aiter_bytes(chunk_size=8192):
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            item.progress = int(downloaded / total * 100)

    def cleanup_expired_zips(self) -> int:
        """清理过期的ZIP文件"""
        now = time.time()
        deleted = 0
        for task in self.tasks.values():
            if task.zip_path and task.zip_expire_at and now > task.zip_expire_at:
                try:
                    if os.path.exists(task.zip_path):
                        os.unlink(task.zip_path)
                        deleted += 1
                        logger.info(f"过期ZIP已删除: {task.zip_path}")
                    task.zip_path = ""
                    task.zip_size = 0
                except Exception as e:
                    logger.warning(f"删除过期ZIP失败: {e}")
        return deleted

    def _task_to_dict(self, task: DownloadTask) -> Dict[str, Any]:
        return {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "name": task.name,
            "status": task.status,
            "created_at": task.created_at,
            "completed_at": task.completed_at,
            "total": task.total,
            "completed": task.completed,
            "failed": task.failed,
            "progress": int(task.completed / task.total * 100) if task.total > 0 else 0,
            "zip_ready": bool(task.zip_path) and os.path.exists(task.zip_path),
            "zip_size": task.zip_size,
            "zip_size_str": _format_size(task.zip_size) if task.zip_size else "",
            "zip_expire_at": task.zip_expire_at,
            "items": [
                {
                    "song_id": i.song_id,
                    "song_name": i.song_name,
                    "artist_names": i.artist_names,
                    "quality": i.quality,
                    "status": i.status,
                    "progress": i.progress,
                    "error": i.error,
                }
                for i in task.items
            ],
        }


def _format_size(size_bytes: int) -> str:
    if size_bytes == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.2f} {units[i]}"


# 全局单例
task_manager = TaskManager()
