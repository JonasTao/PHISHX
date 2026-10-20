import sqlite3, os, sys

db_paths = [
    os.path.join(os.path.dirname(__file__), "phishlab.db"),
    os.path.join(os.path.dirname(__file__), "app.db"),
    os.path.join(os.path.dirname(__file__), "fish.db"),
]
db_path = None
for p in db_paths:
    if os.path.exists(p):
        db_path = p
        break

if not db_path:
    print("数据库文件未找到，请先启动后端")
    sys.exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(tunnels)")
cols = [row[1] for row in cursor.fetchall()]
print(f"数据库: {db_path}")
print(f"现有 tunnels 列: {cols}")

if "process_id" not in cols:
    cursor.execute("ALTER TABLE tunnels ADD COLUMN process_id INTEGER DEFAULT NULL")
    conn.commit()
    print("添加 process_id 列成功")
else:
    print("process_id 列已存在")

conn.close()
print("迁移完成")