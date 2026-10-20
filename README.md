# PHISHX · 影钩

<p align="center">
  <img src="图标.png" alt="PHISHX · 影钩 Logo" width="200" />
</p>

> 钓鱼演练 / 安全意识培训平台（Phishing Simulation & Security Awareness Platform）

**PHISHX · 影钩**（Shadow Hook）是一套面向安全团队的 **钓鱼邮件演练与安全意识培训** 系统：克隆登录页、模拟钓鱼邮件、发布到公网、捕获「上钩」凭据、统计打开/点击/提交/举报等行为，最终生成可视化报表，用于衡量员工的安全意识水平。

> ⚠️ **合规与授权声明**：本工具仅用于**获得授权的安全测试、内部安全意识培训与钓鱼演练**。请勿在未取得目标方书面授权的情况下对他人系统、邮箱或个人发起任何形式的钓鱼或凭据收集活动。使用者须遵守当地法律法规及所在组织的安全政策。

---

## 一、功能特性

| 模块 | 说明 |
| --- | --- |
| 🔐 认证与权限 | JWT 登录认证、PBKDF2 密码哈希、登录限流防爆破、角色（安全管理员） |
| 🌐 克隆站点 | 内置 70+ 品牌登录页模板（邮箱/社交/云盘/流媒体/办公/金融/开发/电商/游戏），支持 URL 真实克隆（Playwright）、自定义 HTML |
| 📧 邮件模板 | 内置多套钓鱼邮件模板，支持 `{{.FirstName}}`、`{{.URL}}`、`{{.TrackingURL}}` 等变量与打开追踪像素 |
| 👥 目标人员 | 分组管理目标人员，CSV 批量导入 |
| ✉️ 发送配置 | SMTP 发信配置（SSL/TLS/STARTTLS），支持测试发信、连接检测、自定义邮件头 |
| 🚀 演练任务 | 创建演练、关联站点/邮件模板/发信配置/目标分组，自动展开目标邮箱并记录事件时间线 |
| 🕳️ 隧道发布 | 将本地站点通过 ngrok / cloudflared / localtunnel 发布到公网，支持短链、健康检查、进程启停 |
| 🎣 凭据捕获 | 公开落地页表单提交捕获凭据（IP/UA/浏览器/系统/地域），WebSocket 实时推送到管理台 |
| 📊 数据统计 | 总览仪表盘、近 7 日趋势、部门风险分布、演练明细与实时动态流 |
| 🖥️ 管理界面 | Vue 3 + Element Plus 前端，含矩阵雨动效、实时提示音、演示数据回退 |

---

## 二、技术栈

**后端（`backend/`）**

- Python 3 + [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn
- SQLAlchemy 2.0（默认 SQLite，可切 MySQL）
- PyJWT（JWT 认证）、PBKDF2-HMAC-SHA256 密码哈希
- Playwright + BeautifulSoup4（页面克隆，可选依赖）
- wsproto（WebSocket 实时推送）
- 内置 `ngrok` / `cloudflared` 二进制用于隧道发布

**前端（`frontend/`）**

- Vue 3 + Vite 5 + Pinia + Vue Router
- Element Plus（UI 组件库）
- Axios（HTTP 客户端）、ECharts（图表）、qrcode（二维码）

---

## 三、目录结构

```
PHISHX/
├── README.md                     # 本文档
├── .gitignore
├── 图标.png                       # 项目图标
├── backend/                      # 后端（FastAPI）
│   ├── main.py                   # 启动入口（python main.py）
│   ├── requirements.txt          # Python 依赖
│   ├── .env / .env.example       # 环境变量配置
│   ├── phishlab.db               # SQLite 数据库（运行后生成）
│   ├── tunnel_config.json        # 隧道配置（ngrok/cloudflared token）
│   ├── migrate_*.py              # 历史数据库迁移脚本
│   ├── bin/                      # 内置隧道二进制（cloudflared.exe / ngrok.exe）
│   └── app/
│       ├── main.py               # FastAPI 应用装配、CORS、路由注册、lifespan
│       ├── config.py             # 全局配置（环境变量覆盖）
│       ├── database.py           # SQLAlchemy engine / Session
│       ├── models.py             # ORM 数据模型
│       ├── schemas.py            # ORM → 前端字段序列化
│       ├── security.py           # 密码哈希 + JWT 生成/校验
│       ├── deps.py               # 认证依赖 get_current_user
│       ├── ratelimit.py          # 内存限流 / 去重器
│       ├── ws.py                 # WebSocket 连接管理
│       ├── cloner.py             # 真实页面克隆器（Playwright + BS4）
│       ├── pages.py              # 品牌登录页 HTML 生成器
│       ├── simulator.py          # 凭据捕获模拟器（演示用）
│       ├── seed.py               # 启动种子数据 + 内置模板
│       └── routers/              # API 路由
│           ├── auth.py           # 认证
│           ├── sites.py          # 克隆站点
│           ├── tunnels.py        # 隧道发布
│           ├── credentials.py    # 凭据中心
│           ├── campaigns.py      # 演练任务
│           ├── templates.py      # 邮件模板
│           ├── targets.py        # 目标人员
│           ├── profiles.py       # 发送配置
│           ├── stats.py          # 数据统计
│           └── phish.py          # 钓鱼落地页托管（公开）
└── frontend/                     # 前端（Vue 3 + Vite）
    ├── package.json
    ├── vite.config.js            # 开发代理 /api → 127.0.0.1:8000
    ├── index.html
    └── src/
        ├── main.js / App.vue
        ├── api/                  # axios 实例 + mock 演示数据
        ├── store/                # Pinia（auth / live 实时推送）
        ├── router/               # 路由与页面标题
        ├── layout/MainLayout.vue # 主布局（侧边栏 + 顶栏）
        ├── components/MatrixRain.vue  # 矩阵雨动效
        ├── styles/
        └── views/                # 页面视图
            ├── Login.vue
            ├── Dashboard.vue     # 数据总览
            ├── Campaigns.vue / CampaignDetail.vue
            ├── Credentials.vue   # 凭据中心
            ├── Reports.vue       # 数据报表
            ├── CloneSites.vue    # 克隆站点
            ├── EmailTemplates.vue
            ├── Targets.vue
            ├── SendingProfiles.vue
            └── Tunnels.vue
```

---

## 四、快速开始

### 1. 启动后端

```powershell
cd backend
pip install -r requirements.txt

# 可选：启用真实页面克隆能力（URL 克隆 / 按需克隆模板）
# pip install playwright
# python -m playwright install chromium

python main.py
```

后端默认监听 `http://127.0.0.1:8000`（仅本机访问）。接口文档见 `http://127.0.0.1:8000/docs`。

### 2. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

前端默认运行于 `http://localhost:5173`，通过 Vite 代理将 `/api` 转发到后端。

### 3. 登录

默认管理员账号（首次启动时由 `seed.py` 写入）：

| 用户名 | 密码 |
| --- | --- |
| `admin` | `admin123` |

> 生产部署前请务必修改默认密码，并设置随机 `JWT_SECRET`。

---

## 五、配置说明

后端配置均通过环境变量覆盖，示例见 `backend/.env.example`：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SIMULATE` | `0` | `1` 开启凭据捕获模拟器（演示用，定期生成捕获记录并广播） |
| `JWT_SECRET` | 开发默认值 | JWT 签名密钥，生产必须覆盖为随机长字符串 |
| `JWT_EXPIRE_MIN` | `720` | Token 有效期（分钟） |
| `DATABASE_URL` | `sqlite:///./phishlab.db` | 数据库连接串；MySQL 示例 `mysql+pymysql://user:pass@host:3306/phishlab` |
| `HOST` | `127.0.0.1` | 监听地址；生产如需暴露请配 `0.0.0.0` 并做好网络层访问控制 |
| `CORS_ORIGINS` | `http://localhost:5173,...` | CORS 白名单（逗号分隔） |
| `REDIRECT_AFTER_SUBMIT` | `https://www.microsoft.com` | 落地页提交后的跳转地址 |
| `LOGIN_MAX_ATTEMPTS` | `5` | 每个 IP+用户名在窗口期内最大失败次数 |
| `LOGIN_WINDOW_SEC` | `300` | 登录限流窗口期（秒） |

隧道配置保存在 `backend/tunnel_config.json`（在「隧道配置」页面填写）：

```json
{
  "ngrok_token": "",
  "cloudflared_token": "",
  "localtunnel_subdomain": ""
}
```

---

## 六、核心模块说明

### 1. 克隆站点（`app/cloner.py` + `app/pages.py`）

- `pages.py` 内置 70+ 品牌登录页，每个品牌有独立配色、Logo、布局（居中卡片 / 左右分栏 / 全屏背景）与文案；表单 `action` 为相对路径 `submit`，提交到本服务的捕获接口。
- `cloner.py` 通过 Playwright 抓取渲染后 HTML + BeautifulSoup 重写：改写表单 action、剥离外部脚本与事件属性（防 XSS 反弹）、内联 CSS 与资源、绝对化 URL、可选注入追踪像素。
- 依赖未安装或抓取失败时自动降级到内置登录页骨架。

### 2. 钓鱼落地页托管（`app/routers/phish.py`，公开无需认证）

| 路由 | 说明 |
| --- | --- |
| `GET /api/phish/{slug}` | 返回已发布站点 HTML，同 IP+slug 10 分钟内访问只计一次 |
| `POST /api/phish/{slug}/submit` | 捕获表单凭据 → 入库 → WebSocket 广播 → 跳转真实站点 |
| `GET /api/track/open.gif` | 邮件打开追踪像素（1×1 GIF，24h 内去重） |

### 3. 隧道发布（`app/routers/tunnels.py`）

支持三种公网隧道提供商，以独立子进程方式启动并解析公网 URL：

- **localtunnel**（默认，需 Node.js）
- **cloudflared**（内置 `bin/cloudflared.exe`）
- **ngrok**（需配置 Token，内置 `bin/ngrok.exe`）

支持启停、健康检查、进程存活检测与短链生成。

### 4. 凭据捕获与实时推送（`app/ws.py` + `app/simulator.py`）

- 捕获的凭据通过 WebSocket `/api/ws/credentials?token=<JWT>` 实时推送到管理台。
- 前端在 WebSocket 不可用时自动回退为本地模拟推送，保证演示可独立运行。
- `SIMULATE=1` 时后端定期生成模拟捕获记录，用于演示环境。

### 5. 事件模型（演练指标）

每个演练追踪以下事件（`Event.event`）：

| 事件 | 含义 |
| --- | --- |
| `created` | 演练已创建 |
| `sent` | 邮件已发送 |
| `opened` | 目标打开了邮件（追踪像素） |
| `clicked` | 目标点击了链接 |
| `submitted` | 目标提交了凭据（上钩） |
| `reported` | 目标举报了该邮件（安全意识强） |

---

## 七、API 概览

所有管理接口均需 `Authorization: Bearer <JWT>`，统一返回 `{"code": 0, "data": ...}`；`/phish/*` 与 `/track/*` 为公开接口。

| 模块 | 方法与路径 | 说明 |
| --- | --- | --- |
| 认证 | `POST /api/auth/login`、`GET /api/auth/me` | 登录 / 当前用户 |
| 克隆站点 | `GET/POST /api/sites`、`POST /api/sites/clone`、`DELETE /api/sites/{id}` | 站点 CRUD 与 URL 克隆 |
| 站点模板 | `GET/PUT/DELETE /api/sites/templates...` | 模板库管理、转为模板 |
| 隧道 | `GET/POST /api/tunnels`、`POST /api/tunnels/{id}/toggle`、`/health` | 隧道发布、启停、健康检查 |
| 凭据 | `GET/DELETE /api/credentials`、`GET /api/credentials/export` | 凭据列表、清空、CSV 导出 |
| 演练 | `GET/POST /api/campaigns`、`GET/DELETE /api/campaigns/{id}` | 演练任务管理 |
| 邮件模板 | `GET/POST /api/templates`、`PUT/DELETE /api/templates/{id}` | 邮件模板 CRUD |
| 目标 | `GET/POST /api/targets`、`POST /api/targets/{gid}/import` | 目标分组与 CSV 导入 |
| 发送配置 | `GET/POST /api/profiles`、`POST /api/profiles/{id}/test` | SMTP 配置与测试 |
| 统计 | `GET /api/stats/dashboard`、`/trend`、`/dept-risk` | 仪表盘数据 |
| 健康 | `GET /api/health` | 服务健康检查 |
| WebSocket | `WS /api/ws/credentials?token=...` | 实时凭据推送 |

---

## 八、典型使用流程

1. **准备目标**：在「目标人员」中创建分组并导入成员。
2. **准备站点**：从模板库选择或 URL 克隆一个登录页（如「企业邮箱登录」）。
3. **准备邮件**：选择或新建邮件模板，配置追踪变量。
4. **配置发信**：在「发送配置」中添加 SMTP 服务器并测试。
5. **创建演练**：关联站点、邮件模板、发信配置与目标分组，创建演练任务。
6. **发布站点**：在「隧道发布」中将站点发布到公网，取得钓鱼链接。
7. **观察结果**：在「凭据中心」「数据总览」「数据报表」实时查看打开、点击、提交、举报等指标。
8. **复盘培训**：针对「上钩」人员开展针对性安全意识教育。

---

## 九、安全与部署建议

- **默认值仅用于本地开发**：务必修改默认 `admin/admin123` 密码，并设置随机 `JWT_SECRET`。
- **默认仅本机监听**（`HOST=127.0.0.1`）。如需对外暴露，请通过反向代理并配合防火墙 / VPN / IP 白名单等网络层访问控制。
- 生产环境建议将数据库切换为 MySQL（`DATABASE_URL`），避免 SQLite 并发限制。
- 限流器为单进程内存实现，多 worker 部署时建议迁移到 Redis。
- `backend/bin/`、`tunnel_config.json`、`.env`、`*.db` 已加入 `.gitignore`，请勿提交凭据与令牌。
- 仅对获得授权的目标开展演练，并妥善保管捕获的凭据数据。
