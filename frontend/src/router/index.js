import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'Dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '数据总览', icon: 'Odometer' } },
      // 演练作战
      { path: 'campaigns', name: 'Campaigns', component: () => import('@/views/Campaigns.vue'), meta: { title: '演练任务', icon: 'Promotion', group: '演练作战' } },
      { path: 'campaigns/:id', name: 'CampaignDetail', component: () => import('@/views/CampaignDetail.vue'), meta: { title: '演练详情', icon: 'Promotion', group: '演练作战', hidden: true, activeMenu: '/campaigns' } },
      { path: 'credentials', name: 'Credentials', component: () => import('@/views/Credentials.vue'), meta: { title: '凭据中心', icon: 'Key', group: '演练作战' } },
      { path: 'reports', name: 'Reports', component: () => import('@/views/Reports.vue'), meta: { title: '数据报表', icon: 'DataAnalysis', group: '演练作战' } },
      // 资源中心
      { path: 'sites', name: 'CloneSites', component: () => import('@/views/CloneSites.vue'), meta: { title: '克隆站点', icon: 'Monitor', group: '资源中心' } },
      { path: 'templates', name: 'EmailTemplates', component: () => import('@/views/EmailTemplates.vue'), meta: { title: '邮件模板', icon: 'Message', group: '资源中心' } },
      { path: 'targets', name: 'Targets', component: () => import('@/views/Targets.vue'), meta: { title: '目标人员', icon: 'User', group: '资源中心' } },
      { path: 'profiles', name: 'SendingProfiles', component: () => import('@/views/SendingProfiles.vue'), meta: { title: '发送配置', icon: 'Setting', group: '资源中心' } },
      { path: 'tunnels', name: 'Tunnels', component: () => import('@/views/Tunnels.vue'), meta: { title: '隧道发布', icon: 'Connection', group: '资源中心' } }
    ]
  }
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('phishlab_token')
  if (!to.meta.public && !token) return { name: 'Login' }
  if (to.name === 'Login' && token) return { path: '/' }
  document.title = `${to.meta.title ? to.meta.title + ' · ' : ''}PHISHX · 影钩`
})

export default router
