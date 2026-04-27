"""
管理员设置工具
用法：python set_admin.py
功能：将指定用户名设为管理员（is_admin=1）
"""
import sqlite3
import os

DB_PATH = "E:/paper1/instance/data.db"  # 数据库文件路径

def set_admin():
    if not os.path.exists(DB_PATH):
        print(f"❌ 数据库文件 {DB_PATH} 不存在，请先运行 app.py 初始化数据库。")
        return

    username = input("请输入要设为管理员的用户名: ").strip()
    if not username:
        print("❌ 用户名不能为空")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 检查用户是否存在
    cursor.execute("SELECT id, username, is_admin FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    if not user:
        print(f"❌ 用户 '{username}' 不存在")
        conn.close()
        return

    if user[2] == 1:
        print(f"ℹ️ 用户 '{username}' 已经是管理员了")
        conn.close()
        return

    # 更新为管理员
    cursor.execute("UPDATE users SET is_admin = 1 WHERE username = ?", (username,))
    conn.commit()
    print(f"✅ 用户 '{username}' 已成功设置为管理员！")
    conn.close()

if __name__ == "__main__":
    set_admin()