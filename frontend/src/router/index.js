import { createRouter, createWebHistory } from 'vue-router'
import { isLoggedIn } from '../store/auth'

const routes = [
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { public: true } },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: '/alarm' },
      { path: 'alarm', name: 'alarm', component: () => import('../views/AlarmView.vue') },
      { path: 'map', name: 'map', component: () => import('../views/MapView.vue') },
      { path: 'record', name: 'record', component: () => import('../views/RecordView.vue') },
      { path: 'device', name: 'device', component: () => import('../views/DeviceView.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  if (!to.meta.public && !isLoggedIn()) return '/login'
  if (to.name === 'login' && isLoggedIn()) return '/alarm'
  return true
})

export default router
