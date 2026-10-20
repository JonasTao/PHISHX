"""迁移脚本：为 email_templates 表添加缺失的列"""
import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'app.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查 email_templates 表是否存在
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='email_templates'")
if not cursor.fetchone():
    print("Table email_templates does not exist, will be created by SQLAlchemy")
    conn.close()
    exit(0)

# 获取现有列
cursor.execute('PRAGMA table_info(email_templates)')
existing_cols = {row[1] for row in cursor.fetchall()}
print(f"Existing columns: {existing_cols}")

# 需要添加的列
additions = [
    ('category', 'VARCHAR(64) DEFAULT "自定义"'),
    ('is_builtin', 'BOOLEAN DEFAULT 0'),
]

for col_name, col_type in additions:
    if col_name not in existing_cols:
        print(f"Adding column {col_name}...")
        cursor.execute(f'ALTER TABLE email_templates ADD COLUMN {col_name} {col_type}')
        print(f"  Column {col_name} added successfully")
    else:
        print(f"  Column {col_name} already exists")

# 为现有数据设置默认值
cursor.execute("UPDATE email_templates SET category = '自定义' WHERE category IS NULL")
cursor.execute("UPDATE email_templates SET is_builtin = 0 WHERE is_builtin IS NULL")

conn.commit()
conn.close()
print("\nMigration completed successfully!")
