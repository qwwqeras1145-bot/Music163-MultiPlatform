# 🎵 网易云音乐多端下载系统 (Music163 MultiPlatform)

> 参考 [Music163bot-Go](https://github.com/XiaoMengXinX/Music163bot-Go) 开发的网易云音乐多端下载/播放系统，支持 Web、Windows、Linux、Android、QQ 插件等多平台。

**⚠️ 免责声明：本项目仅供学习研究使用，音乐版权归网易云音乐所有，请勿用于商业用途。**

---

## ✨ 功能特性

- 🔍 **歌曲搜索**：支持关键词搜索，返回歌曲名、歌手、专辑、时长、封面
- ▶️ **在线播放**：Web 端内置 HTML5 播放器，支持播放/暂停/进度/音量/歌词
- ⬇️ **单曲下载**：流式下载到用户本地设备，支持标准/较高/极高/无损 FLAC
- 📦 **歌单批量下载**：异步打包 ZIP，下载到本地，临时文件 30 分钟自动清理
- 🎲 **随机批量下载**：从网易云热门榜单（飙升榜/新歌榜/热歌榜/原创榜等）随机抽取指定数量歌曲
- 🔐 **可选登录**：未登录可用标准音质，配置 MUSIC_U 后解锁无损音质
- 💾 **智能缓存**：临时缓存加速重复下载，最大 2GB，24 小时自动过期
- 📱 **多端支持**：Web / Windows EXE / Linux 图形化 / Linux CLI / Android APK / QQ 插件
- 🤖 **QQ 插件**：支持 AstrBot 框架和 OneBot 通用协议（NapCat/Lagrange/LLOneBot 等）
- 🎨 **现代化 UI**：Vue3 + Element Plus，深色/浅色主题，响应式布局
- 🐳 **Docker 部署**：一键 docker-compose 部署，Nginx 反向代理

---

## 🖥️ 支持平台

| 平台 | 格式 | 状态 | 说明 |
|------|------|------|------|
| Web 网页 | - | ✅ 可用 | 在线搜索/播放/下载，管理后台 |
| Windows | .exe | 📦 占位 | 图形化桌面客户端 |
| Linux 图形化 | .AppImage / .deb | 📦 占位 | GTK 图形界面 |
| Linux 命令行 | .tar.gz | 📦 占位 | CLI 工具，适合服务器 |
| Android | .apk | 📦 占位 | 手机客户端 |
| QQ 插件 (AstrBot) | .zip | 📦 占位 | AstrBot 框架插件 |
| QQ 插件 (OneBot) | .zip | 📦 占位 | 通用 OneBot 协议兼容 |

> 客户端安装包托管在服务器 `/downloads/` 目录，当前为占位文件，后续开发完成后替换。

---

## 🛠️ 技术栈

- **后端**：Python 3.10+ / FastAPI / [pyncm](https://github.com/kitUIN/pyncm) / uvicorn
- **前端**：Vue 3 / Vite / Element Plus / Vue Router / Axios
- **部署**：Docker / Docker Compose / Nginx
- **异步任务**：asyncio 内存队列（不依赖 Redis）

---

## 🚀 快速开始

### 方式一：Docker 一键部署（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/your-username/Music163-MultiPlatform.git
cd Music163-MultiPlatform

# 2. 配置（可选，配置 MUSIC_U 可解锁无损音质）
cp backend/config.example.yaml backend/config.yaml
# 编辑 backend/config.yaml，填入 music_u

# 3. 构建前端（如未构建）
cd web && npm install && npm run build && cd ..

# 4. 启动服务
cd deploy
docker compose up -d --build

# 5. 访问
# http://localhost  (Web 界面)
# http://localhost/api/docs  (API 文档)
```

### 方式二：本地开发

```bash
# 后端
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000

# 前端（另开终端）
cd web
npm install
npm run dev  # http://localhost:5173
```

### 方式三：服务器部署

详见 [docs/DEPLOY.md](docs/DEPLOY.md)

---

## ⚙️ 配置说明

配置文件：`backend/config.yaml`（复制自 `config.example.yaml`）

| 字段 | 说明 | 默认值 |
|------|------|--------|
| `server.host` | 监听地址 | 0.0.0.0 |
| `server.port` | 监听端口 | 8000 |
| `music_u` | 网易云 VIP 账号 cookie（可选，配置后可无损下载） | 空 |
| `cache_dir` | 临时缓存目录 | ./data/cache |
| `download_dir` | 客户端安装包目录 | ./data/downloads |
| `max_concurrent_downloads` | 最大并发下载数 | 3 |
| `log_level` | 日志级别 | INFO |
| `cors_origins` | CORS 允许来源 | ["*"] |

### 获取 MUSIC_U

1. 浏览器访问 https://music.163.com 并登录
2. 按 F12 打开开发者工具 → Application → Cookies → https://music.163.com
3. 找到 `MUSIC_U`，复制其值

---

## 📡 API 文档

主要 API 接口：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/search?keyword=xxx&limit=20` | 歌曲搜索 |
| GET | `/api/song/{id}` | 歌曲详情 |
| GET | `/api/song/{id}/url?quality=standard` | 获取播放地址 |
| GET | `/api/song/{id}/lyric` | 获取歌词 |
| GET | `/api/song/{id}/download?quality=standard` | 下载歌曲（流式） |
| GET | `/api/playlist/{id}` | 歌单详情 |
| POST | `/api/playlist/{id}/download` | 歌单批量下载（异步） |
| GET | `/api/random?count=50` | 随机获取热门歌曲 |
| POST | `/api/random/download` | 随机批量下载（异步） |
| GET | `/api/task/{task_id}` | 查询任务进度 |
| GET | `/api/task/{task_id}/download` | 下载任务 ZIP |
| GET | `/api/downloads` | 下载历史 |
| GET | `/api/stats` | 服务状态统计 |
| GET | `/api/auth/status` | 登录状态 |
| POST | `/api/auth/logout` | 退出登录 |
| GET/PUT | `/api/config` | 获取/修改配置 |
| DELETE | `/api/cache` | 清除缓存 |
| GET | `/api/toplists` | 榜单列表 |

完整 API 文档详见 [docs/API.md](docs/API.md)

---

## 📱 各端客户端使用说明

### Web 端
直接访问部署地址即可使用，包含搜索、播放、下载、随机批量下载、管理后台等功能。

### Windows / Linux / Android 客户端
从下载中心页面下载对应安装包，安装后即可使用。客户端默认连接部署的服务器 API。

### Linux 命令行版
详见 [docs/CLI.md](docs/CLI.md)

### QQ 插件
详见 [docs/QQ_PLUGIN.md](docs/QQ_PLUGIN.md)

---

## 🤖 QQ 插件安装说明

### AstrBot 插件
1. 在 AstrBot 管理面板 → 插件商店搜索 `music163` 安装
2. 或手动下载插件包解压到 `data/plugins/` 目录
3. 配置 API 服务地址
4. 重启 AstrBot
5. 指令：`/点歌 歌曲名`、`/随机歌曲 50`、`/下载歌曲 ID`

### OneBot 通用插件
兼容 NapCat、Lagrange.Core、LLOneBot、go-cqhttp 等所有 OneBot v11 协议端。
指令：`点歌 歌曲名`、`网易点歌 关键词`、`随机歌曲`、`下载 ID`

详见 [docs/QQ_PLUGIN.md](docs/QQ_PLUGIN.md)

---

## ❓ 常见问题 FAQ

**Q: 为什么下载的是 m4a 格式而不是 mp3？**
A: 网易云标准音质返回 m4a 格式，无损音质返回 flac。这是网易云 API 的原始格式。

**Q: 未登录能下载无损音质吗？**
A: 不能。未登录仅可用标准音质。配置 MUSIC_U（VIP 账号）后可解锁无损 FLAC。

**Q: 下载的文件存在服务器上吗？**
A: 不。音乐文件直接流式下载到用户本地设备，服务器不持久化存储音乐文件。批量下载的 ZIP 仅临时保留 30 分钟。

**Q: 缓存会占满磁盘吗？**
A: 不会。缓存最大 2GB，超过后自动 LRU 淘汰；缓存文件 24 小时后自动过期删除。

**Q: 支持哪些榜单的随机下载？**
A: 支持飙升榜、新歌榜、热歌榜、原创榜、电音榜、说唱榜、古典榜、民谣榜、摇滚榜。

---

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE)

---

## 🙏 致谢

- [pyncm](https://github.com/kitUIN/pyncm) - 网易云音乐 Python API
- [Music163bot-Go](https://github.com/XiaoMengXinX/Music163bot-Go) - 参考项目
- [NeteaseCloudMusicApi](https://github.com/Binaryify/NeteaseCloudMusicApi) - API 参考
- [AstrBot](https://github.com/Soulter/AstrBot) - QQ 机器人框架
