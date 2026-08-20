"""音乐文件临时缓存管理（加速重复下载，非持久化存储）"""
import os
import time
import logging
from pathlib import Path
from typing import Tuple

from config import get_config

logger = logging.getLogger(__name__)

# 缓存最大大小（字节），默认 2GB
MAX_CACHE_SIZE = 2 * 1024 * 1024 * 1024
# 缓存过期时间（秒），默认 24 小时
CACHE_EXPIRE_SECONDS = 24 * 60 * 60


def get_cache_path(song_id: int, quality: str = "standard") -> Path:
    """获取缓存文件路径"""
    config = get_config()
    cache_dir = Path(config.cache_dir)
    quality_dir = cache_dir / quality
    quality_dir.mkdir(parents=True, exist_ok=True)
    ext = ".flac" if quality == "lossless" else ".m4a"
    return quality_dir / f"{song_id}{ext}"


def is_cached(song_id: int, quality: str = "standard") -> bool:
    """检查是否已缓存且未过期"""
    path = get_cache_path(song_id, quality)
    if not path.exists() or path.stat().st_size == 0:
        return False
    # 检查是否过期
    age = time.time() - path.stat().st_mtime
    if age > CACHE_EXPIRE_SECONDS:
        try:
            path.unlink()
            logger.info(f"缓存过期已删除: {path}")
        except Exception:
            pass
        return False
    return True


def get_cache_size() -> Tuple[int, str, int]:
    """获取缓存目录总大小"""
    config = get_config()
    cache_dir = Path(config.cache_dir)
    total = 0
    count = 0
    if cache_dir.exists():
        for f in cache_dir.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
                count += 1
    return total, _format_size(total), count


def enforce_cache_limit() -> None:
    """强制执行缓存大小限制（LRU：按修改时间删除最旧的文件）"""
    config = get_config()
    cache_dir = Path(config.cache_dir)
    if not cache_dir.exists():
        return

    total_size, _, count = get_cache_size()
    if total_size <= MAX_CACHE_SIZE:
        return

    # 获取所有缓存文件按修改时间排序
    files = []
    for f in cache_dir.rglob("*"):
        if f.is_file():
            files.append((f.stat().st_mtime, f.stat().st_size, f))
    files.sort(key=lambda x: x[0])  # 最旧的在前

    freed = 0
    for mtime, size, f in files:
        if total_size - freed <= MAX_CACHE_SIZE:
            break
        try:
            f.unlink()
            freed += size
            logger.info(f"缓存LRU淘汰: {f.name} ({_format_size(size)})")
        except Exception as e:
            logger.warning(f"删除缓存文件失败 {f}: {e}")


def cleanup_expired() -> int:
    """清理过期缓存文件，返回删除数量"""
    config = get_config()
    cache_dir = Path(config.cache_dir)
    deleted = 0
    if not cache_dir.exists():
        return 0
    for f in cache_dir.rglob("*"):
        if f.is_file():
            age = time.time() - f.stat().st_mtime
            if age > CACHE_EXPIRE_SECONDS:
                try:
                    f.unlink()
                    deleted += 1
                except Exception as e:
                    logger.warning(f"删除过期缓存失败 {f}: {e}")
    if deleted > 0:
        logger.info(f"清理了 {deleted} 个过期缓存文件")
    return deleted


def clear_cache() -> Tuple[int, int]:
    """清除所有缓存，返回(删除文件数, 释放空间字节)"""
    config = get_config()
    cache_dir = Path(config.cache_dir)
    deleted = 0
    freed = 0
    if cache_dir.exists():
        for f in cache_dir.rglob("*"):
            if f.is_file():
                try:
                    size = f.stat().st_size
                    f.unlink()
                    deleted += 1
                    freed += size
                except Exception as e:
                    logger.warning(f"删除缓存文件失败 {f}: {e}")
    return deleted, freed


def _format_size(size_bytes: int) -> str:
    """格式化文件大小"""
    if size_bytes == 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(size_bytes)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.2f} {units[i]}"
