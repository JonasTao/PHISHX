<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">发送配置</h2>
        <p class="pl-page-sub">SMTP 中继 / SSL-TLS-STARTTLS / 连接检测 / 测试邮件</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openEditor()">新建配置</el-button>
    </div>

    <div class="profile-grid">
      <div v-for="p in list" :key="p.id" class="pl-card profile-card">
        <div class="p-head">
          <div class="p-title-row">
            <el-icon :size="22" color="#5b8ff9"><Message /></el-icon>
            <span class="p-name">{{ p.name }}</span>
          </div>
          <div class="p-tags">
            <el-tag :type="encryptionTagType[p.encryption]" effect="dark" size="small">
              {{ encryptionLabel[p.encryption] || p.encryption }}
            </el-tag>
            <el-tag v-if="p.usage_count > 0" type="warning" effect="plain" size="small">
              已被 {{ p.usage_count }} 个演练使用
            </el-tag>
          </div>
        </div>

        <el-descriptions :column="2" size="small" class="p-desc">
          <el-descriptions-item label="主机">{{ p.host }}:{{ p.port }}</el-descriptions-item>
          <el-descriptions-item label="账号">
            <span v-if="p.username">{{ p.username }}</span>
            <span v-else class="none">未设置</span>
          </el-descriptions-item>
          <el-descriptions-item label="发件人">
            <span v-if="p.from">{{ p.from }}</span>
            <span v-else class="none">未设置</span>
          </el-descriptions-item>
          <el-descriptions-item label="回复地址">
            <span v-if="p.reply_to">{{ p.reply_to }}</span>
            <span v-else class="none">未设置</span>
          </el-descriptions-item>
          <el-descriptions-item label="超时">{{ p.smtp_timeout }}s</el-descriptions-item>
          <el-descriptions-item label="修改时间">{{ p.modified }}</el-descriptions-item>
        </el-descriptions>

        <div v-if="p.headers && p.headers.length" class="headers-row">
          <span class="headers-label">自定义头：</span>
          <el-tag v-for="h in p.headers" :key="h.key" size="small" effect="plain" class="h-tag">
            {{ h.key }}: {{ h.value }}
          </el-tag>
        </div>

        <div class="p-actions">
          <el-button size="small" :loading="checkingId === p.id" @click="checkConnection(p)">
            连接检测
          </el-button>
          <el-button size="small" type="primary" :loading="testingId === p.id" @click="sendTest(p)">
            发送测试邮件
          </el-button>
          <div class="spacer" />
          <el-button size="small" text type="primary" @click="openEditor(p)">编辑</el-button>
          <el-button size="small" text type="primary" @click="cloneProfile(p)">克隆</el-button>
          <el-button size="small" text type="danger" @click="remove(p)">删除</el-button>
        </div>
      </div>
    </div>

    <!-- 编辑器 -->
    <el-dialog v-model="visible" :title="form.id ? '编辑配置' : '新建配置'" width="680px" :close-on-click-modal="false">
      <el-form label-position="top">
        <div class="row-2">
          <el-form-item label="配置名称">
            <el-input v-model="form.name" placeholder="smtp-relay-03" />
          </el-form-item>
          <el-form-item label="加密方式">
            <el-select v-model="form.encryption" style="width: 100%">
              <el-option label="STARTTLS (推荐)" value="starttls" />
              <el-option label="SSL/TLS (465)" value="ssl" />
              <el-option label="TLS (587)" value="tls" />
              <el-option label="无加密 (仅测试)" value="none" />
            </el-select>
          </el-form-item>
        </div>

        <div class="row-2">
          <el-form-item label="SMTP 主机">
            <el-input v-model="form.host" placeholder="smtp.example.com" />
          </el-form-item>
          <el-form-item label="端口">
            <el-input-number v-model="form.port" :min="1" :max="65535" style="width: 100%" />
          </el-form-item>
        </div>

        <div class="row-2">
          <el-form-item label="SMTP 账号">
            <el-input v-model="form.username" placeholder="user@example.com" />
          </el-form-item>
          <el-form-item label="SMTP 密码">
            <el-input v-model="form.password" type="password" show-password
              :placeholder="form.id ? '留空则不修改' : '密码'" />
          </el-form-item>
        </div>

        <div class="row-2">
          <el-form-item label="发件人地址 (From)">
            <el-input v-model="form.from" placeholder="hr@example-corp.com" />
          </el-form-item>
          <el-form-item label="回复地址 (Reply-To)">
            <el-input v-model="form.reply_to" placeholder="可选，收件人回复到此地址" />
          </el-form-item>
        </div>

        <el-form-item label="超时时间（秒）">
          <el-slider v-model="form.smtp_timeout" :min="5" :max="120" :step="5" show-input />
        </el-form-item>

        <el-form-item label="自定义请求头（伪装邮件客户端指纹）">
          <div v-for="(h, i) in form.headers" :key="i" class="header-row">
            <el-input v-model="h.key" placeholder="X-Mailer" style="width: 200px" />
            <el-input v-model="h.value" placeholder="Microsoft Outlook 16.0" />
            <el-button type="danger" text :icon="Delete" @click="form.headers.splice(i, 1)" />
          </div>
          <el-button size="small" :icon="Plus" text @click="addHeader">添加请求头</el-button>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- 测试邮件弹窗 -->
    <el-dialog v-model="testVisible" title="发送测试邮件" width="420px" :close-on-click-modal="false">
      <el-form label-position="top">
        <el-form-item label="收件邮箱">
          <el-input v-model="testForm.email" placeholder="test@example.com" />
        </el-form-item>
        <el-form-item label="邮件主题">
          <el-input v-model="testForm.subject" placeholder="测试邮件" />
        </el-form-item>
        <el-form-item label="HTML 内容">
          <textarea v-model="testForm.html" class="test-editor" spellcheck="false" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="testVisible = false">取消</el-button>
        <el-button type="primary" :loading="testSending" @click="doSendTest">发送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, ElNotification } from 'element-plus'
import { Message, Plus, Delete } from '@element-plus/icons-vue'
import request from '@/api'

const list = ref([])
const visible = ref(false)
const testVisible = ref(false)
const saving = ref(false)
const testingId = ref(null)
const checkingId = ref(null)
const testSending = ref(false)

const encryptionLabel = { ssl: 'SSL', tls: 'TLS', starttls: 'STARTTLS', none: '无加密' }
const encryptionTagType = { ssl: 'danger', tls: 'warning', starttls: 'success', none: 'info' }

const form = reactive({
  id: null, name: '', host: '', port: 587, encryption: 'starttls',
  username: '', password: '', from: '', reply_to: '',
  smtp_timeout: 30, headers: [],
})

const testForm = reactive({ email: '', subject: '测试邮件 - PHISHX · 影钩', html: '<p>这是一封来自 PHISHX · 影钩 的测试邮件。</p>' })

onMounted(async () => {
  try {
    const res = await request.get('/profiles')
    list.value = res.data
  } catch {
    ElMessage.error('后端未连接，无法加载发送配置')
  }
})

function resetForm() {
  Object.assign(form, {
    id: null, name: '', host: '', port: 587, encryption: 'starttls',
    username: '', password: '', from: '', reply_to: '',
    smtp_timeout: 30, headers: [],
  })
}

function openEditor(row = null) {
  resetForm()
  if (row) {
    Object.assign(form, {
      id: row.id, name: row.name, host: row.host,
      port: row.port || 587, encryption: row.encryption || 'starttls',
      username: row.username || '', password: '',
      from: row.from || '', reply_to: row.reply_to || '',
      smtp_timeout: row.smtp_timeout || 30,
      headers: row.headers ? row.headers.map(h => ({ ...h })) : [],
    })
  }
  visible.value = true
}

function addHeader() {
  form.headers.push({ key: '', value: '' })
}

async function save() {
  if (!form.name || !form.host) {
    ElMessage.warning('请填写配置名称和 SMTP 主机')
    return
  }
  saving.value = true
  const payload = {
    name: form.name, host: form.host, port: form.port,
    encryption: form.encryption, username: form.username,
    password: form.password, from_addr: form.from,
    reply_to: form.reply_to, smtp_timeout: form.smtp_timeout,
    headers: form.headers.filter(h => h.key),
  }
  try {
    if (form.id) {
      const res = await request.put(`/profiles/${form.id}`, payload)
      const i = list.value.findIndex(p => p.id === form.id)
      if (i >= 0) list.value[i] = res.data
    } else {
      const res = await request.post('/profiles', payload)
      list.value.push(res.data)
    }
    visible.value = false
    ElMessage.success('配置已保存')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

async function checkConnection(row) {
  checkingId.value = row.id
  try {
    const res = await request.post(`/profiles/${row.id}/check`)
    if (res.data.connected) {
      ElNotification({
        title: '连接成功',
        message: res.data.details,
        type: 'success',
        duration: 4000,
      })
    } else {
      ElNotification({
        title: '连接失败',
        message: res.data.message + '：' + res.data.details,
        type: 'error',
        duration: 5000,
      })
    }
  } catch (e) {
    ElNotification({
      title: '连接检测失败',
      message: e.response?.data?.detail || '未知错误',
      type: 'error',
    })
  } finally {
    checkingId.value = null
  }
}

function sendTest(row) {
  testingId.value = row.id
  Object.assign(testForm, { email: '', subject: '测试邮件 - PHISHX · 影钩', html: '<p>这是一封来自 PHISHX · 影钩 的测试邮件。</p>' })
  testVisible.value = true
}

async function doSendTest() {
  if (!testForm.email) {
    ElMessage.warning('请输入收件邮箱')
    return
  }
  testSending.value = true
  try {
    const currentId = testingId.value
    const res = await request.post(`/profiles/${currentId}/test`, testForm)
    ElNotification({
      title: '测试邮件已发送',
      message: res.data.details,
      type: 'success',
      duration: 4000,
    })
    testVisible.value = false
  } catch (e) {
    const detail = e.response?.data?.detail
    let msg = '发送失败'
    if (typeof detail === 'object' && detail?.message) {
      msg = detail.message + '：' + (detail.details || '')
    } else if (typeof detail === 'string') {
      msg = detail
    }
    ElNotification({
      title: '发送失败',
      message: msg,
      type: 'error',
      duration: 5000,
    })
  } finally {
    testSending.value = false
    testingId.value = null
  }
}

async function cloneProfile(row) {
  try {
    const res = await request.post(`/profiles/${row.id}/clone`)
    list.value.push(res.data)
    ElMessage.success(`已克隆配置「${row.name}」`)
  } catch {
    ElMessage.error('克隆失败')
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除配置「${row.name}」？`, '提示', { type: 'warning' })
    await request.delete(`/profiles/${row.id}`)
    list.value = list.value.filter(p => p.id !== row.id)
    ElMessage.success('已删除')
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  }
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.profile-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 14px; }
.profile-card { display: flex; flex-direction: column; gap: 10px; }
.p-head { display: flex; flex-direction: column; gap: 8px; }
.p-title-row { display: flex; align-items: center; gap: 10px; }
.p-name { font-weight: 700; font-size: 15px; flex: 1; }
.p-tags { display: flex; gap: 6px; flex-wrap: wrap; }
.p-desc { padding: 4px 0; }
.headers-row { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; }
.headers-label { font-size: 12px; color: var(--pl-text-dim); margin-right: 4px; }
.h-tag { margin-right: 2px; font-family: monospace; }
.none { color: var(--pl-text-dim); }
.p-actions { display: flex; gap: 6px; align-items: center; border-top: 1px solid var(--pl-border); padding-top: 12px; }
.spacer { flex: 1; }
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.header-row { display: flex; gap: 8px; margin-bottom: 8px; align-items: center; }
.test-editor {
  width: 100%; min-height: 120px; padding: 8px;
  border: 1px solid var(--pl-border); border-radius: 4px;
  font-family: monospace; font-size: 13px; resize: vertical;
}
</style>
