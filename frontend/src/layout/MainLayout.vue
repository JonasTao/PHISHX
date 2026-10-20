<template>
  <el-container class="layout">
    <MatrixRain :opacity="0.28" />
    <div class="scanlines" />
    <el-aside :width="collapsed ? '64px' : '216px'" class="aside">
      <div class="logo" @click="$router.push('/dashboard')">
        <el-icon :size="22" color="#00c896"><Aim /></el-icon>
        <span v-show="!collapsed">PHISHX · 影钩</span>
      </div>
      <el-menu :default-active="activeMenu" :collapse="collapsed" router class="menu">
        <el-menu-item v-for="r in standalone" :key="r.path" :index="'/' + r.path">
          <el-icon><component :is="r.meta.icon" /></el-icon>
          <template #title>{{ r.meta.title }}</template>
        </el-menu-item>
        <el-sub-menu v-for="(items, g) in groups" :key="g" :index="g">
          <template #title>
            <el-icon><component :is="g === '演练作战' ? 'Aim' : 'Files'" /></el-icon>
            <span>{{ g }}</span>
          </template>
          <el-menu-item v-for="r in items" :key="r.path" :index="'/' + r.path">
            <el-icon><component :is="r.meta.icon" /></el-icon>
            <template #title>{{ r.meta.title }}</template>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
      <div v-show="!collapsed" class="aside-foot">仅限授权安全演练使用</div>
    </el-aside>

    <el-container>
      <el-header class="header">
        <el-icon class="fold-btn" @click="collapsed = !collapsed">
          <Fold v-if="!collapsed" /><Expand v-else />
        </el-icon>
        <span class="page-title">{{ $route.meta.title }}</span>
        <div class="spacer" />

        <div class="live-entry" @click="goCredentials">
          <span class="live-dot" />
          <span class="live-text">实时捕获</span>
          <el-badge :value="live.unread" :hidden="!live.unread" :max="99" type="primary" />
        </div>

        <el-tooltip content="捕获提示音" placement="bottom">
          <el-switch v-model="live.sound" class="sound-switch" inline-prompt active-text="音" inactive-text="静音" />
        </el-tooltip>

        <el-dropdown @command="onCommand">
          <span class="user-chip">
            <el-avatar :size="28" class="avatar">{{ avatarText }}</el-avatar>
            <span class="uname">{{ auth.user?.name }}</span>
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item disabled>{{ auth.user?.role }}</el-dropdown-item>
              <el-dropdown-item divided command="logout">
                <el-icon><SwitchButton /></el-icon>退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>

      <el-main class="main">
        <router-view v-slot="{ Component }">
          <transition name="el-fade-in" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/store/auth'
import { useLiveStore } from '@/store/live'
import MatrixRain from '@/components/MatrixRain.vue'

const router = useRouter()
const auth = useAuthStore()
const live = useLiveStore()
const collapsed = ref(false)

const allRoutes = computed(
  () => (router.options.routes.find((r) => r.path === '/')?.children || []).filter((r) => !r.meta.hidden)
)
const standalone = computed(() => allRoutes.value.filter((r) => !r.meta.group))
const groups = computed(() => {
  const g = {}
  for (const r of allRoutes.value.filter((i) => i.meta.group)) {
    (g[r.meta.group] = g[r.meta.group] || []).push(r)
  }
  return g
})
const activeMenu = computed(() => router.currentRoute.value.meta.activeMenu || router.currentRoute.value.path)
const avatarText = computed(() => auth.user?.name?.slice(0, 1).toUpperCase() || 'U')

function goCredentials() {
  live.clearUnread()
  router.push('/credentials')
}
function onCommand(cmd) {
  if (cmd === 'logout') {
    auth.logout()
    router.push('/login')
  }
}
onMounted(() => live.start())
</script>

<style scoped>
.layout { height: 100%; position: relative; }
.scanlines { display: none; }
.aside {
  position: relative; z-index: 2;
  background: rgba(10, 14, 26, 0.82);
  backdrop-filter: blur(16px);
  border-right: 1px solid var(--pl-border);
  display: flex; flex-direction: column;
  transition: width 0.25s;
}
.logo {
  height: 56px; display: flex; align-items: center; justify-content: center;
  gap: 8px; font-weight: 700; font-size: 16px; letter-spacing: 0.5px;
  cursor: pointer; border-bottom: 1px solid var(--pl-border);
}
.logo span {
  font-family: 'Courier New', monospace; letter-spacing: 1px;
  color: #00d4ff; text-shadow: 0 0 12px rgba(0, 212, 255, 0.5);
}
.menu { border-right: none; flex: 1; background: transparent; }
.aside-foot {
  padding: 12px; font-size: 12px; color: var(--pl-text-dim);
  text-align: center; border-top: 1px solid var(--pl-border);
}
.header {
  position: relative; z-index: 2;
  display: flex; align-items: center; gap: 14px;
  border-bottom: 1px solid var(--pl-border);
  background: rgba(10, 14, 26, 0.82);
  backdrop-filter: blur(16px);
  height: 56px;
}
.fold-btn { cursor: pointer; font-size: 18px; color: var(--pl-text-dim); }
.fold-btn:hover { color: var(--pl-accent); }
.page-title { font-size: 15px; font-weight: 600; color: #e6edf3; }
.spacer { flex: 1; }
.live-entry {
  display: flex; align-items: center; gap: 8px; cursor: pointer;
  padding: 6px 12px; border: 1px solid var(--pl-border); border-radius: 20px;
  background: var(--pl-bg-soft);
}
.live-entry:hover { border-color: var(--pl-accent); }
.live-text { font-size: 13px; color: var(--pl-text-dim); }
.sound-switch { margin: 0 4px; }
.user-chip {
  display: flex; align-items: center; gap: 8px; cursor: pointer;
  color: #e6edf3; outline: none;
}
.avatar { background: linear-gradient(135deg, #00d4ff, #a855f7); color: #fff; font-weight: 700; }
.uname { font-size: 13px; }
.main { padding: 20px; overflow-y: auto; position: relative; z-index: 2; }
</style>
