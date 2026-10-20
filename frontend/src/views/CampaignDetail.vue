<template>
  <div v-if="campaign">
    <div class="head-row">
      <div>
        <div class="crumb">
          <el-link :underline="false" @click="$router.push('/campaigns')">演练任务</el-link>
          <el-icon><ArrowRight /></el-icon>
          <span>{{ campaign.name }}</span>
        </div>
        <h2 class="pl-page-title">
          {{ campaign.name }}
          <el-tag :type="statusType[campaign.status]" effect="dark" class="st-tag">{{ campaign.status }}</el-tag>
        </h2>
        <p class="pl-page-sub">钓鱼站点：{{ campaign.site }} · 周期：{{ campaign.period }}</p>
      </div>
      <el-button type="primary" plain :icon="Download" @click="$router.push('/reports')">导出报告</el-button>
    </div>

    <!-- 漏斗统计 -->
    <div class="stat-row">
      <div v-for="s in statCards" :key="s.label" class="pl-card stat-card">
        <div class="s-num" :style="{ color: s.color }">{{ s.value }}</div>
        <div class="s-label">{{ s.label }}</div>
        <div class="s-bar"><div class="s-bar-in" :style="{ width: s.pct + '%', background: s.color }" /></div>
      </div>
    </div>

    <div class="detail-grid">
      <!-- 事件时间线 -->
      <div class="pl-card">
        <div class="card-title">
          实时事件流
          <el-tag size="small" type="success" effect="dark"><span class="live-dot" />&nbsp;Live</el-tag>
        </div>
        <el-scrollbar height="430px">
          <el-timeline class="tl">
            <el-timeline-item
              v-for="(e, i) in data.feed" :key="i"
              :color="e.color" :timestamp="e.time" placement="top"
            >
              <span class="tl-name">{{ e.name }}</span>
              <span class="tl-email">{{ e.email }}</span>
              <el-tag size="small" :color="e.color + '22'" :style="{ color: e.color, border: 'none' }" class="tl-ev">
                {{ e.label }}
              </el-tag>
            </el-timeline-item>
          </el-timeline>
        </el-scrollbar>
      </div>

      <!-- 目标状态表 -->
      <div class="pl-card">
        <div class="card-title">目标状态（{{ data.targets.length }}）</div>
        <el-table :data="data.targets" size="small" max-height="430" style="width: 100%">
          <el-table-column prop="name" label="姓名" width="100" />
          <el-table-column prop="email" label="邮箱" min-width="180" show-overflow-tooltip />
          <el-table-column prop="position" label="职位" width="110" />
          <el-table-column label="最新状态" width="110">
            <template #default="{ row }">
              <el-tag v-if="row.latest.label" size="small" :color="row.latest.color + '22'" :style="{ color: row.latest.color, border: 'none' }">
                {{ row.latest.label }}
              </el-tag>
              <span v-else class="no-event">未触达</span>
            </template>
          </el-table-column>
          <el-table-column label="事件数" width="70" align="right">
            <template #default="{ row }">{{ row.events.length }}</template>
          </el-table-column>
          <el-table-column type="expand">
            <template #default="{ row }">
              <div class="target-events">
                <div v-for="(e, i) in row.events" :key="i" class="te-row">
                  <span class="te-dot" :style="{ background: e.color }" />
                  <span class="te-label">{{ e.label }}</span>
                  <span class="te-time">{{ e.time }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, Download } from '@element-plus/icons-vue'
import request from '@/api'

const route = useRoute()
const id = Number(route.params.id)
const campaign = ref(null)
const statusType = { 进行中: 'success', 已完成: 'info', 待执行: 'warning' }

const data = ref({ targets: [], feed: [], stats: {} })

onMounted(async () => {
  try {
    const res = await request.get(`/campaigns/${id}`)
    campaign.value = res.data.info
    data.value = { targets: res.data.targets, feed: res.data.feed, stats: res.data.stats }
  } catch {
    ElMessage.error('加载演练详情失败，请检查后端连接')
  }
})

const statCards = computed(() => {
  const s = data.value.stats
  const base = Math.max(s.sent || 0, 1)
  return [
    { label: '已发送', value: s.sent || 0, color: '#5b8ff9', pct: 100 },
    { label: '打开邮件', value: s.opened || 0, color: '#5ad8a6', pct: ((s.opened || 0) / base) * 100 },
    { label: '点击链接', value: s.clicked || 0, color: '#f6bd16', pct: ((s.clicked || 0) / base) * 100 },
    { label: '提交凭据', value: s.submitted || 0, color: '#e8684a', pct: ((s.submitted || 0) / base) * 100 },
    { label: '举报邮件', value: s.reported || 0, color: '#00c896', pct: ((s.reported || 0) / base) * 100 }
  ]
})
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.crumb { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--pl-text-dim); margin-bottom: 6px; }
.st-tag { margin-left: 10px; vertical-align: 3px; }
.stat-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 14px; }
.stat-card { padding: 14px 16px; }
.s-num { font-size: 24px; font-weight: 700; }
.s-label { font-size: 12px; color: var(--pl-text-dim); margin: 2px 0 10px; }
.s-bar { height: 4px; background: #1d2530; border-radius: 2px; overflow: hidden; }
.s-bar-in { height: 100%; border-radius: 2px; }
.detail-grid { display: grid; grid-template-columns: 380px 1fr; gap: 14px; }
.card-title { font-size: 14px; font-weight: 600; margin-bottom: 12px; display: flex; align-items: center; gap: 10px; }
.tl { padding-left: 4px; }
.tl-name { font-weight: 600; margin-right: 8px; }
.tl-email { color: var(--pl-text-dim); font-size: 12px; margin-right: 8px; }
.tl-ev { margin-left: 4px; }
.target-events { padding: 8px 16px; background: var(--pl-bg-soft); border-radius: 8px; }
.te-row { display: flex; align-items: center; gap: 10px; padding: 5px 0; font-size: 12px; }
.te-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.te-label { width: 90px; }
.te-time { color: var(--pl-text-dim); }
.no-event { color: var(--pl-text-dim); font-size: 12px; }
</style>
