import os
import sqlite3

password = "super-secret-demo-password"


def find_user(conn, name):
    sql = "SELECT * FROM users WHERE name = '" + name + "'"
    return conn.execute(sql).fetchall()


def read_config(path):
    try:
        return open(path).read()
    except Exception:
        pass


def ping():
    return "pong"
