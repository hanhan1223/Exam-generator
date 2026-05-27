import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/dashboard',
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('../views/Dashboard.vue'),
    meta: { title: '首页' },
  },
  {
    path: '/questions',
    name: 'QuestionBank',
    component: () => import('../views/QuestionBank.vue'),
    meta: { title: '题库管理' },
  },
  {
    path: '/questions/create',
    name: 'QuestionCreate',
    component: () => import('../views/QuestionCreate.vue'),
    meta: { title: 'AI 出题' },
  },
  {
    path: '/papers',
    name: 'PaperList',
    component: () => import('../views/PaperList.vue'),
    meta: { title: '试卷列表' },
  },
  {
    path: '/papers/build',
    name: 'PaperBuilder',
    component: () => import('../views/PaperBuilder.vue'),
    meta: { title: '组卷' },
  },
  {
    path: '/papers/:id',
    name: 'PaperDetail',
    component: () => import('../views/PaperDetail.vue'),
    meta: { title: '试卷详情' },
  },
  {
    path: '/textbooks',
    name: 'Textbooks',
    component: () => import('../views/TextbookUpload.vue'),
    meta: { title: '教材分析' },
  },
  {
    path: '/scrapers',
    name: 'Scrapers',
    component: () => import('../views/ScraperPanel.vue'),
    meta: { title: '题目爬取' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
