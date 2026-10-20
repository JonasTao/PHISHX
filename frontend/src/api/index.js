import axios from 'axios'

/**
 * 统一 HTTP 实例。
 * 后端（FastAPI）就绪后，各页面将 mock 调用替换为 request 调用即可。
 */
const request = axios.create({
  baseURL: '/api',
  timeout: 15000
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('phishlab_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

request.interceptors.response.use(
  (res) => res.data,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('phishlab_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default request
