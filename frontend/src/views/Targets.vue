<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">目标人员</h2>
        <p class="pl-page-sub">对标 GoPhish Users & Groups：分组管理 + CSV 批量导入</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新建分组</el-button>
    </div>

    <div class="pl-card">
      <el-table :data="groups" style="width: 100%" @expand-change="onExpand">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div class="member-wrap">
              <div class="member-bar">
                <span class="member-title">成员列表（{{ row.members.length }} / {{ row.count }}）</span>
                <div>
                  <el-button size="small" :icon="Upload" @click="csvGroup = row; csvVisible = true">CSV 导入</el-button>
                  <el-button size="small" :icon="Download" @click="exportCsv(row)">导出</el-button>
                </div>
              </div>
              <el-table :data="row.members" size="small" max-height="300">
                <el-table-column prop="lastName" label="姓" width="100" />
                <el-table-column prop="firstName" label="名" width="100" />
                <el-table-column prop="email" label="邮箱" min-width="220" />
                <el-table-column prop="position" label="职位" width="140" />
              </el-table>
              <el-empty v-if="!row.members.length" description="暂无成员，请 CSV 导入" :image-size="60" />
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="分组名称" min-width="160" />
        <el-table-column prop="count" label="成员数" width="100" align="right" />
        <el-table-column prop="modified" label="修改时间" width="120" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="csvGroup = row; csvVisible = true">导入</el-button>
            <el-button size="small" text type="danger" @click="removeGroup(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- CSV 导入 -->
    <el-dialog v-model="csvVisible" :title="`CSV 导入 → ${csvGroup?.name || ''}`" width="560px">
      <el-alert type="info" :closable="false" show-icon class="csv-tip">
        <template #title>
          格式要求：First Name, Last Name, Email, Position（与 GoPhish CSV 格式一致）
        </template>
      </el-alert>
      <el-input v-model="csvText" type="textarea" :rows="8"
        placeholder="First Name,Last Name,Email,Position&#10;伟,张,zhang.wei@example.com,会计&#10;娜,李,li.na@example.com,出纳" />
      <div class="csv-preview" v-if="parsed.length">
        <el-tag type="success" effect="plain">解析出 {{ parsed.length }} 条有效记录</el-tag>
      </div>
      <template #footer>
        <el-button @click="csvVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!parsed.length" @click="doImport">导入 {{ parsed.length }} 人</el-button>
      </template>
    </el-dialog>

    <!-- 新建分组 -->
    <el-dialog v-model="createVisible" title="新建分组" width="440px">
      <el-input v-model="newName" placeholder="分组名称，如：研发部-2026" />
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!newName" @click="doCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload, Download } from '@element-plus/icons-vue'
import request from '@/api'

const groups = ref([])
const csvVisible = ref(false)
const csvGroup = ref(null)
const csvText = ref('')
const createVisible = ref(false)
const newName = ref('')

onMounted(load)

async function load() {
  try {
    const res = await request.get('/targets')
    groups.value = res.data
  } catch {
    ElMessage.error('后端未连接，无法加载目标分组')
  }
}

const parsed = computed(() =>
  csvText.value.split('\n')
    .map((l) => l.trim())
    .filter((l) => l && !/^first\s*name/i.test(l))
    .map((l) => l.split(/[,，]/).map((s) => s.trim()))
    .filter((cols) => cols.length >= 3 && cols[2].includes('@'))
    .map(([firstName, lastName, email, position = '']) => ({ firstName, lastName, email, position }))
)

async function doImport() {
  try {
    const res = await request.post(`/targets/${csvGroup.value.id}/import`, { csv: csvText.value })
    ElMessage.success(`已导入 ${res.data.imported} 名成员`)
    csvVisible.value = false
    csvText.value = ''
    await load()
  } catch {
    ElMessage.error('导入失败，请检查后端连接')
  }
}

function exportCsv(row) {
  const header = 'First Name,Last Name,Email,Position\n'
  const rows = row.members.map((m) => `${m.firstName},${m.lastName},${m.email},${m.position}`).join('\n')
  const blob = new Blob(['﻿' + header + rows], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `${row.name}.csv`
  a.click()
  URL.revokeObjectURL(a.href)
}

function openCreate() { newName.value = ''; createVisible.value = true }
async function doCreate() {
  try {
    const res = await request.post('/targets', { name: newName.value })
    groups.value.push(res.data)
    createVisible.value = false
    ElMessage.success('分组已创建')
  } catch {
    ElMessage.error('创建失败，请检查后端连接')
  }
}
async function removeGroup(row) {
  await ElMessageBox.confirm(`确定删除分组「${row.name}」？`, '提示', { type: 'warning' })
  try {
    await request.delete(`/targets/${row.id}`)
    groups.value = groups.value.filter((g) => g.id !== row.id)
    ElMessage.success('已删除')
  } catch {
    ElMessage.error('删除失败，请检查后端连接')
  }
}
function onExpand() {}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.member-wrap { padding: 10px 20px; background: var(--pl-bg-soft); border-radius: 8px; }
.member-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
.member-title { font-weight: 600; font-size: 13px; }
.csv-tip { margin-bottom: 12px; }
.csv-preview { margin-top: 10px; }
</style>
