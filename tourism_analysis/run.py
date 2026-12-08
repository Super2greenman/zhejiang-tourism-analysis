# -*- coding: utf-8 -*-
"""
启动入口：检查依赖 → 检查数据库 → 启动服务。
由根目录的「启动系统.bat」调用，也可以直接 python run.py。
"""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)


def ensure_deps():
    try:
        import flask  # noqa: F401
        import pandas  # noqa: F401
        import openpyxl  # noqa: F401
        return True
    except ImportError as e:
        print(f"缺少依赖：{e.name}")
        print("正在自动安装，请稍候（约 1 分钟）…\n")

    req = os.path.join(HERE, "..", "requirements.txt")
    if os.path.exists(req):
        cmd = [sys.executable, "-m", "pip", "install", "-r", req]
    else:
        cmd = [sys.executable, "-m", "pip", "install", "flask", "pandas", "openpyxl"]

    try:
        subprocess.check_call(cmd)
    except Exception:
        print("\n依赖安装失败，请检查网络后重试，或手动执行：")
        print("  pip install flask pandas openpyxl")
        return False
    return True


def main():
    if not ensure_deps():
        input("\n按回车键退出…")
        return 1

    if not os.path.exists(os.path.join(HERE, "tourism.db")):
        print("未找到数据库，正在初始化…")
        import seed
        seed.seed()

    import app
    app.main()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n已停止。")
