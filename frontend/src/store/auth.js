import { defineStore } from 'pinia'
import request from '@/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('phishlab_token') || '',
    user: JSON.parse(localStorage.getItem('phishlab_user') || 'null')
  }),
  actions: {
    async login(username, password) {
      try {
        const res = await request.post('/auth/login', { username, password })
        this._save(res.data.token, res.data.user)
      } catch (e) {
        // 后端返回 401：凭据错误，直接抛给页面提示
        if (e.response?.status === 401) throw new Error('用户名或密码错误')
        // 后端不可达：回退演示模式，保证前端可独立运行
        this._save('mock-' + Date.now(), { name: username, role: '安全管理员' })
      }
    },
    _save(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('phishlab_token', token)
      localStorage.setItem('phishlab_user', JSON.stringify(user))
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('phishlab_token')
      localStorage.removeItem('phishlab_user')
    }
  }
})
