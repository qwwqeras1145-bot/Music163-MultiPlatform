# Linux 命令行版使用说明

> 命令行客户端当前为占位版本，以下为设计规范和使用说明，后续开发完成后按此规范实现。

## 安装

### 方式一：下载预编译二进制

从下载中心下载 `music163-linux-cli-v1.0.0.tar.gz`：

```bash
tar -xzf music163-linux-cli-v1.0.0.tar.gz
cd music163-cli
sudo make install
# 或直接复制二进制
sudo cp music163 /usr/local/bin/
```

### 方式二：从源码编译

```bash
git clone https://github.com/your-username/Music163-MultiPlatform.git
cd Music163-MultiPlatform/cli
make
sudo make install
```

---

## 配置

首次使用前配置 API 服务地址：

```bash
music163 config --api-base http://your-server:8000/api
```

配置 MUSIC_U（可选，用于无损音质）：

```bash
music163 config --music-u "your_music_u_cookie"
```

查看配置：

```bash
music163 config --list
```

配置文件位置：`~/.config/music163/config.yaml`

---

## 命令列表

### 搜索歌曲

```bash
music163 search <关键词> [选项]

选项：
  -l, --limit <数量>    返回数量，默认 20
  -o, --offset <偏移>   偏移量，默认 0
  -j, --json            以 JSON 格式输出

示例：
  music163 search 周杰伦 -l 10
  music163 search "晴天" --json
```

### 播放歌曲

```bash
music163 play <歌曲ID> [选项]

选项：
  -q, --quality <音质>   音质：standard/higher/exhigh/lossless

示例：
  music163 play 29732235
  music163 play 29732235 -q lossless
```

### 下载歌曲

```bash
music163 download <歌曲ID> [选项]

选项：
  -q, --quality <音质>   音质，默认 standard
  -o, --output <路径>    输出目录，默认当前目录
  -f, --filename <名称>  自定义文件名

示例：
  music163 download 29732235
  music163 download 29732235 -q lossless -o ~/Music
```

### 下载歌单

```bash
music163 playlist <歌单ID> [选项]

选项：
  -q, --quality <音质>   音质，默认 standard
  -o, --output <路径>    输出目录
  -z, --zip              打包为 ZIP 下载

示例：
  music163 playlist 3778678 -o ~/Music/热歌榜
  music163 playlist 123456 -q lossless --zip
```

### 随机下载

```bash
music163 random [选项]

选项：
  -c, --count <数量>     下载数量，默认 50
  -s, --sources <榜单>   榜单来源，逗号分隔，如 "热歌榜,新歌榜"
  -q, --quality <音质>   音质，默认 standard
  -z, --zip              打包为 ZIP 下载
  -o, --output <路径>    输出目录

示例：
  music163 random -c 50
  music163 random -c 100 -s "热歌榜,飙升榜" -q exhigh --zip
```

### 查看榜单

```bash
music163 toplist [选项]

选项：
  --list           列出所有支持的榜单
  --songs <榜单名>  查看榜单歌曲

示例：
  music163 toplist --list
  music163 toplist --songs 热歌榜
```

### 查看歌词

```bash
music163 lyric <歌曲ID>

示例：
  music163 lyric 29732235
```

### 服务状态

```bash
music163 status
# 显示 API 服务状态、登录状态、缓存大小等
```

### 登录/退出

```bash
music163 login <MUSIC_U>
music163 logout
```

---

## 输出格式

默认输出表格格式：

```
$ music163 search 周杰伦 -l 3
ID         名称              歌手          时长
29732235   晴天              周杰伦        04:29
210049     布拉格广场        蔡依林/周杰伦  04:54
5257138    屋顶              周杰伦/温岚    05:04
```

使用 `--json` 输出 JSON：

```bash
music163 search 周杰伦 --json | jq .
```

---

## 退出码

| 退出码 | 说明 |
|--------|------|
| 0 | 成功 |
| 1 | 通用错误 |
| 2 | 参数错误 |
| 3 | 网络错误 |
| 4 | API 服务不可用 |
| 5 | 需要登录（请求无损音质但未登录） |

---

## 环境变量

| 变量 | 说明 |
|------|------|
| MUSIC163_API_BASE | API 服务地址 |
| MUSIC163_MUSIC_U | MUSIC_U cookie |
| MUSIC163_QUALITY | 默认音质 |
| MUSIC163_OUTPUT | 默认输出目录 |

---

## 示例脚本

### 批量下载搜索结果

```bash
#!/bin/bash
# 搜索并下载前10首
music163 search "周杰伦" -l 10 --json | jq -r '.[].id' | while read id; do
    music163 download "$id" -q standard -o ~/Music/周杰伦
done
```

### 每日随机下载

```bash
#!/bin/bash
# 添加到 crontab: 0 8 * * * /path/to/daily_random.sh
music163 random -c 20 -q standard -o ~/Music/每日推荐 --zip
```
