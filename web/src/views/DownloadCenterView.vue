<template>
  <div class="page-container">
    <div class="card">
      <h2 style="margin-bottom:8px;">📥 客户端下载中心</h2>
      <p style="color:#909399;margin-bottom:8px;">支持多平台客户端下载，随时随地享受音乐</p>
      <p style="color:#e6a23c;font-size:12px;">⚠️ 本项目仅供学习研究使用，音乐版权归网易云音乐所有</p>
    </div>

    <el-row :gutter="16">
      <el-col :xs="24" :sm="12" :md="8" v-for="client in clients" :key="client.id">
        <div class="client-card">
          <div class="client-icon">{{ client.icon }}</div>
          <div class="client-name">{{ client.name }}</div>
          <div class="client-desc">{{ client.desc }}</div>
          <div class="client-meta">
            <el-tag size="small" type="info">v{{ client.version }}</el-tag>
            <el-tag size="small" type="success" style="margin-left:4px;">{{ client.size }}</el-tag>
          </div>
          <div class="client-meta" style="font-size:11px;color:#c0c4cc;">
            更新于 {{ client.updateDate }}
          </div>
          <el-button
            type="primary"
            :icon="Download"
            style="width:100%;margin-top:8px;"
            @click="downloadClient(client)"
          >
            {{ client.buttonText }}
          </el-button>
          <el-button
            v-if="client.hasDoc"
            :icon="Document"
            plain
            style="width:100%;margin-top:8px;"
            @click="showDoc(client)"
          >
            安装说明
          </el-button>
        </div>
      </el-col>
    </el-row>

    <!-- 安装说明对话框 -->
    <el-dialog v-model="docDialog" :title="docTitle" width="600px">
      <div v-html="docContent" class="doc-content"></div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Download, Document } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const clients = [
  {
    id: 'android',
    name: 'Android 版',
    icon: '📱',
    desc: '安卓手机客户端，支持在线播放、下载、歌单管理',
    version: '1.0.0',
    size: '15.2 MB',
    updateDate: '2026-08-20',
    buttonText: '下载 APK',
    fileName: 'music163-android-v1.0.0.apk',
    hasDoc: false,
  },
  {
    id: 'windows',
    name: 'Windows 版',
    icon: '🪟',
    desc: 'Windows 桌面客户端，图形化界面，支持无损下载',
    version: '1.0.0',
    size: '42.8 MB',
    updateDate: '2026-08-20',
    buttonText: '下载 EXE',
    fileName: 'music163-windows-v1.0.0.exe',
    hasDoc: false,
  },
  {
    id: 'linux-gui',
    name: 'Linux 图形化版',
    icon: '🐧',
    desc: 'Linux 桌面客户端，GTK 图形界面，支持 .deb / .AppImage',
    version: '1.0.0',
    size: '38.5 MB',
    updateDate: '2026-08-20',
    buttonText: '下载 AppImage',
    fileName: 'music163-linux-gui-v1.0.0.AppImage',
    hasDoc: true,
    doc: `<h3>Linux 图形化版安装说明</h3>
<p><strong>方式一：AppImage（推荐）</strong></p>
<pre>chmod +x music163-linux-gui-v1.0.0.AppImage
./music163-linux-gui-v1.0.0.AppImage</pre>
<p><strong>方式二：deb 包</strong></p>
<pre>sudo dpkg -i music163-linux-gui-v1.0.0.deb
sudo apt-get install -f</pre>
<p>运行前请确保已安装 <code>libgtk-3-0</code>、<code>libwebkit2gtk-4.0-37</code> 等依赖。</p>`,
  },
  {
    id: 'linux-cli',
    name: 'Linux 命令行版',
    icon: '⌨️',
    desc: 'Linux 命令行工具，支持搜索、下载、批量操作，适合服务器使用',
    version: '1.0.0',
    size: '8.3 MB',
    updateDate: '2026-08-20',
    buttonText: '下载 CLI',
    fileName: 'music163-linux-cli-v1.0.0.tar.gz',
    hasDoc: true,
    doc: `<h3>Linux 命令行版使用说明</h3>
<p><strong>安装：</strong></p>
<pre>tar -xzf music163-linux-cli-v1.0.0.tar.gz
cd music163-cli
sudo make install</pre>
<p><strong>常用命令：</strong></p>
<pre># 搜索歌曲
music163 search "周杰伦" -l 20

# 下载单曲
music163 download 29732235 -q lossless

# 下载歌单
music163 playlist 123456 -o ./music

# 随机下载50首
music163 random -c 50

# 配置 MUSIC_U
music163 config --music-u "your_cookie"</pre>`,
  },
  {
    id: 'astrbot',
    name: 'AstrBot 插件版',
    icon: '🤖',
    desc: 'AstrBot 机器人框架插件，支持 QQ/微信/Discord 点歌',
    version: '1.0.0',
    size: '12.6 KB',
    updateDate: '2026-08-20',
    buttonText: '下载插件包',
    fileName: 'astrbot_plugin_music163-v1.0.0.zip',
    hasDoc: true,
    doc: `<h3>AstrBot 插件安装说明</h3>
<p><strong>前置要求：</strong>已安装 AstrBot 框架（v3.0+）</p>
<p><strong>安装步骤：</strong></p>
<pre># 方式一：插件商店安装
# 在 AstrBot 管理面板 → 插件商店 搜索 "music163" 安装

# 方式二：手动安装
# 1. 下载插件包并解压
unzip astrbot_plugin_music163-v1.0.0.zip -d ./data/plugins/

# 2. 重启 AstrBot
python3 main.py restart</pre>
<p><strong>使用命令：</strong></p>
<pre>/点歌 歌曲名    # 搜索并点歌
/网易点歌 关键词  # 网易云音源点歌
/随机歌曲 50     # 随机推荐歌曲
/下载歌曲 ID     # 下载指定歌曲</pre>
<p><strong>配置：</strong>在插件配置中设置 API 地址和 MUSIC_U（可选，用于无损音质）</p>`,
  },
  {
    id: 'qq-plugin',
    name: 'QQ 插件通用版',
    icon: '💬',
    desc: 'OneBot 兼容插件，支持 NapCat/Lagrange/LLOneBot 等所有 QQ 协议端',
    version: '1.0.0',
    size: '15.8 KB',
    updateDate: '2026-08-20',
    buttonText: '下载插件包',
    fileName: 'qq-plugin-music163-v1.0.0.zip',
    hasDoc: true,
    doc: `<h3>QQ 插件通用版安装说明</h3>
<p><strong>兼容平台：</strong>NapCat、Lagrange.Core、LLOneBot、go-cqhttp 等所有 OneBot v11 协议端</p>
<p><strong>安装步骤（以 NapCat 为例）：</strong></p>
<pre># 1. 下载插件包
unzip qq-plugin-music163-v1.0.0.zip

# 2. 将插件放入对应目录
# NapCat: ./plugins/
# Lagrange: ./app/plugins/
# LLOneBot: ./plugins/

# 3. 重启 QQ 协议端</pre>
<p><strong>使用命令：</strong></p>
<pre>点歌 歌曲名          # 搜索点歌
网易点歌 关键词       # 网易云音源
随机歌曲             # 随机推荐
下载 歌曲ID          # 下载歌曲
音乐帮助             # 查看帮助</pre>
<p><strong>配置文件：</strong>编辑 <code>config.json</code> 设置 API 服务地址</p>
<pre>{
  "api_base": "http://your-server:8000/api",
  "default_quality": "standard",
  "music_u": ""
}</pre>`,
  },
]

const docDialog = ref(false)
const docTitle = ref('')
const docContent = ref('')

const downloadClient = (client) => {
  const url = `/downloads/${client.fileName}`
  window.open(url, '_blank')
  ElMessage.info(`开始下载 ${client.name}`)
}

const showDoc = (client) => {
  docTitle.value = `${client.name} - 安装说明`
  docContent.value = client.doc || ''
  docDialog.value = true
}
</script>

<style scoped>
.doc-content {
  font-size: 14px;
  line-height: 1.8;
}
.doc-content h3 {
  margin: 12px 0 8px;
}
.doc-content pre {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  font-size: 13px;
}
.doc-content code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}
</style>
