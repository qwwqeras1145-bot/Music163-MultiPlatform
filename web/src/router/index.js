import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Search',
    component: () => import('@/views/SearchView.vue'),
    meta: { title: '搜索' },
  },
  {
    path: '/random',
    name: 'Random',
    component: () => import('@/views/RandomView.vue'),
    meta: { title: '随机下载' },
  },
  {
    path: '/downloads',
    name: 'Downloads',
    component: () => import('@/views/DownloadCenterView.vue'),
    meta: { title: '下载中心' },
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/AdminView.vue'),
    meta: { title: '管理后台' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || '网易云音乐'} - 多端下载系统`
  next()
})

export default router
