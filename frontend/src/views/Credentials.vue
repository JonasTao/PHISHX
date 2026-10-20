<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">
          凭据中心
          <el-tag type="success" effect="dark" class="live-tag">
            <span class="live-dot" />&nbsp;实时采集中
          </el-tag>
        </h2>
        <p class="pl-page-sub">受害者提交表单的瞬间实时推送（WebSocket）</p>
      </div>
      <div class="ctrl-row">
        <span class="ctrl-label">提示音</span>
        <el-switch v-model="live.sound" />
        <span class="ctrl-label">数据脱敏</span>
        <el-switch v-model="live.mask" />
        <el-button :icon="Download" @click="exportCsv">导出</el-button>
        <el-button type="danger" plain :icon="Delete" @click="clearAll">清空</el-button>
      </div>
    </div>

    <div class="mini-stats">
      <div class="pl-card mini">
        <div class="mini-num">{{ live.todayCount }}</div>
        <div class="mini-label">本次会话捕获</div>
      </div>
      <div class="pl-card mini">
        <div class="mini-num accent">{{ live.online }}</div>
        <div class="mini-label">当前在线访客</div>
      </div>
      <div class="pl-card mini">
        <div class="mini-num">{{ live.siteCount }}</div>
        <div class="mini-label">涉及站点</div>
      </div>
    </div>

    <div class="pl-card feed-card">
      <el-empty v-if="!live.feed.length" description="等待凭据提交… 钓鱼页面有访客提交表单后将在此实时显示">
        <template #image><el-icon :size="56" color="#2a3542"><Aim /></el-icon></template>
      </el-empty>

      <transition-group v-else name="feed" tag="div" class="feed-list">
        <div
          v-for="item in live.feed" :key="item.id"
          class="feed-item" :class="{ 'flash-in': item._fresh }"
          @click="detail(item)"
        >
          <div class="f-time">{{ item.time.split(' ')[1] || item.time }}</div>
          <el-tag size="small" effect="plain" class="f-site">{{ item.site }}</el-tag>
          <div class="f-main">
            <div class="f-user">{{ item.username }}</div>
            <div class="f-pass">密码：{{ live.mask ? '••••••••' : item.password }}</div>
          </div>
          <div class="f-meta">
            <div>{{ item.ip }} · {{ item.geo }}</div>
            <div class="f-ua">{{ item.browser }} / {{ item.os }}</div>
          </div>
          <el-icon class="f-arrow"><ArrowRight /></el-icon>
        </div>
      </transition-group>
    </div>

    <!-- 详情抽屉 -->
    <el-drawer v-model="drawer" title="捕获详情" size="420px">
      <template v-if="current">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="来源站点">{{ current.site }}</el-descriptions-item>
          <el-descriptions-item label="捕获时间">{{ current.time }}</el-descriptions-item>
          <el-descriptions-item label="IP 地址">{{ current.ip }}</el-descriptions-item>
          <el-descriptions-item label="地理位置">{{ current.geo }}</el-descriptions-item>
          <el-descriptions-item label="浏览器">{{ current.browser }}</el-descriptions-item>
          <el-descriptions-item label="操作系统">{{ current.os }}</el-descriptions-item>
        </el-descriptions>

        <div class="payload-title">表单载荷</div>
        <div class="payload-box">
          <div class="p-row"><span>username</span><code>{{ current.username }}</code></div>
          <div class="p-row">
            <span>password</span>
            <code>{{ live.mask ? '••••••••' : current.password }}</code>
            <el-icon class="eye" @click="live.mask = !live.mask"><View v-if="live.mask" /><Hide v-else /></el-icon>
          </div>
        </div>

        <el-alert type="warning" :closable="false" show-icon class="compliance"
          title="合规提示：演练结束后凭据将自动脱敏清除，请勿外传。" />
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Download, Delete, ArrowRight, View, Hide, Aim } from '@element-plus/icons-vue'
import { useLiveStore } from '@/store/live'

const live = useLiveStore()
const drawer = ref(false)
const current = ref(null)

function detail(item) {
  current.value = item
  drawer.value = true
}

async function clearAll() {
  await ElMessageBox.confirm('确定清空全部捕获记录？', '提示', { type: 'warning' })
  live.clearFeed()
  ElMessage.success('已清空')
}

function exportCsv() {
  if (!live.feed.length) return ElMessage.warning('暂无数据')
  const header = 'time,site,username,password,ip,browser,os,geo\n'
  const rows = live.feed.map((i) =>
    [i.time, i.site, i.username, live.mask ? '********' : i.password, i.ip, i.browser, i.os, i.geo]
      .map((v) => `"${v}"`).join(',')
  ).join('\n')
  const blob = new Blob(['﻿' + header + rows], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `credentials_${Date.now()}.csv`
  a.click()
  URL.revokeObjectURL(a.href)
  ElMessage.success('已导出 CSV')
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 10px; }
.live-tag { margin-left: 10px; vertical-align: 3px; }
.ctrl-row { display: flex; align-items: center; gap: 10px; }
.ctrl-label { font-size: 13px; color: var(--pl-text-dim); }
.mini-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 14px; }
.mini { text-align: center; padding: 14px; }
.mini-num { font-size: 26px; font-weight: 700; }
.mini-num.accent { color: var(--pl-accent); }
.mini-label { font-size: 12px; color: var(--pl-text-dim); margin-top: 2px; }
.feed-card { min-height: 320px; padding: 8px; }
.feed-list { display: flex; flex-direction: column; }
.feed-item {
  display: flex; align-items: center; gap: 14px;
  padding: 12px 14px; border-radius: 8px; cursor: pointer;
  border: 1px solid transparent; border-bottom: 1px solid var(--pl-border);
}
.feed-item:hover { background: #151d27; }
.f-time { color: var(--pl-text-dim); font-size: 12px; width: 64px; flex-shrink: 0; }
.f-site { flex-shrink: 0; width: 110px; text-align: center; }
.f-main { flex: 1; min-width: 0; }
.f-user { font-weight: 600; font-size: 13px; }
.f-pass { font-size: 12px; color: #e8a04a; margin-top: 2px; font-family: monospace; }
.f-meta { text-align: right; font-size: 12px; color: var(--pl-text-dim); flex-shrink: 0; }
.f-ua { margin-top: 2px; }
.f-arrow { color: var(--pl-text-dim); }
.payload-title { font-weight: 600; margin: 20px 0 10px; }
.payload-box {
  background: var(--pl-bg-soft); border: 1px solid var(--pl-border); border-radius: 8px; padding: 6px 14px;
}
.p-row {
  display: flex; align-items: center; gap: 10px; padding: 10px 0;
  border-bottom: 1px dashed var(--pl-border); font-size: 13px;
}
.p-row:last-child { border-bottom: none; }
.p-row span { color: var(--pl-text-dim); width: 80px; }
.p-row code { color: #e8a04a; flex: 1; word-break: break-all; }
.eye { cursor: pointer; color: var(--pl-text-dim); }
.eye:hover { color: var(--pl-accent); }
.compliance { margin-top: 20px; }
</style>
