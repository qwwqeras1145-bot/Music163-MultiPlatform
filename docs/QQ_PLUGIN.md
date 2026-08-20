# QQ 插件安装使用文档

本项目提供两种 QQ 插件：
1. **AstrBot 插件** - 基于 AstrBot 机器人框架
2. **OneBot 通用插件** - 兼容所有 OneBot v11 协议端（NapCat/Lagrange/LLOneBot/go-cqhttp 等）

---

## 一、AstrBot 插件

### 前置要求

- 已安装 [AstrBot](https://github.com/Soulter/AstrBot) v3.0+
- 已部署本项目的 API 服务

### 安装步骤

#### 方式一：插件商店安装（推荐）

1. 打开 AstrBot 管理面板
2. 进入「插件市场」
3. 搜索 `music163` 或 `网易云音乐`
4. 点击安装

#### 方式二：手动安装

1. 从下载中心下载 `astrbot_plugin_music163-v1.0.0.zip`
2. 解压到 AstrBot 插件目录：
   ```bash
   unzip astrbot_plugin_music163-v1.0.0.zip -d /path/to/astrbot/data/plugins/
   ```
3. 重启 AstrBot：
   ```bash
   python3 main.py restart
   ```

### 配置

在 AstrBot 管理面板 → 插件配置 → music163 中设置：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| api_base | API 服务地址 | http://localhost:8000/api |
| default_quality | 默认音质 | standard |
| music_u | MUSIC_U cookie（可选，无损音质） | 空 |
| max_search_results | 最大搜索结果数 | 10 |

### 指令列表

| 指令 | 说明 | 示例 |
|------|------|------|
| `/点歌 <关键词>` | 搜索并点歌 | `/点歌 晴天` |
| `/网易点歌 <关键词>` | 网易云音源点歌 | `/网易点歌 周杰伦` |
| `/搜索 <关键词>` | 搜索歌曲（返回列表选择） | `/搜索 林俊杰` |
| `/下载 <歌曲ID>` | 下载歌曲（发送文件） | `/下载 29732235` |
| `/随机歌曲 <数量>` | 随机推荐歌曲 | `/随机歌曲 10` |
| `/随机下载 <数量>` | 随机批量下载（打包发送） | `/随机下载 50` |
| `/歌词 <歌曲ID>` | 获取歌词 | `/歌词 29732235` |
| `/音乐帮助` | 查看帮助 | `/音乐帮助` |

### 使用示例

```
用户: /点歌 晴天
Bot: 🎵 为你找到以下歌曲：
     1. 晴天 - 周杰伦 (04:29)
     2. 晴天 - 周杰伦 (Live) (04:45)
     回复序号选择播放

用户: 1
Bot: [音乐卡片/语音消息] 晴天 - 周杰伦
     🔗 播放链接
     📥 下载链接
```

---

## 二、OneBot 通用插件

### 兼容平台

- ✅ NapCat (QQ NT)
- ✅ Lagrange.Core
- ✅ LLOneBot
- ✅ go-cqhttp
- ✅ 其他支持 OneBot v11 协议的 QQ 协议端

### 安装步骤

#### NapCat

1. 下载 `qq-plugin-music163-v1.0.0.zip`
2. 解压到 NapCat 插件目录：
   ```bash
   # NapCat 默认插件目录
   unzip qq-plugin-music163-v1.0.0.zip -d /path/to/NapCat/plugins/
   ```
3. 重启 NapCat

#### Lagrange.Core

```bash
unzip qq-plugin-music163-v1.0.0.zip -d /path/to/Lagrange/app/plugins/
# 重启 Lagrange
```

#### LLOneBot

```bash
unzip qq-plugin-music163-v1.0.0.zip -d /path/to/LLOneBot/plugins/
# 重启 LLOneBot
```

#### go-cqhttp

```bash
unzip qq-plugin-music163-v1.0.0.zip -d /path/to/go-cqhttp/plugins/
# 重启 go-cqhttp
```

### 配置文件

插件目录下的 `config.json`：

```json
{
  "api_base": "http://your-server:8000/api",
  "default_quality": "standard",
  "music_u": "",
  "trigger_prefix": "",
  "admin_qq": ["123456789"],
  "max_search_results": 10
}
```

| 配置项 | 说明 |
|--------|------|
| api_base | API 服务地址 |
| default_quality | 默认音质 |
| music_u | MUSIC_U cookie（可选） |
| trigger_prefix | 指令前缀（如设置为 `.`，则指令为 `.点歌`） |
| admin_qq | 管理员 QQ 号列表（可使用管理指令） |
| max_search_results | 最大搜索结果数 |

### 指令列表

| 指令 | 说明 | 示例 |
|------|------|------|
| `点歌 <关键词>` | 搜索并点歌 | `点歌 晴天` |
| `网易点歌 <关键词>` | 网易云音源点歌 | `网易点歌 周杰伦` |
| `搜歌 <关键词>` | 搜索歌曲 | `搜歌 林俊杰` |
| `下载 <歌曲ID>` | 下载歌曲（发送文件） | `下载 29732235` |
| `随机歌曲` | 随机推荐 5 首 | `随机歌曲` |
| `随机歌曲 <数量>` | 随机推荐指定数量 | `随机歌曲 20` |
| `随机下载 <数量>` | 随机批量下载 | `随机下载 50` |
| `歌词 <歌曲ID>` | 获取歌词 | `歌词 29732235` |
| `音乐帮助` | 查看帮助 | `音乐帮助` |

### 管理指令（仅 admin_qq 可用）

| 指令 | 说明 |
|------|------|
| `音乐状态` | 查看 API 服务状态 |
| `音乐设置 api <地址>` | 设置 API 地址 |
| `音乐设置 quality <音质>` | 设置默认音质 |
| `音乐清除缓存` | 清除服务器缓存 |

---

## 三、常见问题

### Q: 插件安装后不响应指令？

A: 
1. 检查 QQ 协议端是否正常运行
2. 检查插件是否正确放置到插件目录
3. 查看插件日志是否有报错
4. 确认 API 服务可访问：`curl http://your-server:8000/api/health`

### Q: 点歌后没有音乐消息？

A:
1. 检查 API 服务是否正常返回播放地址
2. 部分 QQ 协议端需要配置语音发送能力
3. NapCat 需要启用「语音消息」功能

### Q: 下载的歌曲发送失败？

A:
1. 检查文件大小是否超过 QQ 协议端限制（通常 100MB）
2. 无损 FLAC 文件较大，建议使用标准音质
3. 检查 API 服务的下载接口是否正常

### Q: 如何获取无损音质？

A:
1. 在插件配置中设置 `music_u`（网易云 VIP 账号 cookie）
2. 或在 API 服务端配置 `music_u`
3. 配置后使用 `下载 <ID> lossless` 或在指令中指定音质

### Q: 支持群聊和私聊吗？

A: 支持。插件同时响应群聊和私聊消息。群聊中建议使用指令前缀避免误触发。

### Q: 如何限制只有特定群可以使用？

A: 在配置文件中添加 `allowed_groups` 字段：
```json
{
  "allowed_groups": ["123456", "789012"],
  "blocked_groups": []
}
```

---

## 四、开发说明

插件基于 OneBot v11 协议开发，使用 HTTP/WebSocket 与 QQ 协议端通信。

### 消息类型支持

| 消息类型 | 支持 | 说明 |
|----------|------|------|
| 纯文本 | ✅ | 搜索结果、帮助信息 |
| 图片 | ✅ | 歌曲封面、歌单封面 |
| 语音 | ✅ | 点歌播放（需协议端支持） |
| 文件 | ✅ | 歌曲下载、ZIP 打包 |
| 合并转发 | ✅ | 长搜索结果列表 |
| 音乐卡片 | ⚠️ | 部分协议端支持 |

### 事件响应

- 群消息事件
- 私聊消息事件
- 指令交互（等待用户回复选择序号）
