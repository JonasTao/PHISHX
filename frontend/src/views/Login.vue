<template>
  <div class="login-wrap">
    <MatrixRain :opacity="0.6" :density="60" />
    <div class="login-card">
      <div class="brand">
        <div class="logo-icon">◈</div>
        <h1 class="brand-title">PHISHX · 影钩</h1>
        <p class="brand-sub">可视化钓鱼演练平台 · 仅限授权测试</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="密码" show-password :prefix-icon="Lock" />
        </el-form-item>
        <el-button type="primary" class="login-btn" :loading="loading" @click="submit">
          进 入 系 统
        </el-button>
      </el-form>
      <p class="hint">默认账号 admin / admin123</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/store/auth'
import MatrixRain from '@/components/MatrixRain.vue'

const router = useRouter()
const auth = useAuthStore()
const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function submit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    router.push('/')
  } catch (e) {
    ElMessage.error(e.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  height: 100%; display: flex; align-items: center; justify-content: center;
  background:
    radial-gradient(ellipse at 20% 10%, rgba(0, 212, 255, 0.08), transparent 45%),
    radial-gradient(ellipse at 80% 90%, rgba(168, 85, 247, 0.08), transparent 45%),
    #0a0e1a;
  position: relative; overflow: hidden;
}
.login-card {
  position: relative; z-index: 2;
  width: 400px; padding: 44px 36px 32px;
  background: rgba(19, 24, 38, 0.85);
  border: 1px solid rgba(0, 212, 255, 0.25);
  border-radius: 12px;
  backdrop-filter: blur(16px);
  box-shadow: 0 0 40px rgba(0, 212, 255, 0.1), inset 0 0 60px rgba(0, 0, 0, 0.3);
}
.brand { text-align: center; margin-bottom: 28px; }
.logo-icon {
  font-size: 42px; line-height: 1; margin-bottom: 8px;
  color: #00d4ff; text-shadow: 0 0 20px rgba(0, 212, 255, 0.6);
}
.brand-title {
  margin: 8px 0 6px; font-size: 24px; font-weight: 700; letter-spacing: 1px;
  background: linear-gradient(135deg, #00d4ff, #a855f7);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  background-clip: text;
}
.brand-sub { margin: 0; color: var(--pl-text-dim); font-size: 13px; }
.login-btn { width: 100%; letter-spacing: 4px; border-radius: 8px; }
.hint { text-align: center; color: var(--pl-text-dim); font-size: 12px; margin: 16px 0 0; }
</style>
