"""迁移脚本：为 sending_profiles 表添加新字段"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'phishlab.db')
if not os.path.exists(db_path):
    print("数据库不存在，跳过迁移")
    exit(0)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sending_profiles'")
if not cursor.fetchone():
    print("Table sending_profiles does not exist，跳过迁移")
    conn.close()
    exit(0)

cursor.execute('PRAGMA table_info(sending_profiles)')
existing_cols = {row[1] for row in cursor.fetchall()}
print(f"现有列: {existing_cols}")

additions = [
    ('port', 'INTEGER DEFAULT 587'),
    ('encryption', 'VARCHAR(16) DEFAULT "starttls"'),
    ('reply_to', 'VARCHAR(128) DEFAULT ""'),
    ('smtp_timeout', 'INTEGER DEFAULT 30'),
]

for col_name, col_type in additions:
    if col_name not in existing_cols:
        print(f"添加列 {col_name}...")
        cursor.execute(f'ALTER TABLE sending_profiles ADD COLUMN {col_name} {col_type}')
        print(f"  成功")
    else:
        print(f"  列 {col_name} 已存在")

cursor.execute("UPDATE sending_profiles SET port = 587 WHERE port IS NULL")
cursor.execute("UPDATE sending_profiles SET encryption = 'starttls' WHERE encryption IS NULL")
cursor.execute("UPDATE sending_profiles SET reply_to = '' WHERE reply_to IS NULL")
cursor.execute("UPDATE sending_profiles SET smtp_timeout = 30 WHERE smtp_timeout IS NULL")

conn.commit()
conn.close()
print("\n迁移完成！")
