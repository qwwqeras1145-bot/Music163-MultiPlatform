# API 接口文档

基础地址：`http://your-server/api`

所有接口返回 JSON 格式，统一包含 `code` 字段（200 表示成功）。

---

## 1. 歌曲搜索

**GET** `/api/search`

搜索歌曲，无需登录。

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| keyword | string | 是 | 搜索关键词 |
| limit | int | 否 | 返回数量，默认 20 |
| offset | int | 否 | 偏移量，默认 0 |

### 请求示例

```
GET /api/search?keyword=周杰伦&limit=10
```

### 响应示例

```json
{
  "code": 200,
  "keyword": "周杰伦",
  "count": 10,
  "songs": [
    {
      "id": 29732235,
      "name": "晴天",
      "artists": [{"id": 6452, "name": "周杰伦"}],
      "artist_names": "周杰伦",
      "album": {"id": 123, "name": "叶惠美", "pic_url": "https://..."},
      "duration": 269000,
      "duration_str": "04:29",
      "cover": "https://...",
      "fee": 0
    }
  ]
}
```

---

## 2. 歌曲详情

**GET** `/api/song/{id}`

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | int | 是 | 歌曲 ID |

### 响应示例

```json
{
  "code": 200,
  "song": {"id": 29732235, "name": "晴天", "...": "..."}
}
```

---

## 3. 获取播放地址

**GET** `/api/song/{id}/url`

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | int | 是 | 歌曲 ID |
| quality | string | 否 | 音质：standard/higher/exhigh/lossless，默认 standard |

> 未登录时请求 higher/exhigh/lossless 会自动降级到 standard。

### 响应示例

```json
{
  "code": 200,
  "song_id": 29732235,
  "quality": "standard",
  "requested_quality": "exhigh",
  "degraded": true,
  "url": "http://m701.music.126.net/..."
}
```

---

## 4. 获取歌词

**GET** `/api/song/{id}/lyric`

### 响应示例

```json
{
  "code": 200,
  "song_id": 29732235,
  "lrc": "[00:00.00]晴天 - 周杰伦\n[00:05.00]词：周杰伦...",
  "tlyric": ""
}
```

---

## 5. 下载歌曲

**GET** `/api/song/{id}/download`

流式返回音乐文件，直接下载到用户本地。服务器不持久化存储。

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | int | 是 | 歌曲 ID |
| quality | string | 否 | 音质，默认 standard |

### 响应

- Content-Type: `audio/mpeg` 或 `audio/flac`
- Content-Disposition: `attachment; filename="xxx.m4a"`
- 响应体为二进制音频流

---

## 6. 歌单详情

**GET** `/api/playlist/{id}`

### 响应示例

```json
{
  "code": 200,
  "playlist": {
    "id": 3778678,
    "name": "热歌榜",
    "cover": "https://...",
    "creator": "网易云音乐",
    "track_count": 200,
    "songs": [{"id": 123, "name": "...", "...": "..."}]
  }
}
```

---

## 7. 歌单批量下载

**POST** `/api/playlist/{id}/download`

创建异步下载任务，后台下载所有歌曲并打包 ZIP。ZIP 临时保留 30 分钟。

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | int (path) | 是 | 歌单 ID |
| quality | string (query) | 否 | 音质，默认 standard |

### 响应示例

```json
{
  "code": 200,
  "task_id": "a1b2c3d4",
  "total": 100,
  "message": "批量下载任务已创建"
}
```

---

## 8. 随机获取热门歌曲

**GET** `/api/random`

从热门榜单随机抽取歌曲。

### 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| count | int | 否 | 抽取数量，默认 50 |
| sources | string | 否 | 榜单来源，逗号分隔，如 "热歌榜,新歌榜"，为空则全部榜单 |

### 响应示例

```json
{
  "code": 200,
  "count": 50,
  "requested_count": 50,
  "sources": ["飙升榜", "新歌榜", "热歌榜", "..."],
  "songs": [{"id": 123, "name": "...", "...": "..."}]
}
```

---

## 9. 随机批量下载

**POST** `/api/random/download`

### 请求体

```json
{
  "count": 50,
  "sources": ["热歌榜", "新歌榜"],
  "quality": "standard"
}
```

### 响应示例

```json
{
  "code": 200,
  "task_id": "e5f6g7h8",
  "total": 50,
  "message": "随机下载任务已创建"
}
```

---

## 10. 查询任务进度

**GET** `/api/task/{task_id}`

### 响应示例

```json
{
  "code": 200,
  "task": {
    "task_id": "a1b2c3d4",
    "task_type": "random",
    "name": "随机下载50首",
    "status": "completed",
    "total": 50,
    "completed": 48,
    "failed": 2,
    "progress": 96,
    "zip_ready": true,
    "zip_size": 157286400,
    "zip_size_str": "150.00 MB",
    "items": [{"song_id": 123, "song_name": "...", "status": "completed", "...": "..."}]
  }
}
```

---

## 11. 下载任务 ZIP

**GET** `/api/task/{task_id}/download`

下载任务打包好的 ZIP 文件。ZIP 临时保留 30 分钟，过期后返回 400。

### 响应

- Content-Type: `application/zip`
- Content-Disposition: `attachment; filename="xxx.zip"`

---

## 12. 下载历史

**GET** `/api/downloads`

返回最近 100 条下载记录（仅元数据，不包含文件）。

---

## 13. 服务状态统计

**GET** `/api/stats`

### 响应示例

```json
{
  "code": 200,
  "stats": {
    "uptime": 3600,
    "uptime_str": "1小时0分钟",
    "cache_size": "12.50 MB",
    "cache_size_bytes": 13107200,
    "cache_file_count": 25,
    "cache_max_size": "2 GB",
    "cache_expire": "24 小时",
    "download_total": 100,
    "active_tasks": 0,
    "memory_usage_mb": 128.5,
    "logged_in": false,
    "nickname": ""
  }
}
```

---

## 14. 认证接口

### 获取登录状态

**GET** `/api/auth/status`

```json
{
  "code": 200,
  "logged_in": false,
  "nickname": "",
  "user_id": null,
  "available_qualities": ["standard"]
}
```

### 退出登录

**POST** `/api/auth/logout`

清除 MUSIC_U，恢复匿名模式。

---

## 15. 配置接口

### 获取配置

**GET** `/api/config`

### 修改配置

**PUT** `/api/config`

请求体：

```json
{
  "music_u": "your_cookie_here",
  "port": 8000,
  "max_concurrent_downloads": 5,
  "cache_dir": "./data/cache"
}
```

更新 MUSIC_U 后自动验证登录有效性，返回 `login_result`。

---

## 16. 缓存管理

**DELETE** `/api/cache`

清除所有临时缓存文件。

```json
{
  "code": 200,
  "message": "已清除 25 个缓存文件，释放空间 12.50 MB",
  "deleted_files": 25,
  "freed_bytes": 13107200
}
```

---

## 17. 榜单列表

**GET** `/api/toplists`

```json
{
  "code": 200,
  "toplists": [
    {"name": "飙升榜", "id": 19723756},
    {"name": "新歌榜", "id": 3779629},
    {"name": "热歌榜", "id": 3778678}
  ]
}
```

---

## 18. 健康检查

**GET** `/api/health`

```json
{"code": 200, "status": "ok", "version": "1.0.0"}
```

---

## 错误码

| HTTP 状态码 | 说明 |
|-------------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

错误响应格式：

```json
{"detail": "错误描述"}
```
