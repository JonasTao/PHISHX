<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">邮件模板</h2>
        <p class="pl-page-sub">对标 GoPhish Email Templates：变量替换 + 追踪像素 + 信封发件人 · 预置 8 个经典钓鱼场景</p>
      </div>
      <div class="head-actions">
        <el-select v-model="filterCategory" placeholder="全部分类" clearable style="width: 160px">
          <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
        </el-select>
        <el-button type="primary" :icon="Plus" @click="openEditor()">新建模板</el-button>
      </div>
    </div>

    <div class="pl-card">
      <el-table :data="filtered" style="width: 100%">
        <el-table-column prop="name" label="模板名称" min-width="160">
          <template #default="{ row }">
            <span>{{ row.name }}</span>
            <el-tag v-if="row.is_builtin" size="small" type="warning" effect="plain" style="margin-left: 6px;">内置</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="分类" width="120">
          <template #default="{ row }">
            <el-tag size="small" effect="light">{{ row.category || '自定义' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="subject" label="邮件主题" min-width="220" show-overflow-tooltip />
        <el-table-column prop="envelope" label="信封发件人" min-width="180" />
        <el-table-column label="追踪" width="80" align="center">
          <template #default="{ row }">
            <el-tag :type="row.tracking ? 'success' : 'info'" size="small" effect="dark">
              {{ row.tracking ? '开启' : '关闭' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="modified" label="修改时间" width="110" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button size="small" text type="primary" @click="openPreview(row)">预览</el-button>
            <el-button size="small" text type="primary" @click="openEditor(row)">编辑</el-button>
            <el-button size="small" text type="primary" @click="cloneTpl(row)">克隆</el-button>
            <el-button size="small" text type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 编辑器（左右分屏） -->
    <el-dialog v-model="editorVisible" :title="form.id ? '编辑模板' : '新建模板'" width="960px" :close-on-click-modal="false" top="3vh">
      <div class="editor-layout">
        <div class="editor-form">
          <el-form label-position="top">
            <div class="row-2">
              <el-form-item label="模板名称">
                <el-input v-model="form.name" placeholder="如：薪资调整确认" :disabled="form.is_builtin" />
              </el-form-item>
              <el-form-item label="分类">
                <el-select v-model="form.category" style="width: 100%" allow-create filterable default-first-option :disabled="form.is_builtin">
                  <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
                  <el-option label="自定义" value="自定义" />
                </el-select>
              </el-form-item>
            </div>
            <div class="row-2">
              <el-form-item label="信封发件人 (Envelope Sender)">
                <el-input v-model="form.envelope" placeholder="hr@example-corp.com" :disabled="form.is_builtin" />
              </el-form-item>
              <el-form-item label="追踪图片">
                <el-switch v-model="form.tracking" active-text="开启" inactive-text="关闭" :disabled="form.is_builtin" />
              </el-form-item>
            </div>
            <el-form-item label="邮件主题">
              <el-input v-model="form.subject" placeholder="支持变量，如：{{'{{.FirstName}}'}}，您的密码即将过期" :disabled="form.is_builtin" />
            </el-form-item>

            <el-form-item>
              <template #label>
                HTML 内容
                <el-tooltip content="点击变量插入到光标位置" placement="top">
                  <el-icon class="var-hint"><QuestionFilled /></el-icon>
                </el-tooltip>
              </template>
              <div class="var-bar">
                <el-tag
                  v-for="v in templateVars" :key="v" size="small" effect="plain"
                  class="var-tag" @click="insertVar(v)"
                >{{ v }}</el-tag>
              </div>
              <textarea
                ref="htmlEditorRef"
                v-model="form.html"
                class="html-editor"
                spellcheck="false"
                :disabled="form.is_builtin"
                placeholder="<p>{{'{{.FirstName}}'}}，您好：</p><p>请点击 <a href=&quot;{{'{{.URL}}'}}&quot;>链接</a> 完成确认。</p>"
                @keydown.tab="onEditorTab"
              />
            </el-form-item>
          </el-form>
        </div>
        <div class="editor-preview">
          <div class="preview-head">
            <span>实时预览</span>
            <div class="preview-actions">
              <el-tag size="small" v-if="form.tracking" type="success" effect="plain">追踪已开启</el-tag>
              <el-button size="small" text @click="sendTestDialog" :disabled="!form.id">发送测试</el-button>
            </div>
          </div>
          <div class="mail-head">
            <div><span class="mh-label">发件人</span>{{ form.envelope || '—' }}</div>
            <div><span class="mh-label">主题</span>{{ render(form.subject) || '—' }}</div>
          </div>
          <div class="mail-body" v-html="render(form.html)" />
        </div>
      </div>
      <template #footer>
        <el-button @click="editorVisible = false">取消</el-button>
        <el-button v-if="form.is_builtin" type="primary" @click="cloneTpl(currentForm)">克隆后编辑</el-button>
        <el-button v-else type="primary" :loading="saving" :disabled="!form.name || !form.subject" @click="save">保存模板</el-button>
      </template>
    </el-dialog>

    <!-- 预览弹窗（全屏） -->
    <el-dialog v-model="previewVisible" :title="`预览：${current?.name}`" width="720px">
      <div class="mail-head">
        <div><span class="mh-label">发件人</span>{{ current?.envelope }}</div>
        <div><span class="mh-label">主题</span>{{ render(current?.subject) }}</div>
      </div>
      <div class="mail-body" v-html="render(current?.html)" />
      <el-alert v-if="current?.tracking" type="info" :closable="false" show-icon
        title="已嵌入 1×1 追踪图片，收件人打开邮件时将记录 OPEN 事件。" />
      <template #footer>
        <el-button @click="previewVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 发送测试弹窗 -->
    <el-dialog v-model="testVisible" title="发送测试邮件" width="480px">
      <el-form label-position="top">
        <el-form-item label="收件邮箱">
          <el-input v-model="testEmail" placeholder="your@email.com" />
        </el-form-item>
        <el-alert type="info" :closable="false" show-icon
          title="将渲染模板变量并返回预览内容。实际发送需在「发送配置」中配置 SMTP。" />
      </el-form>
      <template #footer>
        <el-button @click="testVisible = false">取消</el-button>
        <el-button type="primary" :loading="testLoading" :disabled="!testEmail" @click="doSendTest">发送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, QuestionFilled } from '@element-plus/icons-vue'
import request from '@/api'
import { templateVars } from '@/api/mock'

const list = ref([])
const categories = ref([])
const filterCategory = ref('')
const editorVisible = ref(false)
const previewVisible = ref(false)
const testVisible = ref(false)
const current = ref(null)
const currentForm = ref(null)
const htmlEditorRef = ref()
const saving = ref(false)
const testLoading = ref(false)
const testEmail = ref('')
const form = reactive({ id: null, name: '', category: '自定义', subject: '', envelope: '', html: '', tracking: true, is_builtin: false })

const filtered = computed(() => {
  if (!filterCategory.value) return list.value
  return list.value.filter((t) => (t.category || '自定义') === filterCategory.value)
})

const sample = {
  '{{.FirstName}}': '伟', '{{.LastName}}': '张', '{{.Email}}': 'zhang.wei@example.com',
  '{{.Position}}': '会计', '{{.URL}}': 'https://mail-secure.ngrok-free.app', '{{.TrackingURL}}': 'https://t.plab.cn/t.png'
}
const render = (s) => Object.entries(sample).reduce((acc, [k, v]) => acc.split(k).join(v), s || '')

onMounted(async () => {
  await loadList()
  await loadCategories()
})

async function loadList() {
  try {
    const res = await request.get('/templates')
    list.value = res.data
  } catch {
    ElMessage.error('后端未连接，无法加载邮件模板')
  }
}

async function loadCategories() {
  try {
    const res = await request.get('/templates/categories')
    categories.value = res.data
  } catch { /* ignore */ }
}

function openEditor(row) {
  currentForm.value = row || null
  Object.assign(form, row ? { ...row } : { id: null, name: '', category: '自定义', subject: '', envelope: '', html: '', tracking: true, is_builtin: false })
  editorVisible.value = true
}

function openPreview(row) { current.value = row; previewVisible.value = true }

function insertVar(v) {
  const ta = htmlEditorRef.value
  if (ta && ta.selectionStart !== undefined) {
    const start = ta.selectionStart
    const end = ta.selectionEnd
    const before = form.html.slice(0, start)
    const after = form.html.slice(end)
    form.html = before + v + after
    requestAnimationFrame(() => {
      ta.focus()
      ta.setSelectionRange(start + v.length, start + v.length)
    })
  } else {
    form.html = (form.html || '') + v
  }
  ElMessage({ message: `已插入 ${v}`, type: 'success', duration: 1000 })
}

function onEditorTab(e) {
  e.preventDefault()
  const ta = e.target
  const start = ta.selectionStart
  const end = ta.selectionEnd
  form.html = form.html.slice(0, start) + '  ' + form.html.slice(end)
  requestAnimationFrame(() => {
    ta.setSelectionRange(start + 2, start + 2)
  })
}

async function save() {
  if (!form.name.trim()) { ElMessage.warning('请填写模板名称'); return }
  if (!form.subject.trim()) { ElMessage.warning('请填写邮件主题'); return }
  saving.value = true
  const payload = { name: form.name, category: form.category, subject: form.subject, envelope: form.envelope, html: form.html, tracking: form.tracking }
  try {
    if (form.id) {
      const res = await request.put(`/templates/${form.id}`, payload)
      const i = list.value.findIndex((t) => t.id === form.id)
      if (i >= 0) list.value[i] = res.data
    } else {
      const res = await request.post('/templates', payload)
      list.value.unshift(res.data)
    }
    editorVisible.value = false
    ElMessage.success('模板已保存')
    await loadCategories()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '保存失败，请检查后端连接')
  } finally {
    saving.value = false
  }
}

async function cloneTpl(row) {
  const id = row?.id || form.id
  if (!id) return
  try {
    const res = await request.post(`/templates/${id}/clone`)
    list.value.unshift(res.data)
    ElMessage.success(`已克隆为「${res.data.name}」`)
    await loadCategories()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '克隆失败')
  }
}

async function remove(row) {
  if (row.is_builtin) {
    ElMessage.warning('内置模板不可删除，请克隆后编辑')
    return
  }
  try {
    await ElMessageBox.confirm(`确定删除模板「${row.name}」？`, '提示', { type: 'warning' })
  } catch { return }
  try {
    await request.delete(`/templates/${row.id}`)
    list.value = list.value.filter((t) => t.id !== row.id)
    ElMessage.success('已删除')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '删除失败，请检查后端连接')
  }
}

function sendTestDialog() {
  if (!form.id) return
  testEmail.value = 'test@example.com'
  testVisible.value = true
}

async function doSendTest() {
  testLoading.value = true
  try {
    const res = await request.post(`/templates/${form.id}/send-test`, { email: testEmail.value })
    ElMessageBox.alert(
      `<div style="text-align:left;font-size:13px;line-height:1.8">
        <p><b>收件人：</b>${res.data.to}</p>
        <p><b>主题：</b>${res.data.subject}</p>
        <p><b>发件人：</b>${res.data.from}</p>
        <p><b>HTML 长度：</b>${res.data.html.length} 字符</p>
        <p style="color:#888;margin-top:8px">${res.data.note}</p>
      </div>`,
      '测试邮件渲染完成',
      { dangerouslyUseHTMLString: true }
    )
    testVisible.value = false
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '发送测试失败')
  } finally {
    testLoading.value = false
  }
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
.head-actions { display: flex; gap: 10px; }
.row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.var-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
.var-tag { cursor: pointer; font-family: monospace; user-select: none; }
.var-tag:hover { border-color: var(--pl-accent); color: var(--pl-accent); }
.var-hint { vertical-align: -2px; color: var(--pl-text-dim); }

.editor-layout { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; max-height: 70vh; }
.editor-form { overflow-y: auto; padding-right: 4px; }
.editor-preview { display: flex; flex-direction: column; border: 1px solid var(--pl-border); border-radius: 8px; overflow: hidden; }
.preview-head { display: flex; justify-content: space-between; align-items: center; padding: 8px 14px; background: rgba(255,255,255,0.02); border-bottom: 1px solid var(--pl-border); font-size: 13px; font-weight: 600; color: var(--pl-text); }
.preview-actions { display: flex; align-items: center; gap: 8px; }

.html-editor {
  width: 100%; min-height: 280px; padding: 12px 14px;
  border: 1px solid var(--pl-border); border-radius: 6px; background: #0e141b;
  color: #e6edf3; font-family: "Cascadia Code", "Consolas", monospace;
  font-size: 12px; line-height: 1.6; tab-size: 2;
  resize: vertical; outline: none;
}
.html-editor:disabled { opacity: 0.7; cursor: not-allowed; }
.html-editor::placeholder { color: #5a6678; }

.mail-head {
  background: var(--pl-bg-soft, #f5f7fa); border-bottom: 1px solid var(--pl-border);
  padding: 12px 16px; font-size: 13px; display: flex; flex-direction: column; gap: 6px;
}
.mh-label { color: var(--pl-text-dim); display: inline-block; width: 56px; }
.mail-body {
  flex: 1; overflow-y: auto; padding: 18px 16px; background: #ffffff; color: #222;
  min-height: 200px; max-height: 400px;
}
@media (max-width: 900px) {
  .editor-layout { grid-template-columns: 1fr; }
}
</style>
