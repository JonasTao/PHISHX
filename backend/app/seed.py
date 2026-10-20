"""启动种子数据：仅在空库时写入，与前端演示数据对齐。"""

from datetime import datetime, timedelta

from .database import SessionLocal
from .models import (
    Campaign, CloneSite, Credential, EmailTemplate, Event, SendingProfile,
    TargetGroup, TargetMember, Tunnel, User,
)
from .pages import render_login_page
from .security import hash_password

BUILTIN_TEMPLATES = {
    "邮箱": ["Gmail", "Outlook", "Yahoo Mail", "QQ邮箱", "163邮箱", "ProtonMail", "Zoho Mail", "iCloud Mail", "AOL Mail", "Mail.ru"],
    "社交": ["Facebook", "Instagram", "X (Twitter)", "LinkedIn", "微信", "微博", "TikTok", "Snapchat", "Reddit", "Pinterest", "VK", "Telegram"],
    "云盘": ["Google Drive", "OneDrive", "Dropbox", "百度网盘", "Box", "MEGA", "iCloud Drive"],
    "流媒体": ["Netflix", "YouTube", "Spotify", "Twitch", "Hulu", "Disney+", "Bilibili", "爱奇艺"],
    "办公": ["Office 365", "Google Workspace", "钉钉", "企业微信", "飞书", "Zoom", "Slack", "Notion"],
    "金融": ["PayPal", "支付宝", "微信支付", "Stripe", "网银网关", "Coinbase", "Binance"],
    "开发": ["GitHub", "GitLab", "npm", "Docker Hub", "StackOverflow", "Vercel"],
    "电商": ["Amazon", "淘宝", "京东", "eBay", "Shopify", "拼多多"],
    "游戏": ["Steam", "Epic Games", "Xbox", "PlayStation", "EA Origin", "战网"],
}


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return

        db.add(User(username="admin", email="admin@phishlab.local",
                    role="安全管理员", hashed_password=hash_password("admin123")))

        # 内置模板库：提前为每个模板生成专属品牌登录页 HTML（无需按需克隆）。
        # 配置 origin_url 仅用于标识可克隆模板，真实 URL 来自 cloner.BUILTIN_TEMPLATE_URLS。
        for cat, names in BUILTIN_TEMPLATES.items():
            for n in names:
                slug = f"tpl-{n.lower().replace(' ', '-')}"
                db.add(CloneSite(name=n, source="builtin", category=cat,
                                 status="模板", slug=slug, visits=0,
                                 html=render_login_page(n, slug), origin_url=n))

        # 我的站点（演示数据，直接用通用登录页保证可见）
        s1 = CloneSite(name="企业邮箱登录", source="builtin", origin_url="Outlook 模板",
                       category="邮箱", status="已发布", slug="mail-login", visits=486,
                       html=render_login_page("企业邮箱", "mail-login"))
        s2 = CloneSite(name="OA 统一认证", source="url_clone", origin_url="https://oa.example.com",
                       category="办公", status="已发布", slug="oa-login", visits=231,
                       html=render_login_page("OA 认证", "oa-login"))
        s3 = CloneSite(name="薪资查询系统", source="custom", origin_url="自定义页面",
                       category="办公", status="草稿", slug="salary-sys", visits=0,
                       html=render_login_page("薪资查询", "salary-sys"))
        db.add_all([s1, s2, s3])
        db.flush()

        db.add_all([
            Tunnel(site_id=s1.id, provider="ngrok",
                   public_url="http://localhost:8000/api/phish/mail-login",
                   short_url="https://s.plab.cn/a3f9", status="运行中", visits=486),
            Tunnel(site_id=s2.id, provider="cloudflared",
                   public_url="http://localhost:8000/api/phish/oa-login",
                   short_url="https://s.plab.cn/b81c", status="运行中", visits=231),
        ])

        db.add_all([
            EmailTemplate(name="薪资调整确认", subject="【重要】薪资调整确认通知",
                          envelope="hr@example-corp.com", tracking=True,
                          html="<p>{{.FirstName}}，您好：</p><p>2026 年度薪资调整已生效，请及时登录系统确认。</p><p><a href=\"{{.URL}}\">点击确认</a></p>"),
            EmailTemplate(name="邮箱密码过期", subject="您的企业邮箱密码即将过期",
                          envelope="it-admin@example-corp.com", tracking=True,
                          html="<p>尊敬的 {{.FirstName}} {{.LastName}}：</p><p>您的邮箱密码将在 24 小时后过期。</p><p><a href=\"{{.URL}}\">立即更新</a></p>"),
            EmailTemplate(name="年度安全培训提醒", subject="请完成年度信息安全培训（截止本周五）",
                          envelope="security@example-corp.com", tracking=True,
                          html="<p>{{.FirstName}}，您的年度安全培训尚未完成。</p><p><a href=\"{{.URL}}\">进入培训平台</a></p>"),
        ])

        g1 = TargetGroup(name="财务部全员")
        g2 = TargetGroup(name="新员工-2026Q2")
        g3 = TargetGroup(name="高管团队")
        db.add_all([g1, g2, g3])
        db.flush()
        db.add_all([
            TargetMember(group_id=g1.id, first_name="伟", last_name="张", email="zhang.wei@example.com", position="会计"),
            TargetMember(group_id=g1.id, first_name="娜", last_name="李", email="li.na@example.com", position="出纳"),
            TargetMember(group_id=g1.id, first_name="芳", last_name="王", email="wang.fang@example.com", position="财务经理"),
            TargetMember(group_id=g2.id, first_name="俊", last_name="陈", email="chen.jun@example.com", position="实习生"),
            TargetMember(group_id=g2.id, first_name="洋", last_name="刘", email="liu.yang@example.com", position="初级工程师"),
            TargetMember(group_id=g3.id, first_name="敏", last_name="赵", email="zhao.min@example.com", position="VP"),
        ])

        db.add_all([
            SendingProfile(name="smtp-relay-01", host="smtp.relay01.com:587",
                           username="phish@relay01.com", from_addr="hr@example-corp.com",
                           headers=[{"key": "X-Mailer", "value": "Microsoft Outlook 16.0"}]),
            SendingProfile(name="smtp-relay-02", host="smtp.relay02.com:465",
                           username="notify@relay02.com", from_addr="it-admin@example-corp.com",
                           headers=[]),
        ])
        db.flush()

        targets = ["zhang.wei@example.com", "li.na@example.com", "wang.fang@example.com",
                   "chen.jun@example.com", "liu.yang@example.com", "zhao.min@example.com"]
        c1 = Campaign(name="2026Q3 全员钓鱼演练", site_id=s1.id, targets=targets, status="进行中", rate=30)
        c2 = Campaign(name="财务部专项演练", site_id=s3.id, targets=targets[:3], status="已完成", rate=20)
        db.add_all([c1, c2])
        db.flush()

        # 事件时间线（演练详情页）
        base = datetime.now() - timedelta(days=2)
        flow = ["created", "sent", "opened", "clicked", "submitted"]
        for i, email in enumerate(targets):
            depth = 2 + (i * 7) % 4  # 2~5 阶段
            for j, ev in enumerate(flow[:depth]):
                db.add(Event(user_email=email, campaign_id=c1.id, event=ev,
                             ip=f"10.0.0.{10 + i}", browser="Chrome 126",
                             time=base + timedelta(minutes=35 * j + i * 3)))
        db.add(Event(user_email="zhao.min@example.com", campaign_id=c1.id, event="reported",
                     ip="10.0.0.15", browser="Safari 17", time=base + timedelta(hours=3)))

        # 历史凭据
        db.add_all([
            Credential(site_id=s1.id, campaign_id=c1.id,
                       payload={"username": "zhang.wei@example.com", "password": "Zw#2026abc"},
                       ip="10.0.0.10", ua="Mozilla/5.0 (Windows NT 10.0) Chrome/126", geo="北京"),
            Credential(site_id=s2.id, campaign_id=c1.id,
                       payload={"username": "li.na@example.com", "password": "lina!pass88"},
                       ip="10.0.0.11", ua="Mozilla/5.0 (iPhone) Safari/17", geo="上海"),
        ])

        db.commit()
    finally:
        db.close()


def ensure_template_html() -> int:
    """补全/修正模板库的 HTML（每次启动调用）。
    - html 为空：用 render_login_page 生成品牌化登录页
    - html 体积过大（>10KB，通常是 Playwright 真实克隆缓存）：替换为轻量品牌化页面，
      避免前端 iframe 预览因 srcdoc 过大而卡顿/不显示
    返回处理的模板数量。
    """
    db = SessionLocal()
    try:
        rows = db.query(CloneSite).filter(CloneSite.status == "模板").all()
        to_fix = []
        for tpl in rows:
            h = tpl.html or ""
            if not h or len(h) > 10000:
                to_fix.append(tpl)
        if not to_fix:
            return 0
        for tpl in to_fix:
            tpl.html = render_login_page(tpl.name, tpl.slug)
        db.commit()
        return len(to_fix)
    finally:
        db.close()


BUILTIN_EMAIL_TEMPLATES = [
    {
        "name": "密码重置通知",
        "category": "账户安全",
        "subject": "{{.FirstName}}，您的密码即将过期",
        "envelope": "secure-noreply@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #f5f7fa; padding: 24px; border-radius: 8px 8px 0 0; text-align: center;">
    <div style="background: #e74c3c; color: #fff; width: 48px; height: 48px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 24px;">🔒</div>
    <h2 style="color: #e74c3c; margin: 12px 0 0;">密码即将过期</h2>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}} {{.LastName}}：</p>
    <p>我们检测到您的账户密码将于 <strong>24 小时内过期</strong>。为确保账户安全，请立即点击下方链接重置密码：</p>
    <p style="text-align: center; margin: 24px 0;">
      <a href="{{.URL}}" style="background: #e74c3c; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">立即重置密码</a>
    </p>
    <p style="color: #888; font-size: 13px;">如果您未在 24 小时内重置密码，账户将被暂时锁定。</p>
    <p style="color: #888; font-size: 13px;">如有疑问，请联系 IT 支持团队。</p>
    <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
    <p style="color: #aaa; font-size: 12px; text-align: center;">此邮件由系统自动发送，请勿回复</p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "账户异常登录警告",
        "category": "账户安全",
        "subject": "⚠ 检测到您的账户在新设备登录",
        "envelope": "security@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #fff3cd; border: 1px solid #ffc107; padding: 16px; border-radius: 8px 8px 0 0;">
    <h3 style="margin: 0; color: #856404;">⚠ 安全提醒</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}}：</p>
    <p>我们检测到您的账户于 <strong>{{.Email}}</strong> 在一台新设备上登录：</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #666;">设备类型</td><td>iPhone 15 / iOS 18.1</td></tr>
      <tr><td style="padding: 6px 0; color: #666;">位置</td><td>北京，中国</td></tr>
      <tr><td style="padding: 6px 0; color: #666;">时间</td><td>2026-07-31 14:23</td></tr>
    </table>
    <p>如果这是您本人操作，请忽略此邮件。如果不是，请立即点击下方链接修改密码：</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #ffc107; color: #333; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">立即查看详情</a>
    </p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "文件共享通知",
        "category": "业务协作",
        "subject": "{{.FirstName}}，张三分享了一份文件给您",
        "envelope": "docs-noreply@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #4285f4; padding: 20px; border-radius: 8px 8px 0 0; color: #fff;">
    <h3 style="margin: 0;">📄 文件共享通知</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>您好 {{.FirstName}}：</p>
    <p><strong>张三</strong> 与您共享了一份文件：</p>
    <div style="background: #f8f9fa; padding: 16px; border-radius: 6px; margin: 16px 0; border: 1px solid #e8eaed;">
      <div style="display: flex; align-items: center; gap: 12px;">
        <div style="font-size: 32px;">📊</div>
        <div>
          <div style="font-weight: bold;">2026年Q3销售数据.xlsx</div>
          <div style="color: #666; font-size: 13px;">1.2 MB · 2天前修改</div>
        </div>
      </div>
    </div>
    <p>点击下方链接查看和编辑文件：</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #4285f4; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">打开文件</a>
    </p>
    <p style="color: #888; font-size: 13px;">此链接仅对您有效，请勿转发给他人。</p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "薪资调整确认",
        "category": "HR通知",
        "subject": "【重要】{{.FirstName}}，您的薪资调整已生效",
        "envelope": "hr@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 24px; border-radius: 8px 8px 0 0; color: #fff; text-align: center;">
    <h2 style="margin: 0;">🎉 薪资调整通知</h2>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}} {{.LastName}}：</p>
    <p>感谢您一直以来的辛勤工作！经公司管理层批准，自 <strong>2026年8月1日</strong> 起，您的薪资将进行调整。</p>
    <p>具体调整详情请通过以下链接登录员工门户查看：</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #667eea; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">查看详情</a>
    </p>
    <p style="color: #888; font-size: 13px;">此信息属于公司机密，请勿向任何第三方透露。</p>
    <p style="color: #888; font-size: 13px;">如有疑问，请联系 HR 部门。</p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "账户验证链接",
        "category": "账户安全",
        "subject": "{{.FirstName}}，请验证您的账户",
        "envelope": "noreply@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #0078d4; padding: 20px; border-radius: 8px 8px 0 0; color: #fff;">
    <h3 style="margin: 0;">🔐 账户安全验证</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}}：</p>
    <p>为了确保您账户的安全，请点击下方链接完成身份验证：</p>
    <p style="text-align: center; margin: 24px 0;">
      <a href="{{.URL}}" style="background: #0078d4; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">验证账户</a>
    </p>
    <p style="color: #888; font-size: 13px;">此链接将在 30 分钟后过期。</p>
    <p style="color: #888; font-size: 13px;">如果您没有请求此操作，请立即修改密码。</p>
    <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
    <p style="color: #aaa; font-size: 12px; text-align: center;">安全中心 · 账户保护</p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "会议邀请",
        "category": "业务协作",
        "subject": "{{.FirstName}}，张三邀请您参加会议",
        "envelope": "calendar@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #1a73e8; padding: 20px; border-radius: 8px 8px 0 0; color: #fff;">
    <h3 style="margin: 0;">📅 会议邀请</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>您好 {{.FirstName}}：</p>
    <p><strong>张三</strong> 邀请您参加以下会议：</p>
    <div style="background: #f8f9fa; padding: 16px; border-radius: 6px; margin: 16px 0; border-left: 4px solid #1a73e8;">
      <div style="font-weight: bold; margin-bottom: 8px;">Q3 产品规划评审会</div>
      <div style="color: #666; font-size: 14px;">📅 2026年8月5日 (周三) 14:00 - 16:00</div>
      <div style="color: #666; font-size: 14px;">📍 会议室 A301 / 或线上 Zoom</div>
    </div>
    <p>请点击下方链接确认参会：</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #1a73e8; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">查看详情</a>
    </p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "IT 服务台通知",
        "category": "IT支持",
        "subject": "【IT服务台】您的工单已处理",
        "envelope": "it-support@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #28a745; padding: 20px; border-radius: 8px 8px 0 0; color: #fff;">
    <h3 style="margin: 0;">✅ IT 服务台</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}}：</p>
    <p>您提交的 IT 工单已处理完成：</p>
    <div style="background: #f8f9fa; padding: 16px; border-radius: 6px; margin: 16px 0;">
      <table style="width: 100%; border-collapse: collapse;">
        <tr><td style="padding: 4px 0; color: #666; width: 100px;">工单号</td><td>#INC-2026-0731</td></tr>
        <tr><td style="padding: 4px 0; color: #666;">问题类型</td><td>VPN 无法连接</td></tr>
        <tr><td style="padding: 4px 0; color: #666;">处理人</td><td>李工</td></tr>
        <tr><td style="padding: 4px 0; color: #666;">状态</td><td style="color: #28a745;">已解决</td></tr>
      </table>
    </div>
    <p>请点击链接查看详情并对服务进行评价：</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #28a745; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">查看工单</a>
    </p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
    {
        "name": "快递签收通知",
        "category": "日常通知",
        "subject": "{{.FirstName}}，您的快递已送达前台",
        "envelope": "logistics@company.com",
        "tracking": True,
        "html": """<div style="font-family: -apple-system, Segoe UI, sans-serif; max-width: 520px; margin: 0 auto;">
  <div style="background: #f39c12; padding: 20px; border-radius: 8px 8px 0 0; color: #fff;">
    <h3 style="margin: 0;">📦 快递通知</h3>
  </div>
  <div style="background: #fff; padding: 24px; border: 1px solid #eee; border-top: none; border-radius: 0 0 8px 8px; line-height: 1.7;">
    <p>尊敬的 {{.FirstName}} {{.LastName}}：</p>
    <p>您的快递已送达公司前台，请及时领取：</p>
    <div style="background: #f8f9fa; padding: 16px; border-radius: 6px; margin: 16px 0; border: 1px solid #e8eaed;">
      <div style="display: flex; align-items: center; gap: 12px;">
        <div style="font-size: 32px;">📦</div>
        <div>
          <div style="font-weight: bold;">顺丰快递 · SF1234567890</div>
          <div style="color: #666; font-size: 13px;">办公桌/椅子/书籍</div>
        </div>
      </div>
    </div>
    <p>请在 <strong>3 个工作日内</strong> 到前台领取，逾期将退回。</p>
    <p style="text-align: center; margin: 20px 0;">
      <a href="{{.URL}}" style="background: #f39c12; color: #fff; padding: 12px 32px; border-radius: 6px; text-decoration: none; font-weight: bold;">查看详情</a>
    </p>
  </div>
</div>
<img src="{{.TrackingURL}}" width="1" height="1" alt="" style="display:none">""",
    },
]


def ensure_email_templates() -> int:
    """确保内置邮件模板存在（幂等，不覆盖用户自建模板）。"""
    db = SessionLocal()
    try:
        existing = {(t.name, t.category) for t in db.query(EmailTemplate).all()}
        added = 0
        for tpl in BUILTIN_EMAIL_TEMPLATES:
            if (tpl["name"], tpl["category"]) in existing:
                continue
            db.add(EmailTemplate(
                name=tpl["name"], category=tpl["category"],
                subject=tpl["subject"], envelope=tpl["envelope"],
                html=tpl["html"], tracking=tpl["tracking"],
                is_builtin=True,
            ))
            added += 1
        if added:
            db.commit()
        return added
    finally:
        db.close()
