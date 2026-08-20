<template>
  <div class="page-container">
    <div class="card">
      <h2 style="margin-bottom:16px;">🎲 随机批量下载热门歌曲</h2>
      <p style="color:#909399;margin-bottom:20px;">从网易云热门榜单随机抽取歌曲，支持自定义数量和榜单来源</p>

      <el-form :inline="true" label-width="100px">
        <el-form-item label="下载数量">
          <el-input-number v-model="count" :min="1" :max="500" />
          <span style="margin-left:8px;color:#909399;font-size:13px;">首</span>
        </el-form-item>
        <el-form-item label="音质">
          <el-select v-model="quality" style="width:140px;">
            <el-option
              v-for="opt in qualityOptions"
              :key="opt.value"
              :label="opt.label + (isQualityAvailable(opt.value) ? '' : '（登录后可用）')"
              :value="opt.value"
              :disabled="!isQualityAvailable(opt.value)"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="榜单来源">
          <el-select v-model="selectedSources" multiple collapse-tags collapse-tags-tooltip placeholder="全部随机" style="width:240px;">
            <el-option v-for="t in toplists" :key="t.name" :label="t.name" :value="t.name" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="MagicStick" :loading="loading" @click="previewRandom">
            预览随机歌曲
          </el-button>
          <el-button type="success" :icon="Download" :loading="downloading" @click="startRandomDownload">
            开始随机下载
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 预览列表 -->
    <div v-if="previewSongs.length > 0" class="card">
      <div class="result-header">
        <span>随机歌曲预览（共 {{ previewSongs.length }} 首）</span>
      </div>
      <div class="song-list">
        <div v-for="(song, index) in previewSongs" :key="song.id" class="song-item">
          <span class="song-index">{{ index + 1 }}</span>
          <img :src="song.cover || '/favicon.svg'" class="song-cover" alt="cover" />
          <div class="song-info">
            <div class="song-name">{{ song.name }}</div>
            <div class="song-artist">{{ song.artist_names }}</div>
          </div>
          <span class="song-duration">{{ song.duration_str }}</span>
          <div class="song-actions">
            <el-button size="small" :icon="VideoPlay" @click.stop="playSong(song)">播放</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 下载进度 -->
    <div v-if="currentTask" class="card">
      <h3 style="margin-bottom:12px;">📦 下载任务进度</h3>
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="任务ID">{{ currentTask.task_id }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="taskStatusType">{{ currentTask.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="总数">{{ currentTask.total }}</el-descriptions-item>
        <el-descriptions-item label="已完成">{{ currentTask.completed }}</el-descriptions-item>
        <el-descriptions-item label="失败">{{ currentTask.failed }}</el-descriptions-item>
        <el-descriptions-item label="进度">{{ currentTask.progress }}%</el-descriptions-item>
      </el-descriptions>
      <el-progress :percentage="currentTask.progress" :status="currentTask.status === 'completed' ? 'success' : ''" style="margin-top:12px;" />

      <!-- ZIP下载按钮 -->
      <div v-if="currentTask.zip_ready" style="margin-top:16px;text-align:center;">
        <el-button type="success" size="large" :icon="Download" @click="downloadZip">
          下载 ZIP 压缩包（{{ currentTask.zip_size_str }}）
        </el-button>
        <p style="color:#909399;font-size:12px;margin-top:8px;">ZIP文件临时保留30分钟，请及时下载到本地</p>
      </div>

      <div v-if="currentTask.items && currentTask.items.length > 0" style="margin-top:16px;">
        <el-collapse>
          <el-collapse-item title="歌曲下载详情" name="detail">
            <div v-for="item in currentTask.items" :key="item.song_id" class="task-item">
              <span class="task-song-name">{{ item.song_name }}</span>
              <span class="task-song-artist">{{ item.artist_names }}</span>
              <el-tag size="small" :type="itemStatusType(item.status)">{{ item.status }}</el-tag>
              <span v-if="item.error" style="color:#f56c6c;font-size:12px;margin-left:8px;">{{ item.error }}</span>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, inject, onMounted, onUnmounted } from 'vue'
import { MagicStick, Download, VideoPlay } from '@element-plus/icons-vue'
import { getRandomSongs, downloadRandom, getTaskStatus, getToplists, getAuthStatus, downloadTaskZip } from '@/api'
import { ElMessage } from 'element-plus'

const playSong = inject('playSong')
const count = ref(50)
const quality = ref('standard')
const selectedSources = ref([])
const toplists = ref([])
const previewSongs = ref([])
const loading = ref(false)
const downloading = ref(false)
const currentTask = ref(null)
const authStatus = ref({ logged_in: false, available_qualities: ['standard'] })
let pollTimer = null

const qualityOptions = [
  { value: 'standard', label: '标准 128k' },
  { value: 'higher', label: '较高 192k' },
  { value: 'exhigh', label: '极高 320k' },
  { value: 'lossless', label: '无损 FLAC' },
]

const isQualityAvailable = (q) => authStatus.value.available_qualities.includes(q)

onMounted(async () => {
  try {
    const res = await getToplists()
    toplists.value = res.toplists || []
    const authRes = await getAuthStatus()
    authStatus.value = authRes
  } catch (e) { console.error(e) }
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})

const previewRandom = async () => {
  loading.value = true
  try {
    const sources = selectedSources.value.length > 0 ? selectedSources.value.join(',') : null
    const res = await getRandomSongs(count.value, sources)
    previewSongs.value = res.songs || []
    ElMessage.success(`获取到 ${previewSongs.value.length} 首随机歌曲`)
  } catch (e) {
    ElMessage.error('获取随机歌曲失败')
  } finally {
    loading.value = false
  }
}

const startRandomDownload = async () => {
  downloading.value = true
  try {
    const sources = selectedSources.value.length > 0 ? selectedSources.value : null
    const res = await downloadRandom(count.value, sources, quality.value)
    currentTask.value = { task_id: res.task_id, total: res.total, status: 'running', completed: 0, failed: 0, progress: 0, items: [] }
    ElMessage.success(`下载任务已创建：${res.task_id}`)
    // 开始轮询
    pollTask(res.task_id)
  } catch (e) {
    ElMessage.error('创建下载任务失败')
  } finally {
    downloading.value = false
  }
}

const pollTask = (taskId) => {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = setInterval(async () => {
    try {
      const res = await getTaskStatus(taskId)
      currentTask.value = res.task
      if (res.task.status === 'completed' || res.task.status === 'failed') {
        clearInterval(pollTimer)
        pollTimer = null
        ElMessage.success(`任务完成：成功 ${res.task.completed}，失败 ${res.task.failed}`)
      }
    } catch (e) {
      console.error('轮询任务失败', e)
    }
  }, 2000)
}

const taskStatusType = (status) => {
  const map = { pending: 'info', running: 'warning', completed: 'success', failed: 'danger' }
  return map[status] || 'info'
}

const itemStatusType = (status) => {
  const map = { pending: 'info', downloading: 'warning', completed: 'success', failed: 'danger' }
  return map[status] || 'info'
}

const downloadZip = () => {
  if (!currentTask.value || !currentTask.value.task_id) return
  window.open(downloadTaskZip(currentTask.value.task_id), '_blank')
  ElMessage.success('开始下载 ZIP')
}
</script>

<style scoped>
.result-header {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #ebeef5);
}
.song-list {
  max-height: 50vh;
  overflow-y: auto;
}
.task-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
}
.task-song-name {
  font-weight: 500;
  min-width: 120px;
}
.task-song-artist {
  color: #909399;
  flex: 1;
}
</style>
