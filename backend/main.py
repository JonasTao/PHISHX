"""PHISHX · 影钩 后端启动入口：python main.py

默认监听 127.0.0.1（仅本机访问）。生产部署请通过 nginx/反向代理暴露，
或显式设置环境变量 HOST=0.0.0.0（请确保有其他网络层访问控制）。
"""

import os

import uvicorn

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    uvicorn.run("app.main:app", host=host, port=8000, reload=False)
