<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">演练任务</h2>
        <p class="pl-page-sub">创建批量钓鱼演练，Celery 队列定时投递邮件</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openWizard">创建演练</el-button>
    </div>

    <div class="pl-card">
      <el-table :data="list" style="width: 100%" @row-click="(row) => $router.push(`/campaigns/${row.id}`)" class="clickable-table">
        <el-table-column prop="name" label="任务名称" min-width="180">
          <template #default="{ row }">
            <el-link type="primary" :underline="false">{{ row.name }}</el-link>
          </template>
        </el-table-column>
        <el-table-column prop="site" label="钓鱼站点" width="130" />
        <el-table-column prop="targets" label="目标人数" width="90" align="right" />
        <el-table-column label="投递进度" min-width="160">
          <template #default="{ row }">
            <el-progress :percentage="row.targets ? Math.round((row.sent / row.targets) * 100) : 0" :stroke-width="8" />
          </template>
        </el-table-column>
        <el-table-column label="打开/点击/提交" width="150" align="center">
          <template #default="{ row }">
            <span class="metric">{{ row.opened }}</span> /
            <span class="metric warn">{{ row.clicked }}</span> /
            <span class="metric danger">{{ row.submitted }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="statusType[row.status]" effect="dark">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="period" label="演练周期" width="150" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="$router.push('/dashboard')">数据</el-button>
            <el-button size="small" text type="primary" @click="$router.push('/reports')">报告</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建向导 -->
    <el-dialog v-model="visible" title="创建演练任务" width="680px" :close-on-click-modal="false">
      <el-steps :active="step" align-center class="wizard-steps">
        <el-step title="选择场景" />
        <el-step title="目标人员" />
        <el-step title="投递设置" />
      </el-steps>

      <div v-show="step === 0" class="step-pane">
        <el-form label-position="top">
          <el-form-item label="任务名称">
            <el-input v-model="form.name" placeholder="如：2026Q3 全员钓鱼演练" />
          </el-form-item>
          <el-form-item label="邮件模板（Email Template）">
            <el-select v-model="form.templateId" style="width: 100%" placeholder="选择邮件模板" @change="onTplChange">
              <el-option v-for="t in emailTemplates" :key="t.id" :label="`${t.name} · ${t.subject}`" :value="t.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="钓鱼落地页（Landing Page）">
            <el-select v-model="form.siteId" style="width: 100%" placeholder="选择已克隆站点">
              <el-option v-for="s in mySites" :key="s.id" :label="s.name" :value="s.id" />
            </el-select>
          </el-form-item>
        </el-form>
      </div>

      <div v-show="step === 1" class="step-pane">
        <el-form label-position="top">
          <el-form-item label="目标分组（Users & Groups）">
            <el-checkbox-group v-model="form.groupIds" class="group-list">
              <div v-for="g in targetGroups" :key="g.id" class="group-item">
                <el-checkbox :value="g.id">
                  <span class="g-name">{{ g.name }}</span>
                  <span class="g-count">{{ g.count }} 人</span>
                </el-checkbox>
              </div>
            </el-checkbox-group>
          </el-form-item>
          <el-alert type="success" :closable="false" show-icon
            :title="`共选中 ${selectedCount} 名目标人员，分组可在「目标人员」页管理（CSV 导入）`" />
        </el-form>
      </div>

      <div v-show="step === 2" class="step-pane">
        <el-form label-position="top">
          <el-form-item label="发送配置（Sending Profile）">
            <el-select v-model="form.profileId" style="width: 100%">
              <el-option v-for="p in sendingProfiles" :key="p.id" :label="`${p.name} · ${p.host}`" :value="p.id" />
            </el-select>
          </el-form-item>
          <div class="row-2">
            <el-form-item label="启动时间（Launch Date）">
              <el-date-picker v-model="form.launch" type="datetime" placeholder="立即" style="width: 100%" />
            </el-form-item>
            <el-form-item label="截止发送（Send Emails By）">
              <el-date-picker v-model="form.sendBy" type="datetime" placeholder="可选，控制发送速率" style="width: 100%" />
            </el-form-item>
          </div>
          <el-form-item label="发送速率（封/分钟）">
            <el-slider v-model="form.rate" :min="5" :max="100" :step="5" show-input />
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <el-button :disabled="step === 0" @click="step--">上一步</el-button>
        <el-button v-if="step < 2" type="primary" :disabled="!canNext" @click="step++">下一步</el-button>
        <el-button v-else type="primary" :loading="creating" @click="create">启动演练</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import request from '@/api'

const list = ref([])
const mySites = ref([])
const emailTemplates = ref([])
const targetGroups = ref([])
const sendingProfiles = ref([])
const statusType = { 进行中: 'success', 已完成: 'info', 待执行: 'warning' }

const visible = ref(false)
const step = ref(0)
const creating = ref(false)
const form = reactive({
  name: '', templateId: null, siteId: null, groupIds: [],
  profileId: null, launch: null, sendBy: null, rate: 30
})

const selectedCount = computed(() =>
  targetGroups.value.filter((g) => form.groupIds.includes(g.id)).reduce((sum, g) => sum + g.count, 0)
)
const canNext = computed(() => {
  if (step.value === 0) return form.name && form.templateId && form.siteId
  if (step.value === 1) return form.groupIds.length > 0
  return form.profileId
})

onMounted(async () => {
  try {
    const [c, s, t, g, p] = await Promise.all([
      request.get('/campaigns'),
      request.get('/sites'),
      request.get('/templates'),
      request.get('/targets'),
      request.get('/profiles')
    ])
    list.value = c.data
    mySites.value = s.data
    emailTemplates.value = t.data
    targetGroups.value = g.data
    sendingProfiles.value = p.data
  } catch {
    ElMessage.error('后端未连接，无法加载演练数据')
  }
})

function onTplChange() {}
function openWizard() {
  step.value = 0
  Object.assign(form, {
    name: '', templateId: null, siteId: null, groupIds: [],
    profileId: null, launch: null, sendBy: null, rate: 30
  })
  visible.value = true
}

async function create() {
  creating.value = true
  try {
    const res = await request.post('/campaigns', {
      name: form.name,
      site_id: form.siteId,
      template_id: form.templateId,
      profile_id: form.profileId,
      group_ids: form.groupIds,
      launch: form.launch,
      send_by: form.sendBy,
      rate: form.rate
    })
    list.value.unshift(res.data)
    visible.value = false
    ElMessage.success('演练任务已创建并进入投递队列')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败，请检查后端连接')
  } finally {
    creating.value = false
  }
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.metric { font-weight: 600; }
.metric.warn { color: #f6bd16; }
.metric.danger { color: #e8684a; }
.wizard-steps { margin-bottom: 24px; }
.step-pane { min-height: 300px; }
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.group-list { display: flex; flex-direction: column; gap: 8px; width: 100%; }
.group-item {
  border: 1px solid var(--pl-border); border-radius: 8px; padding: 10px 14px;
}
.group-item:hover { border-color: var(--pl-accent); }
.g-name { font-weight: 600; margin-right: 10px; }
.g-count { color: var(--pl-text-dim); font-size: 12px; }
.clickable-table :deep(tbody tr) { cursor: pointer; }
</style>
