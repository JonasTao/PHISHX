<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">数据报表</h2>
        <p class="pl-page-sub">自动生成 PDF 演练报告（ReportLab / WeasyPrint）</p>
      </div>
      <el-button type="primary" :icon="DocumentAdd" @click="visible = true">生成报告</el-button>
    </div>

    <div class="report-grid">
      <div v-for="r in list" :key="r.id" class="pl-card report-card">
        <div class="r-icon"><el-icon :size="30" color="#e8684a"><Document /></el-icon></div>
        <div class="r-title">{{ r.title }}</div>
        <div class="r-meta">{{ r.campaign }} · {{ r.date }} · {{ r.size }}</div>
        <div class="r-actions">
          <el-button size="small" @click="preview(r)">预览大纲</el-button>
          <el-button size="small" type="primary" plain @click="download(r)">下载 PDF</el-button>
        </div>
      </div>
    </div>

    <!-- 生成弹窗 -->
    <el-dialog v-model="visible" title="生成演练报告" width="520px">
      <el-form label-position="top">
        <el-form-item label="选择演练任务">
          <el-select v-model="genCampaign" style="width: 100%" placeholder="选择任务">
            <el-option v-for="c in campaigns" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="报告章节">
          <el-checkbox-group v-model="sections">
            <el-checkbox v-for="s in allSections" :key="s" :value="s">{{ s }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="generating" :disabled="!genCampaign || !sections.length" @click="generate">
          {{ generating ? 'AI 撰写中…' : '生成' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 大纲抽屉 -->
    <el-drawer v-model="drawer" :title="current?.title" size="400px">
      <ol class="outline">
        <li v-for="(s, i) in allSections" :key="i">
          <div class="o-title">{{ s }}</div>
          <div class="o-desc">{{ outlineDesc[i] }}</div>
        </li>
      </ol>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { DocumentAdd, Document } from '@element-plus/icons-vue'
import request from '@/api'

const list = ref([])
const campaigns = ref([])
const visible = ref(false)
const drawer = ref(false)
const generating = ref(false)
const genCampaign = ref(null)
const current = ref(null)

const allSections = ['演练介绍', '攻击流程', '用户统计', '风险排行', '改进建议']
const outlineDesc = [
  '演练目标、范围、时间窗口与授权说明',
  '钓鱼站点、投递路径、追踪与凭据捕获链路',
  '发送 / 打开 / 点击 / 提交漏斗与部门分布',
  '高风险用户 TOP 榜与 AI 风险评分',
  'AI 生成的针对性培训建议与复测计划'
]
const sections = ref([...allSections])

onMounted(async () => {
  try {
    const res = await request.get('/campaigns')
    campaigns.value = res.data
  } catch {
    ElMessage.error('后端未连接，无法加载演练列表')
  }
})

function preview(r) { current.value = r; drawer.value = true }
function download() { ElMessage.info('PDF 生成引擎（ReportLab）将在第二阶段接入') }

async function generate() {
  generating.value = true
  try {
    const res = await request.get(`/campaigns/${genCampaign.value}`)
    const info = res.data.info
    const s = res.data.stats
    list.value.unshift({
      id: Date.now(), title: `${info.name}报告`, campaign: info.name,
      date: new Date().toISOString().slice(0, 10),
      size: `${(1.2 + (s.total || 0) / 500).toFixed(1)} MB`
    })
    visible.value = false
    ElMessage.success('报告生成完成')
  } catch {
    ElMessage.error('生成失败，请检查后端连接')
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.report-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }
.report-card { display: flex; flex-direction: column; gap: 8px; }
.r-icon {
  width: 52px; height: 52px; border-radius: 10px;
  background: rgba(232, 104, 74, 0.1); display: flex; align-items: center; justify-content: center;
}
.r-title { font-weight: 600; }
.r-meta { font-size: 12px; color: var(--pl-text-dim); }
.r-actions { margin-top: 6px; }
.outline { margin: 0; padding-left: 20px; }
.outline li { margin-bottom: 16px; }
.o-title { font-weight: 600; }
.o-desc { font-size: 12px; color: var(--pl-text-dim); margin-top: 4px; }
</style>
