from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, index=True)
    email = Column(String(128), default="")
    department = Column(String(64), default="")
    role = Column(String(32), default="安全管理员")
    risk_score = Column(Integer, default=0)
    hashed_password = Column(String(255))


class CloneSite(Base):
    __tablename__ = "clone_sites"
    id = Column(Integer, primary_key=True)
    name = Column(String(128))
    source = Column(String(16), default="custom")  # builtin / url_clone / custom
    origin_url = Column(String(255), default="")
    html = Column(Text, default="")
    category = Column(String(64), default="")
    vector = Column(String(16), default="harvester")  # 攻击向量
    status = Column(String(16), default="草稿")  # 模板 / 草稿 / 已发布
    slug = Column(String(64), unique=True, index=True)
    visits = Column(Integer, default=0)
    create_time = Column(DateTime, server_default=func.now())


class Tunnel(Base):
    __tablename__ = "tunnels"
    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("clone_sites.id"))
    provider = Column(String(16))
    public_url = Column(String(255))
    short_url = Column(String(64), default="-")
    status = Column(String(16), default="运行中")
    visits = Column(Integer, default=0)
    start_time = Column(DateTime, server_default=func.now())
    process_id = Column(Integer, nullable=True)


class Campaign(Base):
    __tablename__ = "campaigns"
    id = Column(Integer, primary_key=True)
    name = Column(String(128))
    site_id = Column(Integer, ForeignKey("clone_sites.id"), nullable=True)
    template_id = Column(Integer, ForeignKey("email_templates.id"), nullable=True)
    profile_id = Column(Integer, ForeignKey("sending_profiles.id"), nullable=True)
    targets = Column(JSON, default=list)  # 目标邮箱列表
    status = Column(String(16), default="待执行")
    launch_date = Column(DateTime, nullable=True)
    send_by = Column(DateTime, nullable=True)
    rate = Column(Integer, default=30)
    create_time = Column(DateTime, server_default=func.now())


class Credential(Base):
    __tablename__ = "credentials"
    id = Column(Integer, primary_key=True)
    site_id = Column(Integer, ForeignKey("clone_sites.id"), nullable=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True, index=True)
    payload = Column(JSON, default=dict)
    ip = Column(String(64), default="", index=True)
    ua = Column(String(255), default="")
    geo = Column(String(64), default="")
    time = Column(DateTime, server_default=func.now(), index=True)


class Event(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True)
    user_email = Column(String(128), default="", index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True, index=True)
    event = Column(String(16), index=True)  # created/sent/opened/clicked/submitted/reported
    ip = Column(String(64), default="")
    browser = Column(String(128), default="")
    time = Column(DateTime, server_default=func.now(), index=True)


class EmailTemplate(Base):
    __tablename__ = "email_templates"
    id = Column(Integer, primary_key=True)
    name = Column(String(128))
    category = Column(String(64), default="自定义")
    subject = Column(String(255), default="")
    envelope = Column(String(128), default="")
    html = Column(Text, default="")
    tracking = Column(Boolean, default=True)
    is_builtin = Column(Boolean, default=False)
    modified = Column(DateTime, server_default=func.now(), onupdate=func.now())


class TargetGroup(Base):
    __tablename__ = "target_groups"
    id = Column(Integer, primary_key=True)
    name = Column(String(128))
    modified = Column(DateTime, server_default=func.now(), onupdate=func.now())


class TargetMember(Base):
    __tablename__ = "target_members"
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("target_groups.id"))
    first_name = Column(String(64), default="")
    last_name = Column(String(64), default="")
    email = Column(String(128))
    position = Column(String(64), default="")


class SendingProfile(Base):
    __tablename__ = "sending_profiles"
    id = Column(Integer, primary_key=True)
    name = Column(String(128))
    host = Column(String(128))
    port = Column(Integer, default=587)
    encryption = Column(String(16), default="starttls")
    username = Column(String(128), default="")
    password = Column(String(255), default="")
    from_addr = Column(String(128), default="")
    reply_to = Column(String(128), default="")
    smtp_timeout = Column(Integer, default=30)
    headers = Column(JSON, default=list)
    modified = Column(DateTime, server_default=func.now(), onupdate=func.now())
