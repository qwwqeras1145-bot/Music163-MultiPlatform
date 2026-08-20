<template>
  <div v-if="currentSong" class="bottom-player">
    <img :src="currentSong.cover || '/favicon.svg'" class="player-cover" alt="cover" />
    <div class="player-info">
      <div class="player-title">{{ currentSong.name }}</div>
      <div class="player-artist">{{ currentSong.artist_names }}</div>
    </div>
    <div class="player-controls">
      <el-button :icon="isPlaying ? VideoPause : VideoPlay" circle @click="togglePlay" />
      <el-button :icon="Mute" circle @click="showLyric = !showLyric" />
    </div>
    <div class="player-progress">
      <el-slider
        v-model="progress"
        :max="duration"
        :format-tooltip="formatTime"
        @change="seek"
        :show-tooltip="false"
      />
      <div class="time-display">
        <span>{{ formatTime(currentTime) }}</span>
        <span>{{ formatTime(duration) }}</span>
      </div>
    </div>
    <audio ref="audioRef" @timeupdate="onTimeUpdate" @loadedmetadata="onLoaded" @ended="onEnded" />

    <!-- 歌词弹窗 -->
    <el-dialog v-model="showLyric" title="歌词" width="90%" :show-close="true">
      <div class="lyric-container">
        <pre v-if="lyric" class="lyric-text">{{ lyric }}</pre>
        <el-empty v-else description="暂无歌词" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, watch, inject, nextTick } from 'vue'
import { VideoPlay, VideoPause, Mute } from '@element-plus/icons-vue'
import { getSongUrl, getSongLyric } from '@/api'
import { ElMessage } from 'element-plus'

const currentSong = inject('currentSong')
const audioRef = ref(null)
const isPlaying = ref(false)
const currentTime = ref(0)
const duration = ref(0)
const progress = ref(0)
const showLyric = ref(false)
const lyric = ref('')

const loadAndPlay = async (song) => {
  if (!song || !song.id) return
  try {
    const res = await getSongUrl(song.id, 'standard')
    if (res.url) {
      await nextTick()
      audioRef.value.src = res.url
      audioRef.value.play()
      isPlaying.value = true
    } else {
      ElMessage.warning('无法获取播放地址')
    }
    // 加载歌词
    const lyricRes = await getSongLyric(song.id)
    lyric.value = lyricRes.lrc || ''
  } catch (e) {
    ElMessage.error('播放失败')
  }
}

watch(currentSong, (song) => {
  if (song) loadAndPlay(song)
}, { immediate: true })

const togglePlay = () => {
  if (!audioRef.value) return
  if (isPlaying.value) {
    audioRef.value.pause()
    isPlaying.value = false
  } else {
    audioRef.value.play()
    isPlaying.value = true
  }
}

const onTimeUpdate = () => {
  currentTime.value = audioRef.value.currentTime
  progress.value = currentTime.value
}

const onLoaded = () => {
  duration.value = audioRef.value.duration
}

const onEnded = () => {
  isPlaying.value = false
}

const seek = (val) => {
  if (audioRef.value) {
    audioRef.value.currentTime = val
  }
}

const formatTime = (seconds) => {
  if (!seconds || isNaN(seconds)) return '00:00'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
}
</script>

<style scoped>
.lyric-container {
  max-height: 60vh;
  overflow-y: auto;
}
.lyric-text {
  white-space: pre-wrap;
  font-size: 14px;
  line-height: 2;
  text-align: center;
}
.time-display {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #909399;
  margin-top: -4px;
}
</style>
