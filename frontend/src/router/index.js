import { createRouter, createWebHistory } from 'vue-router'
import ConfigPage from '../views/ConfigPage.vue'
import TestPage from '../views/TestPage.vue'
import MonitorPage from '../views/MonitorPage.vue'

const routes = [
  {
    path: '/',
    name: 'Config',
    component: ConfigPage,
    meta: { title: '配置管理' }
  },
  {
    path: '/test',
    name: 'Test',
    component: TestPage,
    meta: { title: 'API测试' }
  },
  {
    path: '/monitor',
    name: 'Monitor',
    component: MonitorPage,
    meta: { title: '流量监控', requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = to.meta.title ? `${to.meta.title} - API Gateway` : 'API Gateway'
  
  if (to.meta.requiresAuth) {
    const isAuthenticated = localStorage.getItem('monitorAuthenticated') === 'true'
    if (!isAuthenticated) {
      next({ path: '/', query: { redirect: to.path } })
      return
    }
  }
  next()
})

export default router
