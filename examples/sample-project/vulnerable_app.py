"""示例项目：聚合若干典型安全/质量问题的小型 Python 代码（脱敏、无真实 PII）。

注意：以下“密钥 / 口令”均为虚构占位值，不指向任何真实服务或凭证，仅供 CodeLens 演示。
CodeLens 对本项目只读，不会修改任何源码。
"""
import os
import sqlite3

# 问题类型：硬编码敏感信息（虚构占位值，非真实凭证）
API_KEY = "sk-demo-0000000000000000"
DB_PASSWORD = "P@ssw0rd-demo-only"


def get_user(conn, user_id):
    # 问题类型：SQL 注入（字符串拼接构造查询）
    sql = "SELECT * FROM users WHERE id = " + user_id
    return conn.execute(sql).fetchall()


def load_config(path):
    # 问题类型：异常处理过宽且静默吞没
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        pass


def save(record):
    # 问题类型：异常处理缺失（未捕获异常即写入）
    conn = sqlite3.connect("demo.db")
    conn.execute("INSERT INTO records VALUES (?)", (record,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    print("示例项目：仅用于 CodeLens 演示，请勿用于生产。")