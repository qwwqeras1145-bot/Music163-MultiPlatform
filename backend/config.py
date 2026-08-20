"""配置管理模块"""
import os
import yaml
from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel, Field


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 8000


class AppConfig(BaseModel):
    server: ServerConfig = Field(default_factory=ServerConfig)
    music_u: str = ""
    cache_dir: str = "/data/cache"
    download_dir: str = "/data/downloads"
    max_concurrent_downloads: int = 3
    log_level: str = "INFO"
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])


_config: Optional[AppConfig] = None
_config_path: Optional[Path] = None


def get_config_path() -> Path:
    global _config_path
    if _config_path is None:
        # 优先使用环境变量指定的配置路径
        env_path = os.environ.get("CONFIG_PATH")
        if env_path:
            _config_path = Path(env_path)
        else:
            _config_path = Path(__file__).parent / "config.yaml"
    return _config_path


def load_config() -> AppConfig:
    global _config
    path = get_config_path()

    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    else:
        data = {}

    _config = AppConfig(**data)

    # 环境变量覆盖
    env_music_u = os.environ.get("MUSIC_U")
    if env_music_u:
        _config.music_u = env_music_u

    env_port = os.environ.get("PORT")
    if env_port:
        _config.server.port = int(env_port)

    # 确保目录存在
    os.makedirs(_config.cache_dir, exist_ok=True)
    os.makedirs(_config.download_dir, exist_ok=True)

    return _config


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config


def save_config(config: AppConfig) -> None:
    global _config
    _config = config
    path = get_config_path()
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(config.model_dump(), f, allow_unicode=True, default_flow_style=False)
