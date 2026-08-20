<template>
  <div class="page-container">
    <h2 style="margin-bottom:16px;">⚙️ 管理后台</h2>

    <!-- 服务状态 -->
    <div class="card">
      <h3 style="margin-bottom:16px;">📊 服务状态</h3>
      <el-row :gutter="16">
        <el-col :xs="12" :sm="6">
          <div class="stat-box">
            <div class="stat-value">{{ stats.uptime_str || '-' }}</div>
            <div class="stat-label">运行时长</div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-box">
            <div class="stat-value">{{ stats.cache_size || '0 B' }}</div>
            <div class="stat-label">缓存大小（最大2GB）</div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-box">
            <div class="stat-value">{{ stats.download_total || 0 }}</div>
            <div class="stat-label">下载总数</div>
          </div>
        </el-col>
        <el-col :xs="12" :sm="6">
          <div class="stat-box">
            <div class="stat-value">{{ stats.memory_usage_mb || 0 }} MB</div>
            <div class="stat-label">内存占用</div>
          </div>
        </el-col>
      </el-row>
      <el-button :icon="Refresh" style="margin-top:12px;" @click="loadAll">刷新</el-button>
    </div>

    <el-row :gutter="16">
      <!-- 账号设置 -->
      <el-col :xs="24" :md="12">
        <div class="card">
          <h3 style="margin-bottom:16px;">👤 账号设置</h3>

          <!-- 登录状态 -->
          <div class="login-status" :class="{ logged: authStatus.logged_in }">
            <el-icon :size="20" :color="authStatus.logged_in ? '#67c23a' : '#e6a23c'">
              <component :is="authStatus.logged_in ? 'CircleCheck' : 'Warning'" />
            </el-icon>
            <div>
              <strong>{{ authStatus.logged_in ? '已登录' : '未登录' }}</strong>
              <span v-if="authStatus.logged_in && authStatus.nickname" style="margin-left:8px;color:#909399;">
                {{ authStatus.nickname }}
              </span>
            </div>
          </div>

          <!-- 音质说明 -->
          <el-alert
            :title="authStatus.logged_in ? '已登录，可用全部音质（标准/较高/极高/无损FLAC）' : '未登录，仅可用标准音质。配置MUSIC_U后可解锁无损音质'"
            :type="authStatus.logged_in ? 'success' : 'warning'"
            :closable="false"
            style="margin:12px 0;"
            show-icon
          />

          <!-- MUSIC_U 输入 -->
          <el-form label-width="100px" size="small">
            <el-form-item label="MUSIC_U">
              <el-input
                v-model="configForm.music_u"
                type="textarea"
                :rows="3"
                placeholder="粘贴网易云音乐 MUSIC_U cookie（登录后可获取无损音质）"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="Check" @click="saveConfig" :loading="saving">
                保存并登录
              </el-button>
              <el-button
                v-if="authStatus.logged_in"
                type="danger"
                :icon="SwitchButton"
                @click="doLogout"
              >
                退出登录
              </el-button>
            </el-form-item>
          </el-form>
          <p style="font-size:12px;color:#909399;">
            获取方式：浏览器登录 music.163.com → F12开发者工具 → Application → Cookies → 复制 MUSIC_U 值
          </p>
        </div>
      </el-col>

      <!-- 缓存管理 -->
      <el-col :xs="24" :md="12">
        <div class="card">
          <h3 style="margin-bottom:16px;">🗑️ 缓存管理</h3>
          <p>缓存文件数：<strong>{{ stats.cache_file_count || 0 }}</strong></p>
          <p>缓存大小：<strong>{{ stats.cache_size || '0 B' }}</strong> / 2 GB</p>
          <p style="color:#909399;font-size:13px;">缓存为临时文件，24小时自动过期，用于加速重复下载</p>
          <el-button
            type="danger"
            :icon="Delete"
            style="margin-top:12px;"
            @click="doClearCache"
          >
            一键清除缓存
          </el-button>
        </div>

        <!-- 服务配置 -->
        <div class="card" style="margin-top:16px;">
          <h3 style="margin-bottom:16px;">🔧 服务配置</h3>
          <el-form label-width="120px" size="small">
            <el-form-item label="服务端口">
              <el-input-number v-model="configForm.port" :min="1" :max="65535" />
            </el-form-item>
            <el-form-item label="最大并发数">
              <el-input-number v-model="configForm.max_concurrent_downloads" :min="1" :max="20" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :icon="Check" @click="saveServiceConfig">保存配置</el-button>
            </el-form-item>
          </el-form>
        </div>
      </el-col>
    </el-row>

    <!-- 下载历史 -->
    <div class="card">
      <h3 style="margin-bottom:16px;">📋 下载历史记录</h3>
      <el-table :data="downloadHistory" stripe size="small" max-height="400">
        <el-table-column prop="song_name" label="歌曲名" min-width="150" />
        <el-table-column prop="artist_names" label="歌手" min-width="120" />
        <el-table-column prop="quality" label="音质" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ qualityLabel(row.quality) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="100">
          <template #default="{ row }">
            {{ formatSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column label="下载时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.downloaded_at) }}
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="downloadHistory.length === 0" description="暂无下载记录" :image-size="60" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Refresh, Delete, Check, SwitchButton, CircleCheck, Warning } from '@element-plus/icons-vue'
import { getStats, getDownloadHistory, getConfig, updateConfig, clearCache as apiClearCache, getAuthStatus, logout as apiLogout } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const stats = ref({})
const authStatus = ref({ logged_in: false, nickname: '', available_qualities: [] })
const downloadHistory = ref([])
const saving = ref(false)
const configForm = ref({
  music_u: '',
  port: 8000,
  max_concurrent_downloads: 3,
})

const loadStats = async () => {
  try {
    const res = await getStats()
    stats.value = res.stats || {}
  } catch (e) { console.error(e) }
}

const loadAuthStatus = async () => {
  try {
    const res = await getAuthStatus()
    authStatus.value = res
  } catch (e) { console.error(e) }
}

const loadHistory = async () => {
  try {
    const res = await getDownloadHistory()
    downloadHistory.value = res.history || []
  } catch (e) { console.error(e) }
}

const loadConfig = async () => {
  try {
    const res = await getConfig()
    configForm.value.port = res.config.port
    configForm.value.max_concurrent_downloads = res.config.max_concurrent_downloads
  } catch (e) { console.error(e) }
}

const loadAll = () => {
  loadStats()
  loadAuthStatus()
  loadHistory()
  loadConfig()
}

const doClearCache = async () => {
  try {
    await ElMessageBox.confirm('确定要清除所有缓存文件吗？', '提示', { type: 'warning' })
    const res = await apiClearCache()
    ElMessage.success(res.message)
    loadStats()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('清除缓存失败')
  }
}

const saveConfig = async () => {
  if (!configForm.value.music_u.trim()) {
    ElMessage.warning('请输入 MUSIC_U')
    return
  }
  saving.value = true
  try {
    const res = await updateConfig({ music_u: configForm.value.music_u })
    if (res.login_result) {
      if (res.login_result.valid) {
        ElMessage.success(res.login_result.message)
      } else {
        ElMessage.warning(res.login_result.message)
      }
    } else {
      ElMessage.success('配置已保存')
    }
    configForm.value.music_u = ''
    loadAuthStatus()
    loadStats()
  } catch (e) {
    ElMessage.error('保存配置失败')
  } finally {
    saving.value = false
  }
}

const saveServiceConfig = async () => {
  try {
    await updateConfig({
      port: configForm.value.port,
      max_concurrent_downloads: configForm.value.max_concurrent_downloads,
    })
    ElMessage.success('服务配置已保存')
  } catch (e) {
    ElMessage.error('保存配置失败')
  }
}

const doLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？退出后仅可用标准音质。', '提示', { type: 'warning' })
    await apiLogout()
    ElMessage.success('已退出登录')
    loadAuthStatus()
    loadStats()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('退出登录失败')
  }
}

const qualityLabel = (q) => {
  const map = { standard: '标准', higher: '较高', exhigh: '极高', lossless: '无损' }
  return map[q] || q
}

const formatSize = (bytes) => {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1048576).toFixed(1) + ' MB'
}

const formatTime = (ts) => {
  if (!ts) return '-'
  return new Date(ts * 1000).toLocaleString('zh-CN')
}

onMounted(loadAll)
</script>

<style scoped>
.stat-box {
  text-align: center;
  padding: 16px;
  background: rgba(64, 158, 255, 0.06);
  border-radius: 8px;
  margin-bottom: 8px;
}
.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #409eff;
}
.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
.login-status {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  background: rgba(230, 162, 60, 0.08);
  border-radius: 8px;
  border-left: 3px solid #e6a23c;
}
.login-status.logged {
  background: rgba(103, 194, 58, 0.08);
  border-left-color: #67c23a;
}
</style>
