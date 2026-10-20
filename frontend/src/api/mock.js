/**
 * 静态参考数据与演示降级数据。
 * 业务数据（站点/隧道/演练/凭据/模板/分组/配置）已全部改由后端 API 提供，
 * 本文件仅保留：攻击向量库（SET 静态知识库）、模板变量、页面渐变色，
 * 以及后端不可达时的演示降级数据。
 */

/* ---------------- 模板卡片渐变色（默认 fallback） ---------------- */
const palette = [
  ['#134e5e', '#71b280'], ['#42275a', '#734b6d'], ['#0f2027', '#2c5364'],
  ['#5c258d', '#4389a2'], ['#1f4037', '#99f2c8'], ['#603813', '#b29f94'],
  ['#16222a', '#3a6073'], ['#4b1248', '#f0c27b'], ['#232526', '#414345']
]

export function gradientOf(name) {
  let h = 0
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  const [a, b] = palette[h % palette.length]
  return `linear-gradient(135deg, ${a}, ${b})`
}

/* ---------------- 内置模板品牌库（按真实站点品牌色） ---------------- */
const BRAND_DB = {
  // 邮箱
  'Gmail':        { bg: '#ffffff', fg: '#4285F4', accent: '#EA4335', mark: 'G',  sub: 'Google Mail',    dark: false },
  'Outlook':      { bg: '#0078D4', fg: '#ffffff', accent: '#00A4EF', mark: 'O',  sub: 'Microsoft',     dark: true  },
  'Yahoo Mail':   { bg: '#6001D2', fg: '#ffffff', accent: '#F0267E', mark: 'Y!', sub: 'Yahoo!',         dark: true  },
  'ProtonMail':   { bg: '#6D4AFF', fg: '#ffffff', accent: '#FFC857', mark: 'P',  sub: 'Encrypted',      dark: true  },
  'Zoho Mail':    { bg: '#C8202F', fg: '#ffffff', accent: '#FFA73A', mark: 'Z',  sub: 'Zoho',           dark: true  },
  'iCloud Mail':  { bg: '#3693F3', fg: '#ffffff', accent: '#ffffff', mark: '☁',  sub: 'Apple iCloud',   dark: true  },
  'AOL Mail':     { bg: '#0F1923', fg: '#FF0B10', accent: '#00ADEF', mark: 'AOL', sub: 'AOL.com',       dark: true  },
  // 社交
  'Facebook':     { bg: '#1877F2', fg: '#ffffff', accent: '#42A5F5', mark: 'f',  sub: 'Meta',           dark: true  },
  'X (Twitter)':  { bg: '#000000', fg: '#ffffff', accent: '#1D9BF0', mark: '𝕏',  sub: 'Twitter',        dark: true  },
  'LinkedIn':     { bg: '#0A66C2', fg: '#ffffff', accent: '#3B82F6', mark: 'in', sub: 'Microsoft',     dark: true  },
  'Reddit':       { bg: '#FF4500', fg: '#ffffff', accent: '#FF8717', mark: 'r',  sub: 'Reddit Inc',     dark: true  },
  'Telegram':     { bg: '#26A5E4', fg: '#ffffff', accent: '#0088CC', mark: '✈',  sub: 'Telegram',       dark: true  },
  // 云盘
  'Google Drive': { bg: '#1FA463', fg: '#ffffff', accent: '#4285F4', mark: '▲',  sub: 'Google',         dark: true  },
  'OneDrive':     { bg: '#0364B8', fg: '#ffffff', accent: '#0078D4', mark: '☁',  sub: 'Microsoft',      dark: true  },
  'Dropbox':      { bg: '#0061FF', fg: '#ffffff', accent: '#B4D0E7', mark: '⬢',  sub: 'Dropbox Inc',    dark: true  },
  'Box':          { bg: '#0061D5', fg: '#ffffff', accent: '#00C6FF', mark: '▢',  sub: 'Box.com',        dark: true  },
  'MEGA':         { bg: '#D9272E', fg: '#ffffff', accent: '#FF5722', mark: 'M',  sub: 'MEGA.nz',        dark: true  },
  // 流媒体
  'Netflix':      { bg: '#E50914', fg: '#ffffff', accent: '#831010', mark: 'N',  sub: 'Netflix Inc',    dark: true  },
  'Spotify':      { bg: '#1DB954', fg: '#000000', accent: '#1ED760', mark: '♫',  sub: 'Music for all',  dark: true  },
  'Twitch':       { bg: '#9146FF', fg: '#ffffff', accent: '#A970FF', mark: '▶',  sub: 'Twitch.tv',      dark: true  },
  'Hulu':        { bg: '#1CE783', fg: '#000000', accent: '#0FBE5A', mark: 'hulu', sub: 'Hulu LLC',     dark: false },
  'Disney+':     { bg: '#0CC1F8', fg: '#ffffff', accent: '#113CCF', mark: 'D+',  sub: 'Disney Streaming', dark: true },
  // 办公
  'Office 365':   { bg: '#D83B01', fg: '#ffffff', accent: '#FFB900', mark: 'O',  sub: 'Microsoft 365',  dark: true  },
  'Slack':        { bg: '#4A154B', fg: '#ffffff', accent: '#ECB22E', mark: '#',  sub: 'Salesforce',     dark: true  },
  'Notion':       { bg: '#ffffff', fg: '#000000', accent: '#666666', mark: 'N',  sub: 'Notion Labs',    dark: false },
  'Zoom':         { bg: '#2D8CFF', fg: '#ffffff', accent: '#0E71EB', mark: '▣',  sub: 'Zoom Video',     dark: true  },
  // 金融
  'PayPal':       { bg: '#003087', fg: '#ffffff', accent: '#009CDE', mark: 'P',  sub: 'PayPal Inc',     dark: true  },
  'Stripe':       { bg: '#635BFF', fg: '#ffffff', accent: '#0A2540', mark: 'S',  sub: 'Stripe.com',     dark: true  },
  'Coinbase':     { bg: '#0052FF', fg: '#ffffff', accent: '#00C2FF', mark: '◉',  sub: 'Coinbase',       dark: true  },
  'Binance':      { bg: '#0B0E11', fg: '#F0B90B', accent: '#FCD535', mark: 'B',  sub: 'BNB Chain',      dark: true  },
  // 开发
  'GitHub':       { bg: '#0D1117', fg: '#ffffff', accent: '#58A6FF', mark: '⌥',  sub: 'Microsoft',       dark: true  },
  'GitLab':       { bg: '#292961', fg: '#ffffff', accent: '#FC6D26', mark: '⌬',  sub: 'GitLab Inc',     dark: true  },
  'npm':          { bg: '#CB3837', fg: '#ffffff', accent: '#FA7A01', mark: 'npm', sub: 'GitHub',         dark: true  },
  'Docker Hub':   { bg: '#2496ED', fg: '#ffffff', accent: '#0DB7ED', mark: '🐳',  sub: 'Docker Inc',     dark: true  },
  'StackOverflow':{ bg: '#F48024', fg: '#ffffff', accent: '#BCBBBB', mark: 'S/',  sub: 'Stack Exchange', dark: true  },
  'Vercel':       { bg: '#000000', fg: '#ffffff', accent: '#666666', mark: '▲',  sub: 'Vercel Inc',     dark: true  },
  // 电商
  'Amazon':       { bg: '#232F3E', fg: '#FF9900', accent: '#146EB4', mark: 'a',  sub: 'Amazon.com',     dark: true  },
  'eBay':         { bg: '#E53238', fg: '#ffffff', accent: '#0064D2', mark: 'eBay', sub: 'eBay Inc',     dark: true  },
  'Shopify':      { bg: '#95BF47', fg: '#ffffff', accent: '#5E8E3E', mark: 'S',  sub: 'Shopify Inc',     dark: true  },
  // 游戏
  'Steam':        { bg: '#1B2838', fg: '#66C0F4', accent: '#2A475E', mark: '▣',  sub: 'Valve',           dark: true  },
  'Epic Games':   { bg: '#0E0E10', fg: '#FFFFFF', accent: '#0078F2', mark: 'E',  sub: 'Epic Games',      dark: true  },
  'EA Origin':    { bg: '#161616', fg: '#FF0000', accent: '#FF6A00', mark: 'EA',  sub: 'Electronic Arts', dark: true },
}

export function brandOf(name) {
  const b = BRAND_DB[name]
  if (!b) {
    // 未在品牌库中的模板：使用 hash 渐变作为 fallback
    return { bg: null, fg: null, accent: null, mark: name.slice(0, 1), sub: '', dark: true, gradient: gradientOf(name) }
  }
  return { ...b, gradient: null }
}

/* ---------------- 攻击向量库（SEToolkit Website Attack Vectors） ---------------- */
export const attackVectors = [
  {
    id: 'harvester', name: '凭据收割', en: 'Credential Harvester',
    desc: '克隆登录页，捕获表单提交的全部字段。最常用、仿真度高的基础向量。',
    inject: '表单捕获脚本', risk: '基础', icon: 'Key'
  },
  {
    id: 'tabnabbing', name: '标签页劫持', en: 'Tabnabbing',
    desc: '页面侦测用户切换标签后，静默替换为伪造登录页，利用"已打开标签"信任心理。',
    inject: 'visibilitychange 侦测 + 页面替换脚本', risk: '进阶', icon: 'CopyDocument'
  },
  {
    id: 'webjacking', name: '覆盖层劫持', en: 'Web-Jacking',
    desc: '展示真实站点内容，在链接上覆盖恶意跳转层，点击后进入凭据收集页。',
    inject: '链接覆盖层注入脚本', risk: '进阶', icon: 'Crop'
  },
  {
    id: 'qr', name: '二维码向量', en: 'QRCode Vector',
    desc: '将钓鱼链接转为二维码，引导至移动端访问，绕开桌面端安全网关检测。',
    inject: '移动端落地页 + 二维码物料', risk: '场景', icon: 'FullScreen'
  }
]

/* ---------------- 邮件模板变量（GoPhish 语法） ---------------- */
export const templateVars = ['{{.FirstName}}', '{{.LastName}}', '{{.Email}}', '{{.Position}}', '{{.URL}}', '{{.TrackingURL}}']

/* ---------------- Dashboard 降级数据（后端未启动时展示） ---------------- */
export const dashStats = { sent: 1000, opened: 800, clicked: 230, submitted: 80, reported: 45 }
export const trend7d = {
  days: ['07-24', '07-25', '07-26', '07-27', '07-28', '07-29', '07-30'],
  clicked: [12, 25, 18, 30, 46, 52, 47],
  submitted: [3, 8, 5, 11, 18, 22, 13]
}
export const deptRisk = [
  { dept: '财务部', value: 19 }, { dept: '市场部', value: 15 }, { dept: '研发部', value: 12 },
  { dept: '人事部', value: 9 }, { dept: '销售部', value: 14 }, { dept: '运维部', value: 6 }
]

/* ---------------- 凭据本地模拟（WebSocket 未连接时降级推送） ---------------- */
const credUsers = ['zhang.wei', 'li.na', 'wang.fang', 'chen.jun', 'liu.yang', 'zhao.min', 'sun.qian', 'zhou.jie', 'wu.lei', 'zheng.ting', 'hr_admin', 'finance01']
const domains = ['example.com', 'corp.cn', 'company.net']
const uas = [
  ['Chrome 126', 'Windows 11'], ['Edge 126', 'Windows 10'], ['Safari 17', 'iPhone'],
  ['Chrome 125', 'Android'], ['Firefox 127', 'macOS'], ['Safari 17', 'macOS']
]
const geos = ['北京', '上海', '广州', '深圳', '杭州', '成都', '南京', '武汉']
const siteNames = ['企业邮箱登录', 'OA 统一认证', '薪资查询系统']

let credSeq = 1000
export function randomCredential() {
  const user = credUsers[Math.floor(Math.random() * credUsers.length)]
  const domain = domains[Math.floor(Math.random() * domains.length)]
  const [browser, os] = uas[Math.floor(Math.random() * uas.length)]
  const pwd = Array.from({ length: 8 + Math.floor(Math.random() * 4) }, () =>
    'abcdefgh23456789ABCDEFGH!@#'.charAt(Math.floor(Math.random() * 27))
  ).join('')
  return {
    id: ++credSeq,
    site: siteNames[Math.floor(Math.random() * siteNames.length)],
    username: `${user}@${domain}`,
    password: pwd,
    ip: `${Math.floor(Math.random() * 223) + 1}.${rnd255()}.${rnd255()}.${rnd255()}`,
    browser, os,
    geo: geos[Math.floor(Math.random() * geos.length)],
    time: new Date().toLocaleString('zh-CN', { hour12: false })
  }
}
function rnd255() { return Math.floor(Math.random() * 255) }
