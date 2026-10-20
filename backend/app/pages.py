"""钓鱼落地页 HTML 生成（含表单捕获，提交至捕获接口）。

每个品牌都有专属的设计：品牌色、Logo、布局风格、特色文案。
表单 action 均为相对路径 submit，提交到当前站点的捕获接口。
"""

import html as _html

# ── 品牌设计数据库 ──
# layout: card=居中卡片, split=左右分栏, fullbg=全屏背景
_BRANDS = {
    # ── 邮箱 ──
    "Gmail":        {"layout": "card",   "bg": "#f0f2f5", "card_bg": "#fff", "accent": "#1a73e8", "btn": "#1a73e8", "logo": "G",  "logo_bg": "#fff", "logo_fg": "#4285F4", "title": "登录", "sub": "使用您的 Google 帐号继续", "placeholder_u": "电子邮件", "placeholder_p": "输入密码", "btn_text": "下一步", "footer": "简体中文  |  帮助  |  隐私  |  条款"},
    "Outlook":      {"layout": "card",   "bg": "#0078D4", "card_bg": "#fff", "accent": "#0078D4", "btn": "#0078D4", "logo": "◇",  "logo_bg": "#0078D4", "logo_fg": "#fff", "title": "登录到 Microsoft 账户", "sub": "使用您的 Microsoft 账号登录", "placeholder_u": "电子邮件或电话号码", "placeholder_p": "密码", "btn_text": "登录", "footer": "无法登录?  |  创建账户  |  隐私声明"},
    "Yahoo Mail":   {"layout": "card",   "bg": "#6001D2", "card_bg": "#fff", "accent": "#6001D2", "btn": "#6001D2", "logo": "Y!", "logo_bg": "#6001D2", "logo_fg": "#fff", "title": "登录 Yahoo", "sub": "使用您的 Yahoo 账号", "placeholder_u": "电子邮件", "placeholder_p": "密码", "btn_text": "下一步", "footer": "忘记密码?  |  创建账户  |  条款"},
    "ProtonMail":   {"layout": "card",   "bg": "#6D4AFF", "card_bg": "#fff", "accent": "#6D4AFF", "btn": "#6D4AFF", "logo": "P",  "logo_bg": "#6D4AFF", "logo_fg": "#fff", "title": "Proton 登录", "sub": "加密邮箱，安全登录", "placeholder_u": "用户名", "placeholder_p": "邮箱密码", "btn_text": "登录", "footer": "忘记密码?  |  创建账户  |  隐私政策"},
    "Zoho Mail":    {"layout": "card",   "bg": "#C8202F", "card_bg": "#fff", "accent": "#C8202F", "btn": "#C8202F", "logo": "Z",  "logo_bg": "#C8202F", "logo_fg": "#fff", "title": "Zoho 邮箱登录", "sub": "一站式企业邮箱", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  条款"},
    "iCloud Mail":  {"layout": "card",   "bg": "#f5f5f7", "card_bg": "#fff", "accent": "#3693F3", "btn": "#007AFF", "logo": "☁",  "logo_bg": "#3693F3", "logo_fg": "#fff", "title": "iCloud 登录", "sub": "使用您的 Apple ID", "placeholder_u": "Apple ID", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  创建 Apple ID  |  隐私"},
    "AOL Mail":     {"layout": "card",   "bg": "#0F1923", "card_bg": "#fff", "accent": "#FF0B10", "btn": "#FF0B10", "logo": "AOL","logo_bg": "#FF0B10", "logo_fg": "#fff", "title": "AOL 登录", "sub": "使用您的 AOL 邮箱", "placeholder_u": "用户名或邮箱", "placeholder_p": "密码", "btn_text": "下一步", "footer": "忘记密码?  |  注册  |  帮助"},
    "QQ邮箱":       {"layout": "card",   "bg": "#f5f6f8", "card_bg": "#fff", "accent": "#12B7F5", "btn": "#12B7F5", "logo": "✉",  "logo_bg": "#12B7F5", "logo_fg": "#fff", "title": "QQ邮箱登录", "sub": "腾讯 QQ 邮箱", "placeholder_u": "QQ号码或邮箱", "placeholder_p": "QQ邮箱密码", "btn_text": "登 录", "footer": "忘记密码?  |  注册  |  手机版"},
    "163邮箱":      {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#E60012", "btn": "#E60012", "logo": "163","logo_bg": "#E60012", "logo_fg": "#fff", "title": "网易163邮箱", "sub": "中文邮箱第一品牌", "placeholder_u": "邮箱账号", "placeholder_p": "邮箱密码", "btn_text": "登 录", "footer": "忘记密码?  |  注册  |  手机版"},
    "Mail.ru":      {"layout": "card",   "bg": "#005FF9", "card_bg": "#fff", "accent": "#005FF9", "btn": "#005FF9", "logo": "@",  "logo_bg": "#005FF9", "logo_fg": "#fff", "title": "Mail.ru 登录", "sub": "使用您的 Mail.ru 邮箱", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  帮助"},
    # ── 社交 ──
    "Facebook":     {"layout": "card",   "bg": "#f0f2f5", "card_bg": "#fff", "accent": "#1877F2", "btn": "#1877F2", "logo": "f",  "logo_bg": "#1877F2", "logo_fg": "#fff", "title": "登录到 Facebook", "sub": "与朋友和世界保持联系", "placeholder_u": "邮箱或手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "创建新账户  |  忘记密码?"},
    "Instagram":    {"layout": "fullbg", "bg": "linear-gradient(45deg,#f09433,#e6683c,#dc2743,#cc2366,#bc1888)", "card_bg": "#fff", "accent": "#E1306C", "btn": "#0095F6", "logo": "◎",  "logo_bg": "transparent", "logo_fg": "#000", "title": "Instagram", "sub": "分享你的精彩时刻", "placeholder_u": "手机号或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册新账户"},
    "X (Twitter)":  {"layout": "card",   "bg": "#000", "card_bg": "#000", "accent": "#1D9BF0", "btn": "#fff", "btn_fg": "#000", "logo": "𝕏",  "logo_bg": "transparent", "logo_fg": "#fff", "title": "登录 X", "sub": "使用您的 X 账号", "placeholder_u": "电话、邮箱或用户名", "placeholder_p": "密码", "btn_text": "下一步", "footer": "忘记密码?  |  注册  |  条款"},
    "LinkedIn":     {"layout": "split",  "bg": "#f4f2ee", "card_bg": "#fff", "accent": "#0A66C2", "btn": "#0A66C2", "logo": "in", "logo_bg": "#0A66C2", "logo_fg": "#fff", "title": "登录领英", "sub": "欢迎回来，请登录账号", "placeholder_u": "邮箱或手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  加入领英  |  用户协议"},
    "Reddit":       {"layout": "card",   "bg": "#1A1A1B", "card_bg": "#1A1A1B", "accent": "#FF4500", "btn": "#FF4500", "logo": "r",  "logo_bg": "#FF4500", "logo_fg": "#fff", "title": "登录 Reddit", "sub": "Reddit — 所有精彩内容", "placeholder_u": "用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Reddit 条款"},
    "Telegram":     {"layout": "card",   "bg": "#517da2", "card_bg": "#fff", "accent": "#26A5E4", "btn": "#26A5E4", "logo": "✈",  "logo_bg": "#26A5E4", "logo_fg": "#fff", "title": "Telegram 登录", "sub": "快速、安全、免费", "placeholder_u": "电话号码", "placeholder_p": "密码", "btn_text": "下一步", "footer": "Telegram 是免费且安全的  |  使用 QR 登录"},
    "微信":         {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#07C160", "btn": "#07C160", "logo": "✦",  "logo_bg": "#07C160", "logo_fg": "#fff", "title": "微信登录", "sub": "扫一扫登录", "placeholder_u": "微信号/手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "找回密码  |  注册  |  微信安全"},
    "微博":         {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#E6162D", "btn": "#E6162D", "logo": "W",  "logo_bg": "#E6162D", "logo_fg": "#fff", "title": "微博登录", "sub": "随时随地分享身边的新鲜事", "placeholder_u": "手机/邮箱/微博号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  微博协议"},
    "TikTok":       {"layout": "fullbg", "bg": "linear-gradient(135deg,#000,#25F4EE,#FE2C55)", "card_bg": "#fff", "accent": "#FE2C55", "btn": "#000", "btn_fg": "#fff", "logo": "♪",  "logo_bg": "transparent", "logo_fg": "#000", "title": "TikTok 登录", "sub": "记录美好生活", "placeholder_u": "手机号或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  条款"},
    "Snapchat":     {"layout": "fullbg", "bg": "#FFFC00", "card_bg": "#fff", "accent": "#FFFC00", "btn": "#FFFC00", "btn_fg": "#000", "logo": "👻", "logo_bg": "transparent", "logo_fg": "#000", "title": "Snapchat 登录", "sub": "Snap! 分享你的故事", "placeholder_u": "用户名或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Snap 条款"},
    "Pinterest":    {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#E60023", "btn": "#E60023", "logo": "P",  "logo_bg": "#E60023", "logo_fg": "#fff", "title": "Pinterest 登录", "sub": "发现你的灵感", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  条款"},
    "VK":           {"layout": "card",   "bg": "#edeef0", "card_bg": "#fff", "accent": "#0077FF", "btn": "#0077FF", "logo": "VK", "logo_bg": "#0077FF", "logo_fg": "#fff", "title": "VK 登录", "sub": "俄罗斯最大社交网络", "placeholder_u": "电话或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  VK 条款"},
    # ── 云盘 ──
    "Google Drive": {"layout": "card",   "bg": "#f0f2f5", "card_bg": "#fff", "accent": "#1a73e8", "btn": "#1a73e8", "logo": "▲",  "logo_bg": "#fff", "logo_fg": "#0F9D58", "title": "登录 Google 云端硬盘", "sub": "使用您的 Google 帐号", "placeholder_u": "电子邮件", "placeholder_p": "密码", "btn_text": "下一步", "footer": "简体中文  |  帮助  |  隐私"},
    "OneDrive":     {"layout": "card",   "bg": "#0078D4", "card_bg": "#fff", "accent": "#0078D4", "btn": "#0078D4", "logo": "☁",  "logo_bg": "#0364B8", "logo_fg": "#fff", "title": "OneDrive 登录", "sub": "使用 Microsoft 账号", "placeholder_u": "电子邮件", "placeholder_p": "密码", "btn_text": "登录", "footer": "无法登录?  |  隐私声明  |  条款"},
    "Dropbox":      {"layout": "card",   "bg": "#f7f5f3", "card_bg": "#fff", "accent": "#0061FF", "btn": "#0061FF", "logo": "⬢",  "logo_bg": "#0061FF", "logo_fg": "#fff", "title": "Dropbox 登录", "sub": "安全地存储和分享文件", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Dropbox 条款"},
    "Box":          {"layout": "card",   "bg": "#0061D5", "card_bg": "#fff", "accent": "#0061D5", "btn": "#0061D5", "logo": "▢",  "logo_bg": "#0061D5", "logo_fg": "#fff", "title": "Box 登录", "sub": "企业内容云平台", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Box 条款"},
    "MEGA":         {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#D9272E", "btn": "#D9272E", "logo": "M",  "logo_bg": "#D9272E", "logo_fg": "#fff", "title": "MEGA 登录", "sub": "端到端加密云存储", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  MEGA 条款"},
    "iCloud Drive": {"layout": "card",   "bg": "#f5f5f7", "card_bg": "#fff", "accent": "#3693F3", "btn": "#007AFF", "logo": "☁",  "logo_bg": "#3693F3", "logo_fg": "#fff", "title": "iCloud 云盘登录", "sub": "使用您的 Apple ID", "placeholder_u": "Apple ID", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  创建 Apple ID  |  隐私"},
    "百度网盘":      {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#06A7FF", "btn": "#06A7FF", "logo": "百度","logo_bg": "#06A7FF", "logo_fg": "#fff", "title": "百度网盘登录", "sub": "让美好永远陪伴", "placeholder_u": "手机/邮箱/用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  手机版"},
    # ── 流媒体 ──
    "Netflix":      {"layout": "fullbg", "bg": "linear-gradient(180deg,rgba(0,0,0,.6),rgba(0,0,0,.9)),#000", "card_bg": "rgba(0,0,0,.75)", "accent": "#E50914", "btn": "#E50914", "logo": "N",  "logo_bg": "#E50914", "logo_fg": "#000", "title": "Netflix", "sub": "无限电影和电视剧", "placeholder_u": "邮箱或手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "需要帮助?  |  忘记密码?  |  注册"},
    "YouTube":      {"layout": "card",   "bg": "#f9f9f9", "card_bg": "#fff", "accent": "#FF0000", "btn": "#FF0000", "logo": "▶",  "logo_bg": "#FF0000", "logo_fg": "#fff", "title": "YouTube 登录", "sub": "使用 Google 帐号登录 YouTube", "placeholder_u": "电子邮件", "placeholder_p": "密码", "btn_text": "下一步", "footer": "简体中文  |  帮助  |  隐私"},
    "Spotify":      {"layout": "fullbg", "bg": "linear-gradient(135deg,#1DB954,#0a3d20)", "card_bg": "#000", "accent": "#1DB954", "btn": "#1DB954", "btn_fg": "#000", "logo": "♫",  "logo_bg": "transparent", "logo_fg": "#1DB954", "title": "Spotify", "sub": "音乐改变世界", "placeholder_u": "邮箱或用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Spotify 条款"},
    "Twitch":       {"layout": "fullbg", "bg": "linear-gradient(135deg,#9146FF,#5c16c5)", "card_bg": "#fff", "accent": "#9146FF", "btn": "#9146FF", "logo": "▶",  "logo_bg": "#9146FF", "logo_fg": "#fff", "title": "Twitch 登录", "sub": "游戏直播社区", "placeholder_u": "用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Twitch 条款"},
    "Hulu":         {"layout": "fullbg", "bg": "linear-gradient(135deg,#1CE783,#0FBE5A)", "card_bg": "#0a0a0a", "accent": "#1CE783", "btn": "#fff", "btn_fg": "#000", "logo": "hulu","logo_bg": "transparent", "logo_fg": "#1CE783", "title": "Hulu 登录", "sub": "无限流媒体娱乐", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Hulu 条款"},
    "Disney+":      {"layout": "fullbg", "bg": "linear-gradient(180deg,#0CC1F8,#113CCF)", "card_bg": "rgba(0,0,0,.7)", "accent": "#0CC1F8", "btn": "#0CC1F8", "btn_fg": "#fff", "logo": "D+", "logo_bg": "transparent", "logo_fg": "#fff", "title": "Disney+ 登录", "sub": "魔法从这里开始", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Disney 条款"},
    "Bilibili":     {"layout": "fullbg", "bg": "linear-gradient(135deg,#FB7299,#f5a3c0)", "card_bg": "#fff", "accent": "#FB7299", "btn": "#FB7299", "logo": "B",  "logo_bg": "#FB7299", "logo_fg": "#fff", "title": "哔哩哔哩登录", "sub": "弹幕视频网", "placeholder_u": "手机/邮箱/UID", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  哔哩哔哩"},
    "爱奇艺":       {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#00BE06", "btn": "#00BE06", "logo": "爱奇艺","logo_bg": "#00BE06", "logo_fg": "#fff", "title": "爱奇艺登录", "sub": "悦享品质", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  手机版"},
    # ── 办公 ──
    "Office 365":   {"layout": "card",   "bg": "#0078D4", "card_bg": "#fff", "accent": "#D83B01", "btn": "#0078D4", "logo": "O",  "logo_bg": "#D83B01", "logo_fg": "#fff", "title": "Microsoft 365 登录", "sub": "使用工作或学校账号", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "无法登录?  |  创建账户  |  隐私声明"},
    "Google Workspace":{"layout": "card","bg": "#f0f2f5", "card_bg": "#fff", "accent": "#1a73e8", "btn": "#1a73e8", "logo": "G",  "logo_bg": "#fff", "logo_fg": "#4285F4", "title": "登录 Google Workspace", "sub": "使用您的企业 Google 帐号", "placeholder_u": "电子邮件", "placeholder_p": "密码", "btn_text": "下一步", "footer": "简体中文  |  帮助  |  隐私"},
    "钉钉":         {"layout": "split",  "bg": "#f5f6f8", "card_bg": "#fff", "accent": "#1677FF", "btn": "#1677FF", "logo": "✦",  "logo_bg": "#1677FF", "logo_fg": "#fff", "title": "钉钉登录", "sub": "让工作更简单", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  钉钉安全"},
    "企业微信":      {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#07C160", "btn": "#07C160", "logo": "✦",  "logo_bg": "#07C160", "logo_fg": "#fff", "title": "企业微信登录", "sub": "连接企业的人与事", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  企业微信"},
    "飞书":         {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#3370FF", "btn": "#3370FF", "logo": "✦",  "logo_bg": "#3370FF", "logo_fg": "#fff", "title": "飞书登录", "sub": "先进企业协作平台", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  飞书安全"},
    "Zoom":         {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#2D8CFF", "btn": "#2D8CFF", "logo": "▣",  "logo_bg": "#2D8CFF", "logo_fg": "#fff", "title": "Zoom 登录", "sub": "视频会议，在线协作", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Zoom 条款"},
    "Slack":        {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#4A154B", "btn": "#611f69", "logo": "#",  "logo_bg": "#4A154B", "logo_fg": "#fff", "title": "Slack 登录", "sub": "where work happens", "placeholder_u": "工作区名称", "placeholder_p": "密码", "btn_text": "继续", "footer": "忘记密码?  |  注册  |  Slack 条款"},
    "Notion":       {"layout": "card",   "bg": "#fff", "card_bg": "#fff", "accent": "#000", "btn": "#000", "btn_fg": "#fff", "logo": "N",  "logo_bg": "#fff", "logo_fg": "#000", "title": "Notion 登录", "sub": "一个工作空间，无限可能", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "继续", "footer": "忘记密码?  |  注册  |  Notion 条款"},
    # ── 金融 ──
    "PayPal":       {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#003087", "btn": "#0070BA", "logo": "P",  "logo_bg": "#003087", "logo_fg": "#fff", "title": "PayPal 登录", "sub": "全球在线支付平台", "placeholder_u": "邮箱或手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  PayPal 条款"},
    "支付宝":       {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#1677FF", "btn": "#1677FF", "logo": "支", "logo_bg": "#1677FF", "logo_fg": "#fff", "title": "支付宝登录", "sub": "知托付", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  支付宝安全"},
    "微信支付":      {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#09BB07", "btn": "#09BB07", "logo": "✦",  "logo_bg": "#09BB07", "logo_fg": "#fff", "title": "微信支付登录", "sub": "微信支付，不止支付", "placeholder_u": "微信号/手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  微信安全"},
    "Stripe":       {"layout": "card",   "bg": "#0A2540", "card_bg": "#fff", "accent": "#635BFF", "btn": "#635BFF", "logo": "S",  "logo_bg": "#635BFF", "logo_fg": "#fff", "title": "Stripe 登录", "sub": "在线支付基础设施", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Stripe 条款"},
    "Coinbase":     {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#0052FF", "btn": "#0052FF", "logo": "◉",  "logo_bg": "#0052FF", "logo_fg": "#fff", "title": "Coinbase 登录", "sub": "买卖比特币和加密货币", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Coinbase 条款"},
    "Binance":      {"layout": "fullbg", "bg": "linear-gradient(135deg,#0B0E11,#1E2329)", "card_bg": "#181A20", "accent": "#F0B90B", "btn": "#F0B90B", "btn_fg": "#000", "logo": "B",  "logo_bg": "transparent", "logo_fg": "#F0B90B", "title": "Binance 登录", "sub": "全球最大加密交易所", "placeholder_u": "邮箱/手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Binance 条款"},
    "网银网关":      {"layout": "card",   "bg": "#f0f0f0", "card_bg": "#fff", "accent": "#c0392b", "btn": "#c0392b", "logo": "银", "logo_bg": "#c0392b", "logo_fg": "#fff", "title": "网上银行登录", "sub": "安全认证登录", "placeholder_u": "银行卡号/证件号", "placeholder_p": "网银密码", "btn_text": "登录", "footer": "忘记密码?  |  安全提示  |  客服"},
    # ── 开发 ──
    "GitHub":       {"layout": "card",   "bg": "#0d1117", "card_bg": "#161b22", "accent": "#58A6FF", "btn": "#238636", "logo": "⌥",  "logo_bg": "transparent", "logo_fg": "#fff", "title": "登录 GitHub", "sub": "使用您的 GitHub 账号", "placeholder_u": "用户名或邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  创建账户  |  GitHub 条款"},
    "GitLab":       {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#FC6D26", "btn": "#6B4FBB", "logo": "⌬",  "logo_bg": "#6B4FBB", "logo_fg": "#fff", "title": "GitLab 登录", "sub": "The DevOps Platform", "placeholder_u": "用户名或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  GitLab 条款"},
    "npm":          {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#CB3837", "btn": "#CB3837", "logo": "npm","logo_bg": "#CB3837", "logo_fg": "#fff", "title": "npm 登录", "sub": "JavaScript 包管理器", "placeholder_u": "用户名或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  npm 条款"},
    "Docker Hub":   {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#2496ED", "btn": "#2496ED", "logo": "🐳", "logo_bg": "#2496ED", "logo_fg": "#fff", "title": "Docker Hub 登录", "sub": "构建和分享容器镜像", "placeholder_u": "用户名或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Docker 条款"},
    "StackOverflow":{"layout": "card",   "bg": "#f1f2f3", "card_bg": "#fff", "accent": "#F48024", "btn": "#0a95ff", "logo": "S/", "logo_bg": "#F48024", "logo_fg": "#fff", "title": "Stack Overflow 登录", "sub": "最大的编程问答社区", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Stack Exchange"},
    "Vercel":       {"layout": "fullbg", "bg": "#000", "card_bg": "#111", "accent": "#666", "btn": "#fff", "btn_fg": "#000", "logo": "▲",  "logo_bg": "transparent", "logo_fg": "#fff", "title": "Vercel 登录", "sub": "部署前端应用", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "继续", "footer": "忘记密码?  |  注册  |  Vercel 条款"},
    # ── 电商 ──
    "Amazon":       {"layout": "card",   "bg": "#232F3E", "card_bg": "#fff", "accent": "#FF9900", "btn": "#FFD814", "btn_fg": "#0F1111", "logo": "a",  "logo_bg": "#FF9900", "logo_fg": "#232F3E", "title": "Amazon 登录", "sub": "使用您的 Amazon 账号", "placeholder_u": "邮箱或手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  创建账户  |  Amazon 条款"},
    "淘宝":         {"layout": "split",  "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#FF5000", "btn": "#FF5000", "logo": "淘", "logo_bg": "#FF5000", "logo_fg": "#fff", "title": "淘宝登录", "sub": "淘你喜欢", "placeholder_u": "手机号/会员名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  手机版"},
    "京东":         {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#E1251B", "btn": "#E1251B", "logo": "京东","logo_bg": "#E1251B", "logo_fg": "#fff", "title": "京东登录", "sub": "多快好省", "placeholder_u": "手机号/邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  手机版"},
    "eBay":         {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#E53238", "btn": "#3665F3", "logo": "eBay","logo_bg": "#E53238", "logo_fg": "#fff", "title": "eBay 登录", "sub": "买卖全球商品", "placeholder_u": "邮箱或用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  eBay 条款"},
    "Shopify":      {"layout": "card",   "bg": "#f5f5f5", "card_bg": "#fff", "accent": "#95BF47", "btn": "#5E8E3E", "logo": "S",  "logo_bg": "#95BF47", "logo_fg": "#fff", "title": "Shopify 登录", "sub": "创建你的在线商店", "placeholder_u": "商店名称或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Shopify 条款"},
    "拼多多":       {"layout": "fullbg", "bg": "linear-gradient(135deg,#E02E24,#f0544b)", "card_bg": "#fff", "accent": "#E02E24", "btn": "#E02E24", "logo": "拼", "logo_bg": "#E02E24", "logo_fg": "#fff", "title": "拼多多登录", "sub": "拼着买更便宜", "placeholder_u": "手机号", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  手机版"},
    # ── 游戏 ──
    "Steam":        {"layout": "fullbg", "bg": "linear-gradient(135deg,#1B2838,#2A475E)", "card_bg": "#171a21", "accent": "#66C0F4", "btn": "#5c7e10", "btn_fg": "#fff", "logo": "▣",  "logo_bg": "transparent", "logo_fg": "#66C0F4", "title": "Steam 登录", "sub": "Steam — 终极游戏平台", "placeholder_u": "Steam 账号名称", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  创建账户  |  Steam 条款"},
    "Epic Games":   {"layout": "fullbg", "bg": "linear-gradient(135deg,#0E0E10,#1c1c1f)", "card_bg": "#2a2a2e", "accent": "#0078F2", "btn": "#0078F2", "logo": "E",  "logo_bg": "transparent", "logo_fg": "#fff", "title": "Epic Games 登录", "sub": "使用 Epic 账号登录", "placeholder_u": "邮箱或用户名", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Epic 条款"},
    "Xbox":         {"layout": "fullbg", "bg": "linear-gradient(135deg,#107C10,#0e6e0e)", "card_bg": "#1a1a1a", "accent": "#107C10", "btn": "#107C10", "logo": "X",  "logo_bg": "transparent", "logo_fg": "#107C10", "title": "Xbox 登录", "sub": "使用 Microsoft 账号", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  Xbox 条款"},
    "PlayStation":  {"layout": "fullbg", "bg": "linear-gradient(135deg,#003791,#0070D1)", "card_bg": "#fff", "accent": "#0070D1", "btn": "#0070D1", "logo": "PS", "logo_bg": "transparent", "logo_fg": "#fff", "title": "PlayStation 登录", "sub": "使用 PSN 账号", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  PSN 条款"},
    "EA Origin":    {"layout": "fullbg", "bg": "linear-gradient(135deg,#161616,#2a2a2a)", "card_bg": "#1c1c1c", "accent": "#FF0000", "btn": "#FF6A00", "logo": "EA", "logo_bg": "transparent", "logo_fg": "#FF0000", "title": "EA Origin 登录", "sub": "Electronic Arts", "placeholder_u": "EA ID 或邮箱", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  EA 条款"},
    "战网":         {"layout": "fullbg", "bg": "linear-gradient(135deg,#0a0a0a,#1a1a2e)", "card_bg": "#151528", "accent": "#00B4FF", "btn": "#00B4FF", "logo": "Blizzard","logo_bg": "transparent","logo_fg": "#00B4FF", "title": "战网登录", "sub": "Blizzard Entertainment", "placeholder_u": "邮箱地址", "placeholder_p": "密码", "btn_text": "登录", "footer": "忘记密码?  |  注册  |  战网条款"},
}

# ── 通用默认品牌 ──
_DEFAULT = {
    "layout": "card", "bg": "#f0f2f5", "card_bg": "#fff", "accent": "#2563eb",
    "btn": "#2563eb", "btn_fg": "#fff", "logo": "L", "logo_bg": "#2563eb", "logo_fg": "#fff",
    "title": "安全登录", "sub": "请使用企业账号登录以继续",
    "placeholder_u": "name@company.com", "placeholder_p": "请输入密码",
    "btn_text": "登 录", "footer": "登录即代表同意《企业安全使用条款》",
}


def _esc(s: str) -> str:
    return _html.escape(s or "")


def _build_card(d: dict) -> str:
    btn_fg = d.get("btn_fg", "#fff")
    dark_page = d["bg"].startswith("#") and d["bg"] not in ("#fff", "#ffffff", "#f0f2f5", "#f5f5f5", "#f5f6f8", "#f9f9f9", "#f1f2f3", "#f7f5f3")
    page_fg = "#fff" if dark_page or "gradient" in d["bg"] or d["card_bg"] != "#fff" and d["card_bg"].startswith("#1") or d["card_bg"].startswith("#0") or d["card_bg"].startswith("#2") else "#333"
    if d["card_bg"] in ("#fff", "#ffffff"):
        card_fg = "#1f2937"
        label_fg = "#374151"
        sub_fg = "#6b7280"
    else:
        card_fg = "#e6edf3"
        label_fg = "#8b949e"
        sub_fg = "#6e7681"

    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{_esc(d["title"])}</title>
<style>
*{{box-sizing:border-box;margin:0;}}
body{{font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;background:{d["bg"]};min-height:100vh;display:flex;align-items:center;justify-content:center;}}
.box{{background:{d["card_bg"]};border-radius:12px;padding:40px 36px;width:380px;box-shadow:0 12px 40px rgba(0,0,0,.25);}}
.logo{{text-align:center;margin-bottom:24px;}}
.logo .mark{{width:52px;height:52px;border-radius:12px;display:inline-flex;align-items:center;justify-content:center;color:{d["logo_fg"]};font-size:28px;font-weight:700;background:{d["logo_bg"]};}}
h1{{font-size:20px;text-align:center;color:{card_fg};margin:12px 0 6px;}}
.sub{{text-align:center;color:{sub_fg};font-size:13px;margin-bottom:24px;}}
label{{font-size:13px;color:{label_fg};display:block;margin:14px 0 6px;}}
input{{width:100%;padding:12px 14px;border:1px solid {d["card_bg"] if d["card_bg"]!="#fff" else "#d1d5db"};border-radius:8px;font-size:14px;outline:none;background:{d["card_bg"]};color:{card_fg};}}
input:focus{{border-color:{d["accent"]};box-shadow:0 0 0 3px {d["accent"]}25;}}
button{{width:100%;margin-top:24px;padding:12px;border:none;border-radius:8px;background:{d["btn"]};color:{btn_fg};font-size:15px;font-weight:600;cursor:pointer;}}
button:hover{{opacity:.9;}}
.foot{{text-align:center;color:{sub_fg};font-size:12px;margin-top:20px;}}
</style></head><body>
<form class="box" method="post" action="submit">
<div class="logo"><span class="mark">{_esc(d["logo"])}</span></div>
<h1>{_esc(d["title"])}</h1>
<p class="sub">{_esc(d["sub"])}</p>
<label>{_esc(d["placeholder_u"].split("/")[0].split("或")[0].strip())}</label>
<input name="username" placeholder="{_esc(d["placeholder_u"])}" required>
<label>密码</label>
<input name="password" type="password" placeholder="{_esc(d["placeholder_p"])}" required>
<button type="submit">{_esc(d["btn_text"])}</button>
<p class="foot">{_esc(d["footer"])}</p>
</form></body></html>'''


def _build_split(d: dict) -> str:
    btn_fg = d.get("btn_fg", "#fff")
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{_esc(d["title"])}</title>
<style>
*{{box-sizing:border-box;margin:0;}}
body{{font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;background:{d["bg"]};min-height:100vh;display:flex;}}
.left{{flex:1;background:linear-gradient(135deg,{d["accent"]},{d["accent"]}cc);display:flex;flex-direction:column;align-items:center;justify-content:center;color:#fff;padding:40px;}}
.left .mark{{width:72px;height:72px;border-radius:16px;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.15);font-size:36px;font-weight:700;margin-bottom:20px;}}
.left h1{{font-size:28px;margin:0 0 8px;}}
.left p{{font-size:15px;opacity:.85;}}
.right{{width:420px;background:{d["card_bg"]};display:flex;flex-direction:column;justify-content:center;padding:60px 48px;box-shadow:-8px 0 30px rgba(0,0,0,.08);}}
.right h2{{font-size:22px;color:#1f2937;margin:0 0 6px;}}
.right .sub{{color:#6b7280;font-size:13px;margin-bottom:28px;}}
label{{font-size:13px;color:#374151;display:block;margin:14px 0 6px;}}
input{{width:100%;padding:12px 14px;border:1px solid #d1d5db;border-radius:8px;font-size:14px;outline:none;}}
input:focus{{border-color:{d["accent"]};box-shadow:0 0 0 3px {d["accent"]}25;}}
button{{width:100%;margin-top:24px;padding:12px;border:none;border-radius:8px;background:{d["btn"]};color:{btn_fg};font-size:15px;font-weight:600;cursor:pointer;}}
button:hover{{opacity:.9;}}
.foot{{text-align:center;color:#9ca3af;font-size:12px;margin-top:20px;}}
</style></head><body>
<form class="right" method="post" action="submit">
<h2>{_esc(d["title"])}</h2>
<p class="sub">{_esc(d["sub"])}</p>
<label>{_esc(d["placeholder_u"].split("/")[0].split("或")[0].strip())}</label>
<input name="username" placeholder="{_esc(d["placeholder_u"])}" required>
<label>密码</label>
<input name="password" type="password" placeholder="{_esc(d["placeholder_p"])}" required>
<button type="submit">{_esc(d["btn_text"])}</button>
<p class="foot">{_esc(d["footer"])}</p>
</form>
<div class="left">
<div class="mark">{_esc(d["logo"])}</div>
<h1>{_esc(d["title"])}</h1>
<p>{_esc(d["sub"])}</p>
</div></body></html>'''


def _build_fullbg(d: dict) -> str:
    btn_fg = d.get("btn_fg", "#fff")
    # 检测卡片是否深色
    cb = d["card_bg"]
    if cb.startswith("#") and cb not in ("#fff", "#ffffff"):
        # 深色卡片
        card_fg = "#e6edf3"
        label_fg = "#8b949e"
        sub_fg = "#6e7681"
        input_border = "#30363d"
    else:
        card_fg = "#1f2937"
        label_fg = "#374151"
        sub_fg = "#6b7280"
        input_border = "#d1d5db"

    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{_esc(d["title"])}</title>
<style>
*{{box-sizing:border-box;margin:0;}}
body{{font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;background:{d["bg"]};min-height:100vh;display:flex;align-items:center;justify-content:center;}}
.box{{background:{d["card_bg"]};border-radius:16px;padding:44px 36px;width:380px;backdrop-filter:blur(12px);box-shadow:0 16px 50px rgba(0,0,0,.3);}}
.logo{{text-align:center;margin-bottom:24px;}}
.logo .mark{{font-size:48px;font-weight:700;color:{d["logo_fg"]};}}
h1{{font-size:22px;text-align:center;color:{card_fg};margin:10px 0 6px;}}
.sub{{text-align:center;color:{sub_fg};font-size:13px;margin-bottom:24px;}}
label{{font-size:13px;color:{label_fg};display:block;margin:14px 0 6px;}}
input{{width:100%;padding:12px 14px;border:1px solid {input_border};border-radius:8px;font-size:14px;outline:none;background:{d["card_bg"]};color:{card_fg};}}
input:focus{{border-color:{d["accent"]};box-shadow:0 0 0 3px {d["accent"]}25;}}
button{{width:100%;margin-top:24px;padding:12px;border:none;border-radius:8px;background:{d["btn"]};color:{btn_fg};font-size:15px;font-weight:600;cursor:pointer;}}
button:hover{{opacity:.9;}}
.foot{{text-align:center;color:{sub_fg};font-size:12px;margin-top:20px;}}
</style></head><body>
<form class="box" method="post" action="submit">
<div class="logo"><span class="mark">{_esc(d["logo"])}</span></div>
<h1>{_esc(d["title"])}</h1>
<p class="sub">{_esc(d["sub"])}</p>
<label>{_esc(d["placeholder_u"].split("/")[0].split("或")[0].strip())}</label>
<input name="username" placeholder="{_esc(d["placeholder_u"])}" required>
<label>密码</label>
<input name="password" type="password" placeholder="{_esc(d["placeholder_p"])}" required>
<button type="submit">{_esc(d["btn_text"])}</button>
<p class="foot">{_esc(d["footer"])}</p>
</form></body></html>'''


def render_login_page(title: str, slug: str) -> str:
    """根据标题生成对应品牌的登录页面 HTML。"""
    d = _BRANDS.get(title, _DEFAULT).copy()
    if "btn_fg" not in d:
        d["btn_fg"] = "#fff"
    layout = d.get("layout", "card")
    if layout == "split":
        return _build_split(d)
    elif layout == "fullbg":
        return _build_fullbg(d)
    else:
        return _build_card(d)
