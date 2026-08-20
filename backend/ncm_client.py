"""网易云音乐 API 客户端封装（基于 pyncm）"""
import logging
import random
import time
from typing import List, Dict, Any, Optional

from pyncm import GetCurrentSession, apis
from pyncm.apis import WeapiCryptoRequest

from config import get_config

logger = logging.getLogger(__name__)

# 音质映射
QUALITY_MAP = {
    "standard": "standard",   # 标准 128k
    "higher": "higher",       # 较高 192k
    "exhigh": "exhigh",       # 极高 320k
    "lossless": "lossless",   # 无损 FLAC
}

# 网易云榜单歌单 ID（这些是官方榜单歌单）
TOPLIST_IDS = {
    "飙升榜": 19723756,
    "新歌榜": 3779629,
    "热歌榜": 3778678,
    "原创榜": 2884035,
    "电音榜": 10520166,
    "说唱榜": 991319590,
    "古典榜": 71385702,
    "民谣榜": 5059642708,
    "摇滚榜": 5059633707,
}

# 登录状态缓存
_login_status = {"logged_in": False, "nickname": "", "user_id": None, "checked_at": 0}


def is_logged_in() -> bool:
    """检查是否已登录网易云账号"""
    config = get_config()
    if not config.music_u:
        return False
    # 缓存5分钟
    if time.time() - _login_status["checked_at"] < 300:
        return _login_status["logged_in"]
    try:
        session = GetCurrentSession()
        # 检查 session 中是否有有效的登录信息
        if hasattr(session, 'login_info') and session.login_info.get('success'):
            _login_status["logged_in"] = True
            _login_status["checked_at"] = time.time()
            return True
        # 尝试通过 MUSIC_U 登录
        session.login_via_cookies({"MUSIC_U": config.music_u})
        if hasattr(session, 'login_info') and session.login_info.get('success'):
            _login_status["logged_in"] = True
            content = session.login_info.get('content', {})
            _login_status["nickname"] = content.get('profile', {}).get('nickname', '')
            _login_status["user_id"] = content.get('account', {}).get('id')
            _login_status["checked_at"] = time.time()
            return True
    except Exception as e:
        logger.warning(f"检查登录状态失败: {e}")
    _login_status["logged_in"] = False
    _login_status["checked_at"] = time.time()
    return False


def get_login_info() -> Dict[str, Any]:
    """获取登录信息"""
    logged_in = is_logged_in()
    return {
        "logged_in": logged_in,
        "nickname": _login_status.get("nickname", ""),
        "user_id": _login_status.get("user_id"),
        "available_qualities": get_available_qualities(),
    }


def get_available_qualities() -> List[str]:
    """获取当前可用的音质列表"""
    if is_logged_in():
        return ["standard", "higher", "exhigh", "lossless"]
    return ["standard"]


def get_effective_quality(quality: str) -> str:
    """获取实际可用的音质（未登录时降级）"""
    available = get_available_qualities()
    if quality in available:
        return quality
    # 降级到最高可用音质
    return available[-1] if available else "standard"


def init_session() -> None:
    """初始化登录会话"""
    config = get_config()
    session = GetCurrentSession()

    if config.music_u:
        try:
            session.login_via_cookies({"MUSIC_U": config.music_u})
            logger.info("已使用 MUSIC_U cookie 登录网易云音乐")
            _login_status["logged_in"] = True
            _login_status["checked_at"] = time.time()
        except Exception as e:
            logger.warning(f"MUSIC_U 登录失败，使用匿名模式: {e}")
            _login_status["logged_in"] = False
    else:
        logger.info("未配置 MUSIC_U，使用匿名模式（标准音质）")
        _login_status["logged_in"] = False


def logout() -> None:
    """退出登录"""
    session = GetCurrentSession()
    try:
        session.cookies.clear()
        if hasattr(session, 'login_info'):
            session.login_info = {'success': False, 'tick': time.time(), 'content': None}
    except Exception as e:
        logger.warning(f"退出登录时出错: {e}")
    _login_status["logged_in"] = False
    _login_status["nickname"] = ""
    _login_status["user_id"] = None
    _login_status["checked_at"] = time.time()


# 使用普通搜索接口（不需要登录）
@WeapiCryptoRequest
def _regular_search(keyword: str, type: int = 1, limit: int = 30, offset: int = 0):
    return '/api/search/get', {
        's': str(keyword),
        'type': type,
        'limit': limit,
        'offset': offset,
    }


def search_songs(keyword: str, limit: int = 20, offset: int = 0) -> List[Dict[str, Any]]:
    """搜索歌曲（使用普通搜索接口，无需登录）"""
    try:
        result = _regular_search(keyword=keyword, type=1, limit=limit, offset=offset)
        songs = result.get("result", {}).get("songs", [])
        return [_format_song(s) for s in songs]
    except Exception as e:
        logger.error(f"搜索失败 keyword={keyword}: {e}")
        raise


def get_song_detail(song_id: int) -> Dict[str, Any]:
    """获取歌曲详情"""
    try:
        result = apis.track.GetTrackDetail([song_id])
        songs = result.get("songs", [])
        if not songs:
            raise ValueError(f"未找到歌曲 {song_id}")
        return _format_song(songs[0])
    except Exception as e:
        logger.error(f"获取歌曲详情失败 id={song_id}: {e}")
        raise


def get_song_url(song_id: int, quality: str = "standard") -> Optional[str]:
    """获取歌曲播放地址（未登录时自动降级音质）"""
    try:
        effective_q = get_effective_quality(quality)
        result = apis.track.GetTrackAudio([song_id], quality=effective_q)
        data = result.get("data", [])
        if not data:
            return None
        url = data[0].get("url")
        return url
    except Exception as e:
        logger.error(f"获取歌曲播放地址失败 id={song_id}: {e}")
        raise


def get_song_lyric(song_id: int) -> Dict[str, Any]:
    """获取歌词"""
    try:
        result = apis.track.GetTrackLyrics(song_id)
        return {
            "lrc": result.get("lrc", {}).get("lyric", ""),
            "tlyric": result.get("tlyric", {}).get("lyric", ""),
        }
    except Exception as e:
        logger.error(f"获取歌词失败 id={song_id}: {e}")
        raise


def get_playlist_detail(playlist_id: int) -> Dict[str, Any]:
    """获取歌单详情"""
    try:
        info = apis.playlist.GetPlaylistInfo(playlist_id)
        playlist = info.get("playlist", {})

        track_ids = playlist.get("trackIds", [])
        ids = [t["id"] for t in track_ids[:500]]

        songs = []
        if ids:
            for i in range(0, len(ids), 100):
                batch = ids[i:i+100]
                detail_result = apis.track.GetTrackDetail(batch)
                songs.extend([_format_song(s) for s in detail_result.get("songs", [])])

        return {
            "id": playlist.get("id"),
            "name": playlist.get("name"),
            "cover": playlist.get("coverImgUrl", ""),
            "creator": playlist.get("creator", {}).get("nickname", ""),
            "description": playlist.get("description", ""),
            "play_count": playlist.get("playCount", 0),
            "track_count": playlist.get("trackCount", 0),
            "songs": songs,
        }
    except Exception as e:
        logger.error(f"获取歌单详情失败 id={playlist_id}: {e}")
        raise


def get_toplist_songs(toplist_id: int, limit: int = 100) -> List[Dict[str, Any]]:
    """获取榜单歌曲"""
    try:
        playlist = get_playlist_detail(toplist_id)
        return playlist.get("songs", [])[:limit]
    except Exception as e:
        logger.error(f"获取榜单歌曲失败 id={toplist_id}: {e}")
        raise


def get_random_songs(count: int = 50, sources: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """从热门榜单随机抽取歌曲"""
    all_songs = []

    if sources is None:
        sources = list(TOPLIST_IDS.keys())

    for source in sources:
        toplist_id = TOPLIST_IDS.get(source)
        if toplist_id is None:
            continue
        try:
            songs = get_toplist_songs(toplist_id, limit=100)
            all_songs.extend(songs)
            logger.info(f"从榜单「{source}」获取 {len(songs)} 首歌曲")
        except Exception as e:
            logger.warning(f"获取榜单「{source}」失败: {e}")
            continue

    if not all_songs:
        return []

    # 去重
    seen = set()
    unique_songs = []
    for s in all_songs:
        if s["id"] not in seen:
            seen.add(s["id"])
            unique_songs.append(s)

    random.shuffle(unique_songs)
    return unique_songs[:count]


def _format_song(song: Dict[str, Any]) -> Dict[str, Any]:
    """格式化歌曲信息"""
    artists = song.get("ar", song.get("artists", []))
    album = song.get("al", song.get("album", {}))

    return {
        "id": song.get("id"),
        "name": song.get("name", ""),
        "artists": [{"id": a.get("id"), "name": a.get("name", "")} for a in artists],
        "artist_names": " / ".join([a.get("name", "") for a in artists]),
        "album": {
            "id": album.get("id"),
            "name": album.get("name", ""),
            "pic_url": album.get("picUrl", ""),
        },
        "duration": song.get("dt", song.get("duration", 0)),
        "duration_str": _format_duration(song.get("dt", song.get("duration", 0))),
        "cover": album.get("picUrl", ""),
        "fee": song.get("fee", 0),
        "url": None,
    }


def _format_duration(ms: int) -> str:
    """格式化时长"""
    if not ms:
        return "00:00"
    seconds = ms // 1000
    minutes = seconds // 60
    seconds = seconds % 60
    return f"{minutes:02d}:{seconds:02d}"
