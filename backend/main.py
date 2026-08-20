"""
网易云音乐多端下载系统 - FastAPI 后端服务
本项目仅供学习研究使用，音乐版权归网易云音乐所有

下载架构说明：
- 单曲下载：从网易云获取流，直接流式转发给客户端（不持久化存储）
- 批量下载：异步打包ZIP到临时目录，完成后提供下载，30分钟后自动删除
- 缓存：临时缓存热门歌曲加速重复下载，最大2GB，24小时过期自动清理
"""
import os
import time
import logging
import asyncio
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from pydantic import BaseModel

from config import get_config, save_config, AppConfig
from ncm_client import (
    init_session, search_songs, get_song_detail, get_song_url,
    get_song_lyric, get_playlist_detail, get_random_songs, TOPLIST_IDS,
    is_logged_in, get_login_info, logout, get_effective_quality, get_available_qualities,
)
from cache import get_cache_size, clear_cache, get_cache_path, is_cached, cleanup_expired, enforce_cache_limit
from task_manager import task_manager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("music163")

START_TIME = time.time()

app = FastAPI(
    title="网易云音乐多端下载系统 API",
    description="基于 pyncm 的网易云音乐搜索、播放、下载服务，支持随机批量下载。音乐文件流式返回用户本地，不持久化存储。",
    version="1.0.0",
)

config = get_config()
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    logger.info("正在初始化网易云音乐会话...")
    try:
        init_session()
        logger.info("网易云音乐会话初始化完成")
    except Exception as e:
        logger.error(f"网易云会话初始化失败: {e}")

    # 清理过期缓存
    try:
        deleted = cleanup_expired()
        if deleted > 0:
            logger.info(f"启动时清理了 {deleted} 个过期缓存文件")
    except Exception as e:
        logger.error(f"清理过期缓存失败: {e}")

    # 启动后台定时清理任务
    asyncio.create_task(_periodic_cleanup())


async def _periodic_cleanup():
    """后台定时清理：每小时清理过期缓存和过期ZIP"""
    while True:
        try:
            await asyncio.sleep(3600)  # 每小时
            cleanup_expired()
            task_manager.cleanup_expired_zips()
            enforce_cache_limit()
            logger.info("定时清理完成")
        except Exception as e:
            logger.error(f"定时清理出错: {e}")


# ============ 数据模型 ============

class RandomDownloadRequest(BaseModel):
    count: int = 50
    sources: Optional[List[str]] = None
    quality: str = "standard"


class ConfigUpdate(BaseModel):
    music_u: Optional[str] = None
    port: Optional[int] = None
    max_concurrent_downloads: Optional[int] = None
    cache_dir: Optional[str] = None


# ============ 认证接口 ============

@app.get("/api/auth/status")
async def api_auth_status():
    """获取当前登录状态和可用音质"""
    info = get_login_info()
    return {"code": 200, **info}


@app.post("/api/auth/logout")
async def api_auth_logout():
    """退出登录（清除MUSIC_U）"""
    logout()
    # 清除配置中的 MUSIC_U
    config = get_config()
    config.music_u = ""
    save_config(config)
    return {"code": 200, "message": "已退出登录"}


# ============ 搜索接口 ============

@app.get("/api/search")
async def api_search(keyword: str = Query(..., min_length=1), limit: int = 20, offset: int = 0):
    """歌曲搜索（无需登录）"""
    try:
        songs = search_songs(keyword, limit=limit, offset=offset)
        return {"code": 200, "keyword": keyword, "count": len(songs), "songs": songs}
    except Exception as e:
        logger.error(f"搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


# ============ 歌曲接口 ============

@app.get("/api/song/{song_id}")
async def api_song_detail(song_id: int):
    """歌曲详情"""
    try:
        song = get_song_detail(song_id)
        return {"code": 200, "song": song}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取歌曲详情失败: {str(e)}")


@app.get("/api/song/{song_id}/url")
async def api_song_url(song_id: int, quality: str = "standard"):
    """获取播放地址（未登录时自动降级到标准音质）"""
    try:
        effective_q = get_effective_quality(quality)
        url = get_song_url(song_id, effective_q)
        if not url:
            raise HTTPException(status_code=404, detail="无法获取播放地址")
        return {
            "code": 200,
            "song_id": song_id,
            "quality": effective_q,
            "requested_quality": quality,
            "degraded": quality != effective_q,
            "url": url,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取播放地址失败: {str(e)}")


@app.get("/api/song/{song_id}/lyric")
async def api_song_lyric(song_id: int):
    """获取歌词"""
    try:
        lyric = get_song_lyric(song_id)
        return {"code": 200, "song_id": song_id, **lyric}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取歌词失败: {str(e)}")


@app.get("/api/song/{song_id}/download")
async def api_song_download(song_id: int, quality: str = "standard"):
    """
    下载歌曲文件（流式返回，直接下载到用户本地，服务器不持久化存储）
    - 优先从临时缓存读取（加速）
    - 否则从网易云获取流并直接转发给客户端
    - 同时写入临时缓存（供后续重复下载加速）
    """
    try:
        effective_q = get_effective_quality(quality)
        ext = ".flac" if effective_q == "lossless" else ".m4a"

        # 检查缓存
        if is_cached(song_id, effective_q):
            cache_path = get_cache_path(song_id, effective_q)
            logger.info(f"从缓存返回歌曲 {song_id} ({effective_q})")
            return FileResponse(
                path=str(cache_path),
                media_type="audio/mpeg",
                filename=f"{song_id}_{effective_q}{ext}",
            )

        # 获取播放地址并流式代理（不持久化）
        url = get_song_url(song_id, effective_q)
        if not url:
            raise HTTPException(status_code=404, detail="无法获取播放地址")

        import httpx

        async def stream_audio():
            async with httpx.AsyncClient(follow_redirects=True, timeout=120.0) as client:
                async with client.stream("GET", url) as resp:
                    resp.raise_for_status()
                    # 同时写入临时缓存（加速后续下载）
                    cache_path = get_cache_path(song_id, effective_q)
                    try:
                        with open(cache_path, "wb") as f:
                            async for chunk in resp.aiter_bytes(chunk_size=8192):
                                f.write(chunk)
                                yield chunk
                        # 强制执行缓存大小限制
                        enforce_cache_limit()
                    except Exception as e:
                        logger.warning(f"写入缓存失败（不影响流式下载）: {e}")
                        # 如果缓存写入失败，继续流式输出
                        async for chunk in resp.aiter_bytes(chunk_size=8192):
                            yield chunk

        return StreamingResponse(
            stream_audio(),
            media_type=f"audio/{'flac' if effective_q == 'lossless' else 'mpeg'}",
            headers={
                "Content-Disposition": f'attachment; filename="{song_id}_{effective_q}{ext}"',
                "X-Quality": effective_q,
                "X-Degraded": "true" if quality != effective_q else "false",
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


# ============ 歌单接口 ============

@app.get("/api/playlist/{playlist_id}")
async def api_playlist(playlist_id: int):
    """歌单详情（含歌曲列表）"""
    try:
        playlist = get_playlist_detail(playlist_id)
        return {"code": 200, "playlist": playlist}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取歌单失败: {str(e)}")


@app.post("/api/playlist/{playlist_id}/download")
async def api_playlist_download(playlist_id: int, background_tasks: BackgroundTasks, quality: str = "standard"):
    """
    歌单批量下载（异步任务）
    - 后台异步下载所有歌曲并打包ZIP
    - ZIP临时存储，30分钟后自动删除
    - 用户通过任务ID查询进度并下载ZIP到本地
    """
    try:
        playlist = get_playlist_detail(playlist_id)
        songs = playlist.get("songs", [])
        if not songs:
            raise HTTPException(status_code=400, detail="歌单为空")

        task_id = task_manager.create_task("playlist", playlist.get("name", f"歌单{playlist_id}"), songs, quality)
        background_tasks.add_task(task_manager.run_task, task_id)

        return {"code": 200, "task_id": task_id, "total": len(songs), "message": "批量下载任务已创建，ZIP将临时存储30分钟"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建下载任务失败: {str(e)}")


# ============ 随机批量下载接口 ============

@app.get("/api/random")
async def api_random(count: int = 50, sources: Optional[str] = None):
    """随机批量获取热门歌曲列表（从榜单随机抽取）"""
    try:
        source_list = None
        if sources:
            source_list = [s.strip() for s in sources.split(",") if s.strip()]

        songs = get_random_songs(count=count, sources=source_list)
        return {
            "code": 200,
            "count": len(songs),
            "requested_count": count,
            "sources": source_list or list(TOPLIST_IDS.keys()),
            "songs": songs,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"随机获取歌曲失败: {str(e)}")


@app.post("/api/random/download")
async def api_random_download(req: RandomDownloadRequest, background_tasks: BackgroundTasks):
    """
    随机批量下载（异步任务）
    - 从热门榜单随机抽取歌曲
    - 后台异步下载并打包ZIP
    - ZIP临时存储30分钟，用户下载到本地
    """
    try:
        songs = get_random_songs(count=req.count, sources=req.sources)
        if not songs:
            raise HTTPException(status_code=400, detail="未能获取到歌曲")

        task_id = task_manager.create_task("random", f"随机下载{len(songs)}首", songs, req.quality)
        background_tasks.add_task(task_manager.run_task, task_id)

        return {"code": 200, "task_id": task_id, "total": len(songs), "message": "随机下载任务已创建，ZIP将临时存储30分钟"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建随机下载任务失败: {str(e)}")


# ============ 任务查询和ZIP下载 ============

@app.get("/api/task/{task_id}")
async def api_task_status(task_id: str):
    """查询异步下载任务进度"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"code": 200, "task": task_manager._task_to_dict(task)}


@app.get("/api/task/{task_id}/download")
async def api_task_download(task_id: str):
    """
    下载任务打包好的ZIP文件（下载到用户本地）
    ZIP文件临时存储，30分钟后自动删除
    """
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if not task.zip_path or not os.path.exists(task.zip_path):
        raise HTTPException(status_code=400, detail="ZIP文件尚未生成或已过期（30分钟）")

    safe_name = task.name.replace('/', '_').replace('\\', '_')[:30]
    return FileResponse(
        path=task.zip_path,
        media_type="application/zip",
        filename=f"{safe_name}_{task_id}.zip",
    )


# ============ 下载历史 ============

@app.get("/api/downloads")
async def api_download_history():
    """下载历史记录（仅元数据，不包含文件）"""
    history = task_manager.get_download_history()
    return {"code": 200, "count": len(history), "history": history}


# ============ 服务状态统计 ============

@app.get("/api/stats")
async def api_stats():
    """服务状态统计"""
    cache_size_bytes, cache_size_str, cache_count = get_cache_size()
    uptime = time.time() - START_TIME

    try:
        import resource
        mem_usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except Exception:
        mem_usage = 0

    login_info = get_login_info()

    return {
        "code": 200,
        "stats": {
            "uptime": int(uptime),
            "uptime_str": _format_uptime(uptime),
            "cache_size": cache_size_str,
            "cache_size_bytes": cache_size_bytes,
            "cache_file_count": cache_count,
            "cache_max_size": "2 GB",
            "cache_expire": "24 小时",
            "download_total": len(task_manager.get_download_history()),
            "active_tasks": len([t for t in task_manager.tasks.values() if t.status in ("running", "packaging")]),
            "memory_usage_mb": round(mem_usage, 2),
            "logged_in": login_info["logged_in"],
            "nickname": login_info["nickname"],
        },
    }


# ============ 配置接口 ============

@app.get("/api/config")
async def api_get_config():
    """获取配置（含登录状态）"""
    config = get_config()
    login_info = get_login_info()
    return {
        "code": 200,
        "config": {
            "music_u": config.music_u[:20] + "..." if config.music_u else "",
            "music_u_set": bool(config.music_u),
            "logged_in": login_info["logged_in"],
            "nickname": login_info["nickname"],
            "available_qualities": login_info["available_qualities"],
            "port": config.server.port,
            "host": config.server.host,
            "cache_dir": config.cache_dir,
            "download_dir": config.download_dir,
            "max_concurrent_downloads": config.max_concurrent_downloads,
            "log_level": config.log_level,
        },
    }


@app.put("/api/config")
async def api_update_config(req: ConfigUpdate):
    """修改配置（MUSIC_U更新后自动验证登录）"""
    config = get_config()
    login_result = {"valid": False, "message": ""}

    if req.music_u is not None:
        config.music_u = req.music_u
        # 重新初始化会话并验证
        try:
            init_session()
            if is_logged_in():
                info = get_login_info()
                login_result = {"valid": True, "message": f"登录成功，账号：{info['nickname']}"}
            else:
                login_result = {"valid": False, "message": "MUSIC_U 无效或已过期，将使用匿名模式（标准音质）"}
        except Exception as e:
            login_result = {"valid": False, "message": f"登录验证失败: {str(e)}"}

    if req.port is not None:
        config.server.port = req.port
    if req.max_concurrent_downloads is not None:
        config.max_concurrent_downloads = req.max_concurrent_downloads
        task_manager._semaphore = None
    if req.cache_dir is not None:
        config.cache_dir = req.cache_dir
        os.makedirs(config.cache_dir, exist_ok=True)

    save_config(config)
    return {"code": 200, "message": "配置已更新", "login_result": login_result}


# ============ 缓存管理 ============

@app.delete("/api/cache")
async def api_clear_cache():
    """清除临时缓存"""
    deleted, freed = clear_cache()
    return {
        "code": 200,
        "message": f"已清除 {deleted} 个缓存文件，释放空间 {_format_size(freed)}",
        "deleted_files": deleted,
        "freed_bytes": freed,
    }


# ============ 榜单列表 ============

@app.get("/api/toplists")
async def api_toplists():
    """获取支持的榜单列表"""
    return {
        "code": 200,
        "toplists": [{"name": name, "id": tid} for name, tid in TOPLIST_IDS.items()],
    }


# ============ 健康检查 ============

@app.get("/api/health")
async def api_health():
    """健康检查"""
    return {"code": 200, "status": "ok", "version": "1.0.0"}


@app.get("/")
async def root():
    return {
        "name": "网易云音乐多端下载系统",
        "version": "1.0.0",
        "api_docs": "/docs",
        "download_architecture": "音乐文件流式返回用户本地，不持久化存储；批量下载ZIP临时保留30分钟",
        "copyright": "本项目仅供学习研究使用，音乐版权归网易云音乐所有",
    }


# ============ 工具函数 ============

def _format_uptime(seconds: float) -> str:
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    parts = []
    if days > 0:
        parts.append(f"{days}天")
    if hours > 0:
        parts.append(f"{hours}小时")
    parts.append(f"{minutes}分钟")
    return "".join(parts)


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


if __name__ == "__main__":
    import uvicorn
    config = get_config()
    uvicorn.run(app, host=config.server.host, port=config.server.port)
