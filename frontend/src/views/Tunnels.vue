<template>
  <div>
    <div class="head-row">
      <div>
        <h2 class="pl-page-title">隧道发布</h2>
        <p class="pl-page-sub">一键将克隆站点暴露到公网，生成伪装链接 / 短链 / 二维码</p>
      </div>
      <div class="head-actions">
        <el-button :icon="Setting" @click="configVisible = true">隧道配置</el-button>
        <el-button type="primary" :icon="Plus" @click="openPublish">发布站点</el-button>
      </div>
    </div>

    <div class="pl-card">
      <el-table :data="list" style="width: 100%">
        <el-table-column prop="site" label="克隆站点" min-width="130" />
        <el-table-column label="隧道" width="130">
          <template #default="{ row }">
            <el-tag :color="providerColor[row.provider]" effect="dark" style="border: none">{{ row.provider }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="公网地址" min-width="250">
          <template #default="{ row }">
            <span class="url-text">{{ row.targetUrl || row.publicUrl }}</span>
            <el-icon class="copy-btn" @click="copy(row.targetUrl || row.publicUrl)"><CopyDocument /></el-icon>
          </template>
        </el-table-column>
        <el-table-column label="健康状态" width="120" align="center">
          <template #default="{ row }">
            <template v-if="row.health">
              <el-tooltip :content="row.health.message" placement="top">
                <el-tag
                  v-if="row.health.status === 'healthy'"
                  type="success" effect="dark" size="small"
                >正常</el-tag>
                <el-tag
                  v-else-if="row.health.status === 'warning'"
                  type="warning" effect="dark" size="small"
                >需验证</el-tag>
                <el-tag
                  v-else-if="row.health.status === 'crashed'"
                  type="danger" effect="dark" size="small"
                >已崩溃</el-tag>
                <el-tag
                  v-else-if="row.health.status === 'unhealthy'"
                  type="danger" effect="dark" size="small"
                >异常</el-tag>
                <el-tag
                  v-else-if="row.health.status === 'stopped'"
                  type="info" effect="dark" size="small"
                >已停止</el-tag>
                <el-tag
                  v-else type="info" effect="dark" size="small"
                >{{ row.health.status }}</el-tag>
              </el-tooltip>
            </template>
            <span v-else class="none">-</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === '运行中' ? 'success' : 'info'" effect="dark">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="visits" label="访问量" width="80" align="right" />
        <el-table-column prop="startTime" label="开启时间" width="150" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === '运行中'" size="small" type="danger" plain @click="toggle(row)">停止</el-button>
            <el-button v-else size="small" type="success" plain @click="toggle(row)">启动</el-button>
            <el-button size="small" :icon="Refresh" circle title="健康检查" @click="checkHealth(row)" />
            <el-button size="small" :icon="FullScreen" circle title="二维码" @click="showQr(row)" />
            <el-button size="small" :icon="Delete" circle title="删除" @click="remove(row)" />
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 发布弹窗 -->
    <el-dialog v-model="pubVisible" title="发布站点到公网" width="620px" :close-on-click-modal="false">
      <template v-if="!pubResult">
        <el-form label-position="top">
          <el-form-item label="选择克隆站点">
            <el-select v-model="pubForm.siteId" placeholder="选择站点" style="width: 100%">
              <el-option v-for="s in mySites" :key="s.id" :label="`${s.name}（${s.origin}）`" :value="s.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="选择隧道">
            <div class="provider-row">
              <div
                v-for="p in providers" :key="p.name"
                class="provider-card" :class="{ active: pubForm.provider === p.name, disabled: !p.available }"
                @click="p.available && (pubForm.provider = p.name)"
              >
                <div class="p-name">{{ p.label }}</div>
                <div class="p-desc">{{ p.desc }}</div>
                <el-tag v-if="!p.available" size="small" type="warning" effect="plain" class="p-warn">
                  未配置
                </el-tag>
              </div>
            </div>
          </el-form-item>
          <el-form-item label="链接伪装">
            <el-checkbox v-model="pubForm.mask">子域名伪装</el-checkbox>
            <el-checkbox v-model="pubForm.short">生成短链</el-checkbox>
            <el-checkbox v-model="pubForm.qr">生成二维码</el-checkbox>
          </el-form-item>
        </el-form>
      </template>

      <template v-else>
        <el-result icon="success" title="发布成功" sub-title="隧道已建立，公网可访问">
          <template #icon>
            <div class="qr-wrap">
              <canvas ref="qrCanvas" />
            </div>
          </template>
          <template #sub-title>
            <div class="result-urls">
              <div>公网地址：<el-link type="primary" :underline="false">{{ pubResult.publicUrl }}</el-link>
                <el-icon class="copy-btn" @click="copy(pubResult.publicUrl)"><CopyDocument /></el-icon>
              </div>
              <div v-if="pubResult.shortUrl && pubResult.shortUrl !== '-'">
                短链：<el-link type="primary" :underline="false">{{ pubResult.shortUrl }}</el-link>
                <el-icon class="copy-btn" @click="copy(pubResult.shortUrl)"><CopyDocument /></el-icon>
              </div>
            </div>
          </template>
        </el-result>
      </template>

      <template #footer>
        <template v-if="!pubResult">
          <el-button @click="pubVisible = false">取消</el-button>
          <el-button type="primary" :loading="publishing" :disabled="!pubForm.siteId" @click="doPublish">
            {{ publishing ? '建立隧道中…' : '一键发布' }}
          </el-button>
        </template>
        <el-button v-else type="primary" @click="pubVisible = false">完成</el-button>
      </template>
    </el-dialog>

    <!-- 隧道配置弹窗 -->
    <el-dialog v-model="configVisible" title="隧道配置" width="520px" :close-on-click-modal="false">
      <el-form label-position="top">
        <el-alert
          type="info" :closable="false" show-icon
          title="配置说明：ngrok 和 Cloudflare 需先注册账号获取 Token，localtunnel 免费免配置。留空则不修改当前配置。"
        />
        <el-form-item label="ngrok Auth Token">
          <div class="config-field">
            <div v-if="tunnelConfig.ngrok_token" class="current-value">当前：{{ tunnelConfig.ngrok_token }}</div>
            <el-input v-model="configForm.ngrok_token" type="password" show-password placeholder="输入新 Token（留空则不修改）" />
          </div>
        </el-form-item>
        <el-form-item label="Cloudflare Tunnel Token">
          <div class="config-field">
            <div v-if="tunnelConfig.cloudflared_token" class="current-value">当前：{{ tunnelConfig.cloudflared_token }}</div>
            <el-input v-model="configForm.cloudflared_token" type="password" show-password placeholder="输入新 Token（留空则不修改）" />
          </div>
        </el-form-item>
        <el-form-item label="localtunnel 子域名">
          <div class="config-field">
            <div v-if="tunnelConfig.localtunnel_subdomain" class="current-value">当前：{{ tunnelConfig.localtunnel_subdomain }}</div>
            <el-input v-model="configForm.localtunnel_subdomain" placeholder="输入新子域名（留空则不修改）" />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="configVisible = false">取消</el-button>
        <el-button type="primary" :loading="configSaving" @click="saveConfig">保存配置</el-button>
      </template>
    </el-dialog>

    <!-- 二维码弹窗 -->
    <el-dialog v-model="qrVisible" title="访问二维码" width="280px" align-center>
      <div class="qr-wrap"><canvas ref="qrCanvas2" /></div>
      <p class="qr-url">{{ qrUrl }}</p>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import QRCode from 'qrcode'
import { Plus, CopyDocument, FullScreen, Refresh, Delete, Setting } from '@element-plus/icons-vue'
import request from '@/api'

const list = ref([])
const mySites = ref([])
const providerColor = { ngrok: '#1f6f8b', cloudflared: '#8b5a2b', localtunnel: '#4b6584' }

const tunnelConfig = ref({ ngrok_token: '', cloudflared_token: '', localtunnel_subdomain: '' })

const providers = computed(() => [
  { name: 'ngrok', label: 'ngrok', desc: '稳定域名，需 Token', available: !!tunnelConfig.value.ngrok_token },
  { name: 'cloudflared', label: 'Cloudflare', desc: '免费隧道，需 Token', available: !!tunnelConfig.value.cloudflared_token || true },
  { name: 'localtunnel', label: 'localtunnel', desc: '免配置快速暴露', available: true },
])

const pubVisible = ref(false)
const publishing = ref(false)
const pubResult = ref(null)
const pubForm = reactive({ siteId: null, provider: 'cloudflared', mask: true, short: true, qr: true })
const qrCanvas = ref()
const qrCanvas2 = ref()
const qrVisible = ref(false)
const qrUrl = ref('')

const configVisible = ref(false)
const configSaving = ref(false)
const configForm = reactive({ ngrok_token: '', cloudflared_token: '', localtunnel_subdomain: '' })

onMounted(async () => {
  try {
    const [t, s, c] = await Promise.all([
      request.get('/tunnels'),
      request.get('/sites'),
      request.get('/tunnels/config'),
    ])
    list.value = t.data
    mySites.value = s.data
    tunnelConfig.value = c.data
  } catch {
    ElMessage.error('后端未连接，无法加载隧道数据')
  }
})

function openPublish() {
  pubResult.value = null
  pubForm.siteId = null
  pubVisible.value = true
}

function openConfig() {
  configForm.ngrok_token = ''
  configForm.cloudflared_token = ''
  configForm.localtunnel_subdomain = ''
  configVisible.value = true
}

async function saveConfig() {
  configSaving.value = true
  try {
    const payload = {}
    if (configForm.ngrok_token && !configForm.ngrok_token.includes('*')) {
      payload.ngrok_token = configForm.ngrok_token
    }
    if (configForm.cloudflared_token && !configForm.cloudflared_token.includes('*')) {
      payload.cloudflared_token = configForm.cloudflared_token
    }
    if (configForm.localtunnel_subdomain && !configForm.localtunnel_subdomain.includes('*')) {
      payload.localtunnel_subdomain = configForm.localtunnel_subdomain
    }
    if (Object.keys(payload).length === 0) {
      ElMessage.warning('未检测到新配置')
      configVisible.value = false
      return
    }
    const res = await request.put('/tunnels/config', payload)
    if (res.data.updated) {
      const fresh = await request.get('/tunnels/config')
      tunnelConfig.value = fresh.data
      ElMessage.success('配置已保存')
    } else {
      ElMessage.info('配置未变更')
    }
    configVisible.value = false
  } catch {
    ElMessage.error('保存失败')
  } finally {
    configSaving.value = false
  }
}

async function doPublish() {
  if (!pubForm.siteId) {
    ElMessage.warning('请选择要发布的站点')
    return
  }
  const provider = providers.value.find(p => p.name === pubForm.provider)
  if (!provider?.available) {
    ElMessage.warning(`请先配置 ${provider?.label} Token`)
    return
  }
  publishing.value = true
  try {
    const res = await request.post('/tunnels', {
      site_id: pubForm.siteId, provider: pubForm.provider,
      mask: pubForm.mask, short: pubForm.short
    })
    const row = res.data
    list.value.unshift(row)
    const displayUrl = row.targetUrl || row.publicUrl
    pubResult.value = { publicUrl: displayUrl, shortUrl: row.shortUrl }
    if (pubForm.qr) {
      await nextTick()
      QRCode.toCanvas(qrCanvas.value, displayUrl, { width: 150, margin: 1, color: { dark: '#00d4ff', light: '#0a0e1a' } })
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '发布失败')
  } finally {
    publishing.value = false
  }
}

async function toggle(row) {
  try {
    const res = await request.post(`/tunnels/${row.id}/toggle`)
    Object.assign(row, res.data)
    ElMessage.success(`隧道已${row.status === '运行中' ? '启动' : '停止'}`)
  } catch {
    ElMessage.error('操作失败')
  }
}

async function checkHealth(row) {
  try {
    const res = await request.post(`/tunnels/${row.id}/health`)
    row.health = res.data.health
    if (res.data.health.status === 'healthy') {
      ElMessage.success(`${row.provider} 隧道运行正常`)
    } else {
      ElMessage.warning(`${row.provider} 隧道异常：${res.data.health.message}`)
    }
  } catch {
    ElMessage.error('健康检查失败')
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除隧道「${row.publicUrl}」？`, '提示', { type: 'warning' })
    await request.delete(`/tunnels/${row.id}`)
    list.value = list.value.filter(t => t.id !== row.id)
    ElMessage.success('已删除')
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

function showQr(row) {
  qrUrl.value = row.targetUrl || row.publicUrl
  qrVisible.value = true
  nextTick(() => QRCode.toCanvas(qrCanvas2.value, qrUrl.value, { width: 180, margin: 1 }))
}

async function copy(text) {
  try { await navigator.clipboard.writeText(text); ElMessage.success('已复制') }
  catch { ElMessage.warning('复制失败，请手动复制') }
}
</script>

<style scoped>
.head-row { display: flex; justify-content: space-between; align-items: flex-start; }
.head-actions { display: flex; gap: 10px; }
.url-text { color: #7db8f7; font-size: 13px; }
.copy-btn { margin-left: 6px; cursor: pointer; color: var(--pl-text-dim); vertical-align: -2px; }
.copy-btn:hover { color: var(--pl-accent); }
.provider-row { display: flex; gap: 12px; width: 100%; }
.provider-card {
  flex: 1; border: 1px solid var(--pl-border); border-radius: 8px; padding: 12px;
  cursor: pointer; transition: all 0.2s; display: flex; flex-direction: column; gap: 6px;
}
.provider-card.active { border-color: var(--pl-accent); background: var(--pl-accent-dim); }
.provider-card.disabled { opacity: 0.6; cursor: not-allowed; }
.p-name { font-weight: 600; }
.p-desc { font-size: 12px; color: var(--pl-text-dim); }
.p-warn { margin-top: 4px; width: fit-content; }
.qr-wrap { display: flex; justify-content: center; padding: 8px 0; }
.result-urls { display: flex; flex-direction: column; gap: 6px; font-size: 14px; }
.qr-url { text-align: center; color: var(--pl-text-dim); font-size: 12px; word-break: break-all; }
.none { color: var(--pl-text-dim); }
.config-field { width: 100%; }
.current-value {
  font-size: 12px; color: var(--pl-accent); margin-bottom: 4px;
  font-family: 'Consolas', 'Monaco', monospace; letter-spacing: 1px;
}
</style>
