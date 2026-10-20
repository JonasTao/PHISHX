import { defineStore } from 'pinia'
import request from '@/api'
import { randomCredential } from '@/api/mock'

let audioCtx = null
function beep() {
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)()
    const osc = audioCtx.createOscillator()
    const gain = audioCtx.createGain()
    osc.connect(gain)
    gain.connect(audioCtx.destination)
    osc.type = 'sine'
    osc.frequency.value = 880
    gain.gain.setValueAtTime(0.08, audioCtx.currentTime)
    osc.start()
    osc.stop(audioCtx.currentTime + 0.18)
  } catch { /* 浏览器限制时静默 */ }
}

/**
 * 实时凭据推送中心。
 * 优先通过 WebSocket 连接后端 /api/ws/credentials 接收真实捕获；
 * 后端不可达时自动回退为本地模拟推送，保证演示可独立运行。
 */
export const useLiveStore = defineStore('live', {
  state: () => ({
    feed: [],
    sound: true,
    mask: true,
    online: 12,
    unread: 0,
    running: false,
    wsConnected: false
  }),
  getters: {
    todayCount: (s) => s.feed.length,
    siteCount: (s) => new Set(s.feed.map((i) => i.site)).size
  },
  actions: {
    async start() {
      if (this.running) return
      this.running = true

      // 拉取历史捕获
      try {
        const res = await request.get('/credentials')
        this.feed = res.data || []
      } catch { /* 后端未就绪，保持空列表 */ }

      this._connectWs()
    },

    _connectWs() {
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      // 后端 WS 鉴权：通过 query 参数携带 JWT（与后端 ws_credentials(token=) 对应）
      const token = localStorage.getItem('phishlab_token') || ''
      let ws
      try {
        ws = new WebSocket(`${proto}://${location.host}/api/ws/credentials?token=${encodeURIComponent(token)}`)
      } catch {
        return this._startLocalSim()
      }
      ws.onopen = () => { this.wsConnected = true; this._everConnected = true }
      ws.onmessage = (ev) => {
        try { this.push(JSON.parse(ev.data)) } catch { /* 忽略坏包 */ }
      }
      ws.onclose = () => {
        this.wsConnected = false
        // 从未连上过说明后端未启动 → 本地模拟；连上过则 5 秒后重连
        if (!this._everConnected) this._startLocalSim()
        else setTimeout(() => this._connectWs(), 5000)
      }
      ws.onerror = () => ws.close()
      this._ws = ws
    },

    _startLocalSim() {
      if (this._simRunning) return
      this._simRunning = true
      const loop = () => {
        const delay = 3000 + Math.random() * 5000
        this._timer = setTimeout(() => {
          this.push(randomCredential())
          loop()
        }, delay)
      }
      loop()
    },

    push(item) {
      item._fresh = true
      this.feed.unshift(item)
      if (this.feed.length > 200) this.feed.pop()
      this.unread++
      this.online = Math.max(0, this.online + (Math.random() > 0.45 ? 1 : -1))
      if (this.sound) beep()
      setTimeout(() => { item._fresh = false }, 1600)
    },
    clearUnread() { this.unread = 0 },
    clearFeed() {
      this.feed = []
      this.unread = 0
      request.delete('/credentials').catch(() => {})
    }
  }
})
