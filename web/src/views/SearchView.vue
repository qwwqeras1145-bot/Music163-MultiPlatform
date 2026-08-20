<template>
  <div class="page-container">
    <!-- 搜索框 -->
    <div class="search-header card">
      <el-input
        v-model="keyword"
        placeholder="搜索歌曲、歌手、专辑..."
        size="large"
        clearable
        @keyup.enter="doSearch"
        @clear="songs = []"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
        <template #append>
          <el-button @click="doSearch" :loading="loading">搜索</el-button>
        </template>
      </el-input>
      <div class="search-tips">
        <span>热门搜索：</span>
        <el-tag
          v-for="tag in hotTags"
          :key="tag"
          class="hot-tag"
          effect="plain"
          @click="quickSearch(tag)"
        >{{ tag }}</el-tag>
      </div>
    </div>

    <!-- 搜索结果 -->
    <div v-if="songs.length > 0" class="card">
      <div class="result-header">
        <span>搜索结果（共 {{ songs.length }} 首）</span>
      </div>
      <div class="song-list">
        <div v-for="(song, index) in songs" :key="song.id" class="song-item">
          <span class="song-index">{{ index + 1 }}</span>
          <img :src="song.cover || '/favicon.svg'" class="song-cover" alt="cover" />
          <div class="song-info">
            <div class="song-name">{{ song.name }}</div>
            <div class="song-artist">{{ song.artist_names }} - {{ song.album.name }}</div>
          </div>
          <span class="song-duration">{{ song.duration_str }}</span>
          <div class="song-actions">
            <el-button size="small" :icon="VideoPlay" @click.stop="playSong(song)">播放</el-button>
            <el-button size="small" type="primary" :icon="Download" @click.stop="downloadSong(song)">下载</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <el-empty v-else-if="!loading && keyword" description="没有找到相关歌曲" />
    <el-empty v-else description="输入关键词开始搜索音乐" />

    <!-- 下载对话框 -->
    <el-dialog v-model="downloadDialog" title="下载歌曲" width="400px">
      <div v-if="downloadingSong">
        <p><strong>{{ downloadingSong.name }}</strong></p>
        <p style="color:#909399;font-size:13px;">{{ downloadingSong.artist_names }}</p>
        <el-divider />
        <p>选择音质：</p>
        <el-radio-group v-model="downloadQuality">
          <el-radio
            v-for="opt in qualityOptions"
            :key="opt.value"
            :value="opt.value"
            :disabled="!isQualityAvailable(opt.value)"
          >{{ opt.label }}<span v-if="!isQualityAvailable(opt.value)" style="color:#c0c4cc;font-size:12px;">（登录后可用）</span></el-radio>
        </el-radio-group>
      </div>
      <template #footer>
        <el-button @click="downloadDialog = false">取消</el-button>
        <el-button type="primary" @click="confirmDownload">开始下载</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, inject, onMounted } from 'vue'
import { Search, VideoPlay, Download } from '@element-plus/icons-vue'
import { searchSongs, getAuthStatus } from '@/api'
import { ElMessage } from 'element-plus'

const playSong = inject('playSong')
const keyword = ref('')
const songs = ref([])
const loading = ref(false)
const downloadDialog = ref(false)
const downloadingSong = ref(null)
const downloadQuality = ref('standard')
const authStatus = ref({ logged_in: false, available_qualities: ['standard'] })

const hotTags = ['周杰伦', '林俊杰', '陈奕迅', '邓紫棋', '薛之谦', '热门华语']

const qualityOptions = [
  { value: 'standard', label: '标准 128k' },
  { value: 'higher', label: '较高 192k' },
  { value: 'exhigh', label: '极高 320k' },
  { value: 'lossless', label: '无损 FLAC' },
]

const isQualityAvailable = (q) => authStatus.value.available_qualities.includes(q)

onMounted(async () => {
  try {
    const res = await getAuthStatus()
    authStatus.value = res
  } catch (e) { console.error(e) }
})

const doSearch = async () => {
  if (!keyword.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  loading.value = true
  try {
    const res = await searchSongs(keyword.value, 30)
    songs.value = res.songs || []
  } catch (e) {
    ElMessage.error('搜索失败')
  } finally {
    loading.value = false
  }
}

const quickSearch = (tag) => {
  keyword.value = tag
  doSearch()
}

const downloadSong = (song) => {
  downloadingSong.value = song
  downloadQuality.value = 'standard'
  downloadDialog.value = true
}

const confirmDownload = () => {
  if (!downloadingSong.value) return
  const url = `/api/song/${downloadingSong.value.id}/download?quality=${downloadQuality.value}`
  window.open(url, '_blank')
  downloadDialog.value = false
  ElMessage.success('开始下载')
}
</script>

<style scoped>
.search-header {
  margin-bottom: 16px;
}
.search-tips {
  margin-top: 12px;
  font-size: 13px;
  color: #909399;
}
.hot-tag {
  margin-left: 6px;
  cursor: pointer;
}
.result-header {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #ebeef5);
}
.song-list {
  max-height: 60vh;
  overflow-y: auto;
}
</style>
