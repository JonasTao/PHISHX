<template>
  <div>
    <h2 class="pl-page-title">数据总览</h2>
    <p class="pl-page-sub">{{ subtitle }}</p>

    <div class="stat-row">
      <div v-for="s in cards" :key="s.label" class="pl-card stat-card">
        <div class="stat-icon" :style="{ background: s.bg }">
          <el-icon :size="20" :color="s.color"><component :is="s.icon" /></el-icon>
        </div>
        <div>
          <div class="stat-value">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
        <div class="stat-rate" :class="{ danger: s.danger }">{{ s.rate }}</div>
      </div>
    </div>

    <div class="grid-2">
      <div class="pl-card">
        <div class="chart-title">演练转化漏斗</div>
        <div ref="funnelRef" class="chart" />
      </div>
      <div class="pl-card">
        <div class="chart-title">近 7 日风险趋势</div>
        <div ref="trendRef" class="chart" />
      </div>
    </div>

    <div class="grid-2">
      <div class="pl-card">
        <div class="chart-title">部门凭据提交分布</div>
        <div ref="deptRef" class="chart" />
      </div>
      <div class="pl-card">
        <div class="chart-title">AI 风险洞察</div>
        <ul class="insight">
          <li v-for="(i, idx) in insights" :key="idx">
            <el-tag :type="i.type" size="small" effect="dark">{{ i.tag }}</el-tag>
            <span>{{ i.text }}</span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import request from '@/api'
import { dashStats as mockDash, trend7d as mockTrend, deptRisk as mockDept } from '@/api/mock'

const dash = ref({ ...mockDash })
const trend = ref({ ...mockTrend })
const deptRisk = ref([...mockDept])
const subtitle = ref('正在加载演练数据…')

const cards = computed(() => [
  { label: '发送邮件', value: dash.value.sent, icon: 'Promotion', color: '#5b8ff9', bg: 'rgba(91,143,249,.12)', rate: '100%' },
  { label: '打开', value: dash.value.opened, icon: 'View', color: '#5ad8a6', bg: 'rgba(90,216,166,.12)', rate: pct(dash.value.opened) },
  { label: '点击链接', value: dash.value.clicked, icon: 'Pointer', color: '#f6bd16', bg: 'rgba(246,189,22,.12)', rate: pct(dash.value.clicked) },
  { label: '提交凭据', value: dash.value.submitted, icon: 'Key', color: '#e8684a', bg: 'rgba(232,104,74,.12)', rate: pct(dash.value.submitted), danger: true },
  { label: '主动举报', value: dash.value.reported, icon: 'BellFilled', color: '#a855f7', bg: 'rgba(168,85,247,.12)', rate: pct(dash.value.reported) }
])
const pct = (v) => (dash.value.sent ? ((v / dash.value.sent) * 100).toFixed(1) : '0.0') + '%'

const insights = [
  { tag: '高风险', type: 'danger', text: '财务部凭据提交率 22.4%，显著高于全员均值，建议专项培训。' },
  { tag: '攻击点', type: 'warning', text: '「薪资调整」主题打开率最高（86%），紧迫感话术效果显著。' },
  { tag: '趋势', type: 'success', text: '主动举报率较上季度提升 3.2%，安全意识持续改善。' },
  { tag: '建议', type: 'info', text: '建议对 80 名提交凭据用户推送针对性微课并复测。' }
]

const funnelRef = ref()
const trendRef = ref()
const deptRef = ref()
let charts = []

const baseText = { color: '#8b98a9' }

async function loadData() {
  try {
    const [d, t, dept, camps] = await Promise.all([
      request.get('/stats/dashboard'),
      request.get('/stats/trend'),
      request.get('/stats/dept-risk'),
      request.get('/campaigns')
    ])
    dash.value = { sent: d.data.sent, opened: d.data.opened, clicked: d.data.clicked, submitted: d.data.submitted, reported: d.data.reported }
    trend.value = t.data
    if (dept.data?.length) deptRisk.value = dept.data
    const running = (camps.data || []).find((c) => c.status === '进行中') || camps.data?.[0]
    subtitle.value = running
      ? `当前演练：${running.name}（${running.period}）· 站点 ${d.data.sites} 个 · 隧道运行中 ${d.data.tunnelsRunning} 条`
      : `站点 ${d.data.sites} 个 · 隧道运行中 ${d.data.tunnelsRunning} 条 · 演练 ${d.data.campaigns} 次`
  } catch {
    subtitle.value = '后端未连接，展示演示数据'
  }
}

onMounted(async () => {
  await loadData()

  const funnel = echarts.init(funnelRef.value)
  funnel.setOption({
    tooltip: { trigger: 'item' },
    color: ['#5b8ff9', '#5ad8a6', '#f6bd16', '#e8684a'],
    series: [{
      type: 'funnel', left: '10%', width: '80%', sort: 'descending', gap: 4,
      label: { color: '#e6edf3', formatter: '{b}: {c}' },
      data: [
        { name: '发送', value: dash.value.sent },
        { name: '打开', value: dash.value.opened },
        { name: '点击', value: dash.value.clicked },
        { name: '提交凭据', value: dash.value.submitted }
      ]
    }]
  })

  const trendChart = echarts.init(trendRef.value)
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['点击', '提交凭据'], textStyle: baseText, top: 0 },
    grid: { left: 40, right: 16, top: 34, bottom: 28 },
    xAxis: { type: 'category', data: trend.value.days, axisLabel: baseText, axisLine: { lineStyle: { color: '#2a3542' } } },
    yAxis: { type: 'value', axisLabel: baseText, splitLine: { lineStyle: { color: '#1d2530' } } },
    series: [
      { name: '点击', type: 'line', smooth: true, data: trend.value.clicked, color: '#f6bd16', areaStyle: { opacity: 0.12 } },
      { name: '提交凭据', type: 'line', smooth: true, data: trend.value.submitted, color: '#e8684a', areaStyle: { opacity: 0.12 } }
    ]
  })

  const dept = echarts.init(deptRef.value)
  dept.setOption({
    tooltip: {},
    grid: { left: 100, right: 16, top: 16, bottom: 28 },
    xAxis: { type: 'value', axisLabel: baseText, splitLine: { lineStyle: { color: '#1d2530' } } },
    yAxis: { type: 'category', data: deptRisk.value.map((d) => d.dept), axisLabel: baseText, axisLine: { lineStyle: { color: '#2a3542' } } },
    series: [{
      type: 'bar', data: deptRisk.value.map((d) => d.value), barWidth: 14,
      itemStyle: { borderRadius: [0, 7, 7, 0], color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: '#00a8cc' }, { offset: 1, color: '#a855f7' }]) },
      label: { show: true, position: 'right', color: '#8b98a9' }
    }]
  })

  charts = [funnel, trendChart, dept]
  window.addEventListener('resize', resize)
})

function resize() { charts.forEach((c) => c.resize()) }
onBeforeUnmount(() => {
  window.removeEventListener('resize', resize)
  charts.forEach((c) => c.dispose())
})
</script>

<style scoped>
.stat-row {
  display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 14px;
}
.stat-card { display: flex; align-items: center; gap: 12px; position: relative; }
.stat-icon {
  width: 42px; height: 42px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
}
.stat-value { font-size: 22px; font-weight: 700; }
.stat-label { font-size: 12px; color: var(--pl-text-dim); }
.stat-rate { position: absolute; right: 14px; top: 14px; font-size: 12px; color: #5ad8a6; }
.stat-rate.danger { color: #e8684a; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }
.chart-title { font-size: 14px; font-weight: 600; margin-bottom: 8px; }
.chart { height: 260px; }
.insight { margin: 4px 0 0; padding: 0; list-style: none; }
.insight li {
  display: flex; gap: 10px; align-items: flex-start;
  padding: 10px 0; border-bottom: 1px dashed var(--pl-border);
  color: #b6c2cf; font-size: 13px; line-height: 1.5;
}
.insight li:last-child { border-bottom: none; }
.insight .el-tag { flex-shrink: 0; margin-top: 1px; }
</style>
