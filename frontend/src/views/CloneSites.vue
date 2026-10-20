<template>
  <div>
    <h2 class="pl-page-title">克隆站点</h2>
    <p class="pl-page-sub">三种方式构建钓鱼页面：内置模板库 / URL 自动克隆 / 自定义编辑</p>

    <el-tabs v-model="tab" class="pl-card tabs-card">
      <!-- ========== 攻击向量库（SEToolkit） ========== -->
      <el-tab-pane name="vectors">
        <template #label><el-icon><Aim /></el-icon>&nbsp;攻击向量库</template>
        <el-alert type="warning" :closable="false" show-icon class="vec-alert"
          title="攻击向量对标 SEToolkit Website Attack Vectors，选择向量后自动注入对应脚本，配合模板或 URL 克隆使用。" />
        <div class="vec-grid">
          <div
            v-for="v in attackVectors" :key="v.id"
            class="vec-card" :class="{ active: selectedVector === v.id }"
            @click="selectVector(v)"
          >
            <div class="v-head">
              <el-icon :size="22" :color="selectedVector === v.id ? '#00d4ff' : '#6b7a99'">
                <component :is="v.icon" />
              </el-icon>
              <div>
                <div class="v-name">{{ v.name }}</div>
                <div class="v-en">{{ v.en }}</div>
              </div>
              <el-tag size="small" effect="dark" :type="v.risk === '基础' ? 'success' : v.risk === '进阶' ? 'warning' : 'info'" class="v-risk">
                {{ v.risk }}
              </el-tag>
            </div>
            <div class="v-desc">{{ v.desc }}</div>
            <div class="v-inject">注入内容：{{ v.inject }}</div>
          </div>
        </div>
      </el-tab-pane>

      <!-- ========== 模板库 ========== -->
      <el-tab-pane name="lib">
        <template #label>
          <el-icon><Grid /></el-icon>&nbsp;模板库
          <el-tag size="small" effect="plain" class="cnt-tag">{{ filtered.length }}</el-tag>
        </template>

        <div class="lib-bar">
          <el-input v-model="keyword" placeholder="搜索模板…" :prefix-icon="Search" clearable style="width: 240px" />
          <el-radio-group v-model="cat" size="default">
            <el-radio-button value="">全部</el-radio-button>
            <el-radio-button v-for="c in categories" :key="c" :value="c">{{ c }}</el-radio-button>
          </el-radio-group>
        </div>

        <div class="tpl-grid">
          <div v-for="t in filtered" :key="t.id" class="tpl-card" @click="preview(t)">
            <div
              class="tpl-preview"
              :style="{
                background: t.brand.gradient || t.brand.bg,
                color: t.brand.fg
              }"
              :class="{ 'tpl-preview-light': !t.brand.dark }"
            >
              <span v-if="!t.htmlCache" class="tpl-mark" :style="{ color: t.brand.fg, textShadow: t.brand.dark ? `0 0 18px ${t.brand.accent}80` : 'none' }">
                {{ t.brand.mark }}
              </span>
              <iframe
                v-else
                v-loading="t.loading"
                :srcdoc="t.htmlCache"
                class="tpl-thumb"
                sandbox="allow-same-origin"
                scrolling="no"
                :title="t.name"
              />
              <el-tag
                class="tpl-cat"
                size="small"
                effect="dark"
                :style="t.brand.dark ? {} : { background: t.brand.accent, color: '#fff', borderColor: 'transparent' }"
              >{{ t.category }}</el-tag>
              <el-tag
                class="tpl-status"
                size="small"
                effect="dark"
                :type="t.htmlCache ? 'success' : 'info'"
              >
                {{ t.htmlCache ? '已就绪' : '未克隆' }}
              </el-tag>
              <div v-if="t.brand.sub && !t.htmlCache" class="tpl-sub" :style="{ color: t.brand.fg, opacity: 0.7 }">
                {{ t.brand.sub }}
              </div>
            </div>
            <div class="tpl-info">
              <div class="tpl-name">{{ t.name }}</div>
              <div class="tpl-meta">
                <span>{{ t.uses }} 次使用</span>
                <div class="tpl-actions">
                  <el-button type="primary" size="small" @click.stop="useTemplate(t)">使用</el-button>
                  <el-button size="small" @click.stop="openEditTemplate(t)">编辑</el-button>
                  <el-button type="danger" size="small" plain @click.stop="deleteTemplate(t)">删除</el-button>
                </div>
              </div>
            </div>
          </div>
        </div>
        <el-empty v-if="!filtered.length" description="未找到匹配模板" />
      </el-tab-pane>

      <!-- ========== URL 克隆 ========== -->
      <el-tab-pane name="url">
        <template #label><el-icon><Link /></el-icon>&nbsp;URL 克隆</template>

        <div class="url-form">
          <el-input v-model="cloneUrl" placeholder="输入目标网址，如 https://example.com/login" size="large" :prefix-icon="Link" :disabled="cloning" />
          <el-button type="primary" size="large" :loading="cloning" :disabled="!cloneUrl" @click="startClone">
            {{ cloning ? '克隆中…' : '开始克隆' }}
          </el-button>
        </div>
        <div class="url-opts">
          <el-checkbox v-model="opts.inject" :disabled="cloning">注入表单捕获脚本</el-checkbox>
          <el-checkbox v-model="opts.pixel" :disabled="cloning">植入追踪像素</el-checkbox>
          <el-checkbox v-model="opts.assets" :disabled="cloning">静态资源本地化</el-checkbox>
          <el-tag type="success" effect="plain" class="vec-cur">
            当前向量：{{ attackVectors.find(v => v.id === selectedVector)?.name }}
          </el-tag>
        </div>

        <el-steps v-if="cloning || cloneDone" :active="step" align-center class="clone-steps" :process-status="cloning ? 'process' : 'success'">
          <el-step title="渲染抓取" description="Playwright 加载页面" />
          <el-step title="资源本地化" description="下载并重写静态资源" />
          <el-step title="链接重写" description="站内链接指向本地" />
          <el-step title="脚本注入" description="表单捕获 + 追踪像素" />
          <el-step title="生成预览" description="克隆站点就绪" />
        </el-steps>

        <div v-if="cloneDone" class="clone-result">
          <el-result icon="success" title="克隆完成" :sub-title="`${cloneUrl} 已克隆，表单捕获脚本注入成功`">
            <template #extra>
              <el-button @click="resetClone">重新克隆</el-button>
              <el-button type="warning" @click="previewCloned">查看克隆页面</el-button>
              <el-button type="success" @click="openToTemplate">加入模板库</el-button>
              <el-button type="primary" @click="$router.push('/tunnels')">发布到隧道</el-button>
            </template>
          </el-result>
          <div class="clone-meta">
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="站点 ID">{{ clonedSite?.id }}</el-descriptions-item>
              <el-descriptions-item label="访问路径">
                <el-link type="primary" :href="clonedPageUrl" target="_blank">{{ clonedPageUrl }}</el-link>
              </el-descriptions-item>
              <el-descriptions-item label="来源 URL">{{ clonedSite?.origin }}</el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </el-tab-pane>

      <!-- ========== 自定义 ========== -->
      <el-tab-pane name="custom">
        <template #label><el-icon><EditPen /></el-icon>&nbsp;自定义编辑</template>

        <div class="custom-toolbar">
          <el-input v-model="custom.name" placeholder="站点名称，如：薪资查询系统" style="width: 280px" />
          <el-button-group>
            <el-button @click="loadSkeleton" :icon="MagicStick">加载骨架</el-button>
            <el-button @click="insertSnippet('form')">插入表单</el-button>
            <el-button @click="insertSnippet('input')">输入框</el-button>
            <el-button @click="insertSnippet('button')">按钮</el-button>
            <el-button @click="insertSnippet('heading')">标题</el-button>
          </el-button-group>
          <div style="flex: 1" />
          <el-tooltip content="清空编辑器" placement="top">
            <el-button @click="clearCustom" :icon="Delete" :disabled="!custom.html && !custom.name" />
          </el-tooltip>
          <el-button type="primary" :loading="customSaving" @click="saveCustom">
            保存站点
          </el-button>
          <span v-if="!custom.name" class="save-hint">请先填写站点名称 ↑</span>
        </div>

        <div class="custom-split">
          <div class="custom-editor">
            <div class="editor-head">
              <span class="editor-title">HTML 源码</span>
              <span class="editor-meta">{{ custom.html.length }} 字符 · {{ lineCount }} 行</span>
            </div>
            <textarea
              ref="editorRef"
              v-model="custom.html"
              class="editor-area"
              spellcheck="false"
              placeholder="粘贴自有 HTML，或点击「加载骨架」生成登录页模板…"
              @keydown.tab="onTabKey"
            />
          </div>
          <div class="custom-preview">
            <div class="editor-head">
              <span class="editor-title">实时预览</span>
              <el-tag v-if="custom.html" size="small" type="success" effect="plain">已渲染</el-tag>
              <el-tag v-else size="small" type="info" effect="plain">等待输入</el-tag>
            </div>
            <iframe
              :srcdoc="previewDoc"
              class="preview-frame"
              sandbox="allow-same-origin"
              title="自定义页面预览"
            />
          </div>
        </div>

        <el-alert
          type="info"
          :closable="false"
          show-icon
          title="编辑器支持 Tab 缩进；保存后可在弹窗中预览并发布到隧道。"
          class="custom-alert"
        />
      </el-tab-pane>
    </el-tabs>

    <!-- 预览弹窗 -->
    <el-dialog v-model="previewVisible" :title="current?.name" width="820px" @close="onPreviewClose">
      <div v-show="!showHtml" class="preview-box" :style="{ background: current?.brand?.gradient || current?.brand?.bg || '#0a0e1a' }">
        <span class="preview-mark" :style="{ color: current?.brand?.fg || '#fff', textShadow: current?.brand?.dark ? `0 0 28px ${current?.brand?.accent}99` : 'none' }">
          {{ current?.brand?.mark || current?.name?.slice(0, 1) }}
        </span>
        <div class="preview-sub" :style="{ color: current?.brand?.fg, opacity: 0.7 }">{{ current?.brand?.sub }}</div>
      </div>
      <iframe
        v-if="showHtml"
        v-loading="htmlLoading"
        :srcdoc="currentHtml"
        class="html-frame"
        sandbox="allow-same-origin"
        title="模板真实页面预览"
      />
      <el-descriptions :column="2" border class="preview-desc">
        <el-descriptions-item label="分类">{{ current?.category }}</el-descriptions-item>
        <el-descriptions-item label="使用次数">{{ current?.uses }}</el-descriptions-item>
        <el-descriptions-item label="表单字段">username / password</el-descriptions-item>
        <el-descriptions-item label="追踪">打开像素 · 点击 · 提交</el-descriptions-item>
        <el-descriptions-item v-if="current?.clonable !== undefined" label="真实克隆">
          <el-tag size="small" :type="current.clonable ? 'success' : 'info'">
            {{ current.clonable ? '可用（Playwright）' : '依赖未就绪' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="htmlSource" label="页面来源">
          {{ htmlSource }}
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="previewVisible = false">关闭</el-button>
        <el-button
          v-if="!showHtml"
          type="warning"
          :loading="htmlLoading"
          @click="loadHtml(current)"
        >查看真实页面</el-button>
        <el-button v-else @click="showHtml = false">返回卡片视图</el-button>
        <el-button type="primary" @click="useTemplate(current)">使用此模板</el-button>
      </template>
    </el-dialog>

    <!-- 克隆站点预览弹窗 -->
    <el-dialog v-model="clonedPreviewVisible" :title="`克隆页面预览：${clonedSite?.name || ''}`" width="900px" @close="clonedPreviewVisible = false">
      <div class="clone-toolbar">
        <el-tag type="success">slug: {{ clonedSite?.slug }}</el-tag>
        <el-link type="primary" :href="clonedPageUrl" target="_blank">在新窗口打开 ↗</el-link>
        <el-button type="success" size="small" @click="openToTemplate">加入模板库</el-button>
      </div>
      <iframe :src="clonedPageUrl" class="clone-frame" title="克隆页面预览" />
    </el-dialog>

    <!-- 加入模板库弹窗 -->
    <el-dialog v-model="toTplVisible" title="加入模板库" width="440px">
      <el-form label-position="top">
        <el-form-item label="模板名称">
          <el-input v-model="toTplForm.name" placeholder="留空则使用站点名称" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="toTplForm.category" style="width: 100%" allow-create filterable default-first-option>
            <el-option v-for="c in tplCategories" :key="c" :label="c" :value="c" />
            <el-option label="自定义" value="自定义" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="toTplVisible = false">取消</el-button>
        <el-button type="success" :loading="toTplLoading" @click="submitToTemplate">确认加入</el-button>
      </template>
    </el-dialog>

    <!-- 编辑模板弹窗 -->
    <el-dialog v-model="editTplVisible" title="编辑模板" width="900px" top="5vh">
      <el-form label-position="top">
        <div class="edit-tpl-row">
          <el-form-item label="模板名称" style="flex: 1; margin-right: 12px">
            <el-input v-model="editTplForm.name" placeholder="模板名称" />
          </el-form-item>
          <el-form-item label="分类" style="width: 200px">
            <el-select v-model="editTplForm.category" style="width: 100%" allow-create filterable default-first-option>
              <el-option v-for="c in tplCategories" :key="c" :label="c" :value="c" />
              <el-option label="自定义" value="自定义" />
            </el-select>
          </el-form-item>
        </div>
        <el-form-item label="HTML 内容">
          <div class="edit-tpl-split">
            <textarea
              v-model="editTplForm.html"
              class="editor-area"
              spellcheck="false"
              placeholder="模板 HTML..."
              @keydown.tab="onTabKey"
            />
            <iframe
              :srcdoc="editTplForm.html || '<div style=\'padding:40px;color:#999;text-align:center;font-family:sans-serif\'>预览</div>'"
              class="preview-frame"
              sandbox="allow-same-origin"
              title="模板预览"
            />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editTplVisible = false">取消</el-button>
        <el-button type="primary" :loading="editTplLoading" @click="submitEditTemplate">保存修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Grid, Link, EditPen, Aim, MagicStick, Delete } from '@element-plus/icons-vue'
import request from '@/api'
import { attackVectors, gradientOf, brandOf } from '@/api/mock'

const router = useRouter()
const tab = ref('lib')

/* 攻击向量选择（SEToolkit 静态参考数据） */
const selectedVector = ref('harvester')
function selectVector(v) {
  selectedVector.value = v.id
  ElMessage.success(`已选择攻击向量「${v.name}」，克隆时将自动注入：${v.inject}`)
}

/* 模板库（后端内置模板） */
const templates = ref([])
const keyword = ref('')
const cat = ref('')
const categories = computed(() => [...new Set(templates.value.map((t) => t.category))])
const filtered = computed(() =>
  templates.value.filter(
    (t) => (!cat.value || t.category === cat.value) && (!keyword.value || t.name.toLowerCase().includes(keyword.value.toLowerCase()))
  )
)

onMounted(async () => {
  try {
    const res = await request.get('/sites/templates')
    templates.value = res.data.map((t) => ({
      ...t, gradient: gradientOf(t.name), brand: brandOf(t.name), htmlCache: '', loading: false
    }))
    // 后台懒加载已缓存模板的真实页面缩略图（has_html=true 的）
    templates.value.forEach((t) => {
      if (t.has_html) loadThumb(t)
    })
  } catch {
    ElMessage.error('后端未连接，模板库加载失败')
  }
})

async function loadThumb(t) {
  t.loading = true
  try {
    const res = await request.get(`/sites/templates/${t.id}/html`, { timeout: 60000 })
    t.htmlCache = res.data.html
  } catch {
    // 加载失败保持首字母视图
  } finally {
    t.loading = false
  }
}

const previewVisible = ref(false)
const current = ref(null)
const showHtml = ref(false)
const currentHtml = ref('')
const htmlLoading = ref(false)
const htmlSource = ref('')

function preview(t) {
  current.value = t
  showHtml.value = false
  currentHtml.value = ''
  htmlSource.value = ''
  previewVisible.value = true
}

function onPreviewClose() {
  showHtml.value = false
  currentHtml.value = ''
  htmlSource.value = ''
}

async function loadHtml(t) {
  if (!t) return
  htmlLoading.value = true
  try {
    const res = await request.get(`/sites/templates/${t.id}/html`, { timeout: 60000 })
    currentHtml.value = res.data.html
    htmlSource.value = res.data.cloned_now
      ? '已真实克隆（Playwright）并缓存'
      : res.data.clonable
        ? '已缓存页面'
        : '通用登录页骨架（依赖未就绪）'
    showHtml.value = true
  } catch (e) {
    ElMessage.error('加载真实页面失败，请检查后端连接或依赖')
  } finally {
    htmlLoading.value = false
  }
}

async function useTemplate(t) {
  previewVisible.value = false
  try {
    await request.post(`/sites/templates/${t.id}/use`)
    ElMessage.success(`已基于「${t.name}」创建克隆站点，可前往「隧道发布」上线`)
    router.push('/tunnels')
  } catch {
    ElMessage.error('创建站点失败，请检查后端连接')
  }
}

/* URL 克隆 */
const cloneUrl = ref('')
const cloning = ref(false)
const cloneDone = ref(false)
const step = ref(0)
const opts = reactive({ inject: true, pixel: true, assets: true })
const clonedSite = ref(null)
const clonedPreviewVisible = ref(false)
const clonedPageUrl = computed(() => `/api/phish/${clonedSite.value?.slug || ''}`)
let timers = []
async function startClone() {
  cloning.value = true
  cloneDone.value = false
  step.value = 0
  let failed = false
  let errorMsg = ''
  // 步骤动画：前 4 步在前 3.6s 演进，第 5 步等真实完成再点亮
  for (let i = 1; i <= 4; i++) {
    timers.push(setTimeout(() => { step.value = i }, i * 900))
  }
  let resultData = null
  const apiCall = request.post('/sites/clone', {
    url: cloneUrl.value, vector: selectedVector.value,
    inject: opts.inject, pixel: opts.pixel, assets: opts.assets
  }, { timeout: 120000 }).then((res) => {
    resultData = res.data
  }).catch((e) => {
    failed = true
    errorMsg = e.response?.data?.detail || e.message || '请求失败'
  })
  await apiCall
  timers.forEach(clearTimeout)
  timers = []
  step.value = 5
  cloning.value = false
  if (failed) {
    ElMessage.error('克隆失败：' + errorMsg)
    resetClone()
  } else {
    clonedSite.value = resultData
    cloneDone.value = true
    ElMessage.success('克隆完成，可查看预览或发布到隧道')
  }
}
function previewCloned() {
  if (!clonedSite.value) return
  clonedPreviewVisible.value = true
}
function resetClone() {
  cloneDone.value = false
  cloneUrl.value = ''
  step.value = 0
  clonedSite.value = null
}

/* 加入模板库 */
const toTplVisible = ref(false)
const toTplLoading = ref(false)
const toTplForm = reactive({ name: '', category: '自定义' })
const tplCategories = computed(() => [...new Set(templates.value.map((t) => t.category))])

function openToTemplate() {
  if (!clonedSite.value) return
  toTplForm.name = clonedSite.value.name?.replace(' 克隆', '') || ''
  toTplForm.category = '自定义'
  toTplVisible.value = true
}

async function submitToTemplate() {
  if (!clonedSite.value) return
  toTplLoading.value = true
  try {
    await request.post(`/sites/${clonedSite.value.id}/to-template`, {
      name: toTplForm.name, category: toTplForm.category
    })
    ElMessage.success('已加入模板库，可在模板库标签页查看')
    toTplVisible.value = false
    // 刷新模板列表
    const res = await request.get('/sites/templates')
    templates.value = res.data.map((t) => ({
      ...t, gradient: gradientOf(t.name), brand: brandOf(t.name), htmlCache: '', loading: false
    }))
    templates.value.forEach((t) => { if (t.has_html) loadThumb(t) })
  } catch {
    ElMessage.error('加入模板库失败，请检查后端连接')
  } finally {
    toTplLoading.value = false
  }
}

/* 模板编辑与删除 */
const editTplVisible = ref(false)
const editTplLoading = ref(false)
const editTplForm = reactive({ id: null, name: '', category: '', html: '' })

async function openEditTemplate(t) {
  editTplForm.id = t.id
  editTplForm.name = t.name
  editTplForm.category = t.category || '自定义'
  editTplForm.html = ''
  editTplVisible.value = true
  // 异步拉取最新 HTML
  try {
    const res = await request.get(`/sites/templates/${t.id}/html`, { timeout: 60000 })
    editTplForm.html = res.data.html || ''
  } catch {
    ElMessage.warning('获取模板 HTML 失败，仅可编辑名称和分类')
  }
}

async function submitEditTemplate() {
  if (!editTplForm.id) return
  if (!editTplForm.name.trim()) {
    ElMessage.warning('模板名称不能为空')
    return
  }
  editTplLoading.value = true
  try {
    await request.put(`/sites/templates/${editTplForm.id}`, {
      name: editTplForm.name,
      category: editTplForm.category,
      html: editTplForm.html
    })
    ElMessage.success('模板已更新')
    editTplVisible.value = false
    const res = await request.get('/sites/templates')
    templates.value = res.data.map((t) => ({
      ...t, gradient: gradientOf(t.name), brand: brandOf(t.name), htmlCache: '', loading: false
    }))
    templates.value.forEach((t) => { if (t.has_html) loadThumb(t) })
  } catch {
    ElMessage.error('更新失败，请检查后端连接')
  } finally {
    editTplLoading.value = false
  }
}

async function deleteTemplate(t) {
  try {
    await ElMessageBox.confirm(
      `确定删除模板「${t.name}」吗？该操作将级联清理由该模板派生的克隆站点、隧道和凭据，且不可恢复。`,
      '删除确认',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return // 用户取消
  }
  try {
    await request.delete(`/sites/templates/${t.id}`)
    ElMessage.success(`模板「${t.name}」已删除`)
    const res = await request.get('/sites/templates')
    templates.value = res.data.map((t) => ({
      ...t, gradient: gradientOf(t.name), brand: brandOf(t.name), htmlCache: '', loading: false
    }))
    templates.value.forEach((t) => { if (t.has_html) loadThumb(t) })
  } catch {
    ElMessage.error('删除失败，请检查后端连接')
  }
}

/* 自定义编辑 */
const editorRef = ref(null)
const custom = reactive({ name: '', html: '' })
const customSaving = ref(false)

const SKELETON_HTML = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>登录</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
      min-height: 100vh;
      display: flex; align-items: center; justify-content: center;
      background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
    }
    .login-card {
      background: #fff; border-radius: 12px; padding: 40px 36px;
      width: 360px; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
    }
    .login-card h1 { font-size: 22px; color: #1e3c72; margin-bottom: 24px; text-align: center; }
    .form-item { margin-bottom: 18px; }
    .form-item label { display: block; font-size: 13px; color: #555; margin-bottom: 6px; }
    .form-item input {
      width: 100%; height: 42px; padding: 0 14px;
      border: 1px solid #ddd; border-radius: 6px; font-size: 14px;
      transition: border-color 0.2s;
    }
    .form-item input:focus { outline: none; border-color: #2a5298; }
    .btn-submit {
      width: 100%; height: 44px; margin-top: 8px;
      background: #2a5298; color: #fff; border: none; border-radius: 6px;
      font-size: 15px; cursor: pointer; transition: background 0.2s;
    }
    .btn-submit:hover { background: #1e3c72; }
    .footer { margin-top: 18px; text-align: center; font-size: 12px; color: #999; }
  </style>
</head>
<body>
  <div class="login-card">
    <h1>账号登录</h1>
    <form action="submit" method="post">
      <div class="form-item">
        <label>账号</label>
        <input type="text" name="username" placeholder="请输入账号" autocomplete="off" required />
      </div>
      <div class="form-item">
        <label>密码</label>
        <input type="password" name="password" placeholder="请输入密码" required />
      </div>
      <button type="submit" class="btn-submit">登 录</button>
    </form>
    <div class="footer">© 2024 系统名称</div>
  </div>
</body>
</html>`

const SNIPPETS = {
  form: `    <form action="submit" method="post">
      <!-- 表单字段 -->
      <button type="submit">提交</button>
    </form>`,
  input: `    <div class="form-item">
      <label>字段名</label>
      <input type="text" name="field" placeholder="请输入" />
    </div>`,
  button: `    <button type="submit" class="btn-submit">按钮文字</button>`,
  heading: `    <h1>标题文字</h1>`
}

const previewDoc = computed(() => custom.html || '<div style="padding:40px;color:#999;text-align:center;font-family:sans-serif">在左侧编辑 HTML，预览将实时刷新</div>')
const lineCount = computed(() => custom.html ? custom.html.split('\n').length : 0)

function loadSkeleton() {
  if (custom.html && !confirm('当前编辑器已有内容，确定要覆盖为登录页骨架吗？')) return
  custom.html = SKELETON_HTML
  ElMessage.success('已加载登录页骨架')
}

function insertSnippet(type) {
  const snippet = SNIPPETS[type]
  if (!snippet) return
  const ta = editorRef.value
  if (!ta) {
    custom.html = (custom.html || '') + snippet + '\n'
    return
  }
  const start = ta.selectionStart
  const end = ta.selectionEnd
  const before = custom.html.slice(0, start)
  const after = custom.html.slice(end)
  const insert = (before && !before.endsWith('\n') ? '\n' : '') + snippet + '\n'
  custom.html = before + insert + after
  // 恢复光标到插入内容之后
  requestAnimationFrame(() => {
    const pos = (start + insert.length)
    ta.focus()
    ta.setSelectionRange(pos, pos)
  })
}

function clearCustom() {
  if (!confirm('确定清空所有内容？')) return
  custom.name = ''
  custom.html = ''
}

function onTabKey(e) {
  // Tab 在 textarea 中插入两个空格，而不是切换焦点
  e.preventDefault()
  const ta = e.target
  const start = ta.selectionStart
  const end = ta.selectionEnd
  const before = custom.html.slice(0, start)
  const after = custom.html.slice(end)
  custom.html = before + '  ' + after
  requestAnimationFrame(() => {
    ta.setSelectionRange(start + 2, start + 2)
  })
}

async function saveCustom() {
  if (!custom.name.trim()) {
    ElMessage.warning('请先填写站点名称')
    return
  }
  customSaving.value = true
  try {
    const res = await request.post('/sites', { name: custom.name, html: custom.html })
    ElMessage.success(`站点「${custom.name}」已保存`)
    // 用返回数据触发克隆预览弹窗，复用现有机制
    clonedSite.value = res.data
    clonedPreviewVisible.value = true
  } catch {
    ElMessage.error('保存失败，请检查后端连接')
  } finally {
    customSaving.value = false
  }
}
</script>

<style scoped>
.tabs-card { padding-top: 6px; }
.cnt-tag { margin-left: 4px; }
.lib-bar { display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 16px; }
.tpl-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 14px;
}
.tpl-card {
  border: 1px solid var(--pl-border); border-radius: 10px; overflow: hidden;
  cursor: pointer; transition: all 0.2s; background: #0e141b;
}
.tpl-card:hover { border-color: var(--pl-accent); transform: translateY(-3px); }
.tpl-preview {
  height: 100px; display: flex; align-items: center; justify-content: center; position: relative;
  overflow: hidden;
}
.tpl-preview-light { border-bottom: 1px solid #eee; }
.tpl-mark { font-size: 32px; font-weight: 800; line-height: 1; }
.tpl-sub { position: absolute; bottom: 8px; right: 8px; font-size: 10px; letter-spacing: 0.5px; }
.preview-mark { font-size: 64px; font-weight: 800; line-height: 1; }
.preview-sub { margin-top: 12px; font-size: 14px; }
.tpl-thumb {
  width: 200%; height: 200%;
  transform: scale(0.5); transform-origin: top left;
  border: none; background: #fff;
  pointer-events: none;
}
.tpl-cat { position: absolute; top: 8px; right: 8px; }
.tpl-status { position: absolute; bottom: 8px; left: 8px; }
.tpl-info { padding: 10px 12px; }
.tpl-name { font-size: 13px; font-weight: 600; margin-bottom: 6px; }
.tpl-meta { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--pl-text-dim); }
.tpl-actions { display: flex; gap: 4px; }
.edit-tpl-row { display: flex; align-items: flex-end; }
.edit-tpl-split {
  display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
  height: 50vh; min-height: 360px;
  border: 1px solid var(--pl-border); border-radius: 8px; overflow: hidden;
}
.edit-tpl-split .editor-area { height: 100%; }
.edit-tpl-split .preview-frame { height: 100%; }
.url-form { display: flex; gap: 12px; max-width: 760px; }
.url-opts { margin: 14px 0 6px; display: flex; gap: 20px; }
.clone-steps { margin-top: 28px; }
.clone-result { max-width: 640px; margin: 0 auto; }
.clone-meta { margin-top: 16px; }
.clone-toolbar { display: flex; gap: 14px; align-items: center; margin-bottom: 12px; }
.clone-frame { width: 100%; height: 520px; border: 1px solid var(--pl-border); border-radius: 8px; background: #fff; }
.custom-alert { margin-bottom: 16px; }
.save-hint { font-size: 12px; color: #e6a23c; margin-left: 8px; }
/* 自定义编辑器 */
.custom-toolbar {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 14px;
}
.custom-split {
  display: grid; grid-template-columns: 1fr 1fr; gap: 14px; min-height: 460px;
}
.custom-editor, .custom-preview {
  display: flex; flex-direction: column;
  border: 1px solid var(--pl-border); border-radius: 10px; overflow: hidden;
  background: #0e141b;
}
.editor-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 14px; border-bottom: 1px solid var(--pl-border);
  background: rgba(255, 255, 255, 0.02);
}
.editor-title { font-size: 13px; font-weight: 600; color: var(--pl-text); }
.editor-meta { font-size: 12px; color: var(--pl-text-dim); font-family: monospace; }
.editor-area {
  flex: 1; width: 100%; padding: 14px 16px;
  border: none; outline: none; resize: none;
  background: transparent; color: #e6edf3;
  font-family: "Cascadia Code", "Consolas", "Menlo", monospace;
  font-size: 13px; line-height: 1.6; tab-size: 2;
}
.editor-area::placeholder { color: #5a6678; }
.preview-frame {
  flex: 1; width: 100%; border: none; background: #fff;
}
@media (max-width: 960px) {
  .custom-split { grid-template-columns: 1fr; }
}
.preview-box {
  height: 220px; border-radius: 10px;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.preview-initial { font-size: 72px; font-weight: 800; color: rgba(255, 255, 255, 0.85); }
.preview-desc { margin-top: 16px; }
.html-frame {
  width: 100%; height: 480px; border: 1px solid var(--pl-border);
  border-radius: 10px; background: #fff;
}
/* 攻击向量库 */
.vec-alert { margin-bottom: 16px; }
.vec-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.vec-card {
  border: 1px solid var(--pl-border); border-radius: 10px; padding: 16px;
  cursor: pointer; transition: all 0.2s; background: #0e141b;
}
.vec-card:hover { transform: translateY(-2px); }
.vec-card.active { border-color: var(--pl-accent); background: var(--pl-accent-dim); }
.v-head { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.v-name { font-weight: 700; }
.v-en { font-size: 12px; color: var(--pl-text-dim); }
.v-risk { margin-left: auto; }
.v-desc { font-size: 13px; color: #b6c2cf; line-height: 1.6; margin-bottom: 10px; }
.v-inject { font-size: 12px; color: var(--pl-accent); font-family: monospace; }
.vec-cur { margin-left: 8px; }
</style>
