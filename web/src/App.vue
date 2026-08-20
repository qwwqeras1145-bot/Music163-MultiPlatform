<template>
  <div id="app-layout">
    <!-- 顶部导航 -->
    <header class="app-header">
      <div class="header-inner">
        <div class="logo" @click="$router.push('/')">
          <span class="logo-icon">🎵</span>
          <span class="logo-text">网易云音乐多端下载</span>
        </div>
        <nav class="nav-menu">
          <router-link to="/" class="nav-item" active-class="active">
            <el-icon><Search /></el-icon> 搜索
          </router-link>
          <router-link to="/random" class="nav-item" active-class="active">
            <el-icon><MagicStick /></el-icon> 随机下载
          </router-link>
          <router-link to="/downloads" class="nav-item" active-class="active">
            <el-icon><Download /></el-icon> 下载中心
          </router-link>
          <router-link to="/admin" class="nav-item" active-class="active">
            <el-icon><Setting /></el-icon> 管理
          </router-link>
        </nav>
        <div class="header-actions">
          <el-button :icon="isDark ? Sunny : Moon" circle @click="toggleTheme" />
        </div>
      </div>
    </header>

    <!-- 主内容 -->
    <main class="app-main">
      <router-view />
    </main>

    <!-- 底部播放器 -->
    <MusicPlayer />
  </div>
</template>

<script setup>
import { ref, onMounted, provide } from 'vue'
import { Search, MagicStick, Download, Setting, Sunny, Moon } from '@element-plus/icons-vue'
import MusicPlayer from '@/components/MusicPlayer.vue'

const isDark = ref(false)

const toggleTheme = () => {
  isDark.value = !isDark.value
  document.body.className = isDark.value ? 'dark' : 'light'
  localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
}

onMounted(() => {
  const saved = localStorage.getItem('theme')
  if (saved === 'dark') {
    isDark.value = true
    document.body.className = 'dark'
  } else {
    document.body.className = 'light'
  }
})

// 全局播放状态
const currentSong = ref(null)
const playSong = (song) => {
  currentSong.value = song
}
provide('currentSong', currentSong)
provide('playSong', playSong)
</script>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: 200;
  background: var(--card-bg, #fff);
  border-bottom: 1px solid var(--border-color, #e4e7ed);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}
.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 20px;
  height: 60px;
  display: flex;
  align-items: center;
  gap: 24px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  flex-shrink: 0;
}
.logo-icon {
  font-size: 24px;
}
.logo-text {
  font-size: 16px;
  font-weight: 600;
  white-space: nowrap;
}
.nav-menu {
  display: flex;
  gap: 4px;
  flex: 1;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  text-decoration: none;
  color: var(--text-color, #606266);
  font-size: 14px;
  transition: all 0.2s;
}
.nav-item:hover {
  background: rgba(64, 158, 255, 0.1);
  color: #409eff;
}
.nav-item.active {
  background: #409eff;
  color: #fff;
}
.header-actions {
  flex-shrink: 0;
}
.app-main {
  min-height: calc(100vh - 60px);
}

@media (max-width: 768px) {
  .header-inner {
    padding: 0 12px;
    gap: 8px;
  }
  .logo-text {
    display: none;
  }
  .nav-item {
    padding: 6px 10px;
    font-size: 12px;
  }
  .nav-item span:not(.el-icon) {
    display: none;
  }
}
</style>
