import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// 请求拦截
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
)

// 响应拦截
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

// 搜索
export const searchSongs = (keyword, limit = 20, offset = 0) =>
  api.get('/search', { params: { keyword, limit, offset } })

// 歌曲详情
export const getSongDetail = (id) => api.get(`/song/${id}`)

// 播放地址
export const getSongUrl = (id, quality = 'standard') =>
  api.get(`/song/${id}/url`, { params: { quality } })

// 歌词
export const getSongLyric = (id) => api.get(`/song/${id}/lyric`)

// 歌单详情
export const getPlaylist = (id) => api.get(`/playlist/${id}`)

// 歌单下载
export const downloadPlaylist = (id, quality = 'standard') =>
  api.post(`/playlist/${id}/download`, null, { params: { quality } })

// 随机歌曲列表
export const getRandomSongs = (count = 50, sources = null) =>
  api.get('/random', { params: { count, sources } })

// 随机下载
export const downloadRandom = (count, sources = null, quality = 'standard') =>
  api.post('/random/download', { count, sources, quality })

// 任务状态
export const getTaskStatus = (taskId) => api.get(`/task/${taskId}`)

// 下载历史
export const getDownloadHistory = () => api.get('/downloads')

// 服务统计
export const getStats = () => api.get('/stats')

// 配置
export const getConfig = () => api.get('/config')
export const updateConfig = (data) => api.put('/config', data)

// 清除缓存
export const clearCache = () => api.delete('/cache')

// 榜单列表
export const getToplists = () => api.get('/toplists')

// 认证
export const getAuthStatus = () => api.get('/auth/status')
export const logout = () => api.post('/auth/logout')

// 任务ZIP下载
export const downloadTaskZip = (taskId) => `/api/task/${taskId}/download`

// 健康检查
export const healthCheck = () => api.get('/health')

export default api
