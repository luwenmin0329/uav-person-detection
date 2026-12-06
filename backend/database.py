# -*- coding: utf-8 -*-
"""SQLite 数据库连接与建表（标准库 sqlite3，无额外 ORM 依赖）"""
import sqlite3
import threading
from contextlib import contextmanager

from config import DB_PATH

_lock = threading.Lock()


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


@contextmanager
def db_cursor():
    """上下文管理器：自动提交/回滚/关闭"""
    conn = get_conn()
    try:
        with _lock:
            cur = conn.cursor()
            yield cur
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """初始化数据表"""
    with db_cursor() as cur:
        # 设备表
        cur.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                device_id      TEXT PRIMARY KEY,
                location       TEXT,
                lng            REAL,
                lat            REAL,
                status         TEXT DEFAULT 'offline',
                threshold      REAL DEFAULT 0.55,
                last_heartbeat DATETIME
            )
        ''')

        # 用户表（密码存 pbkdf2 哈希 + 随机 salt，不存明文）
        cur.execute('''
            CREATE TABLE IF NOT EXISTS users (
                username      TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt          TEXT NOT NULL,
                role          TEXT DEFAULT 'admin',
                created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 检测记录表
        cur.execute('''
            CREATE TABLE IF NOT EXISTS detect_records (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP,
                device_id   TEXT,
                lng         REAL,
                lat         REAL,
                altitude    REAL,
                image_path  TEXT,
                count       INTEGER,
                max_conf    REAL,
                boxes       TEXT,
                status      TEXT DEFAULT 'normal'
            )
        ''')

        # 告警表
        cur.execute('''
            CREATE TABLE IF NOT EXISTS alarm_events (
                alarm_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP,
                device_id   TEXT,
                lng         REAL,
                lat         REAL,
                altitude    REAL,
                alarm_type  TEXT,
                count       INTEGER,
                image_path  TEXT,
                boxes       TEXT,
                status      TEXT DEFAULT 'pending',
                handler     TEXT,
                handle_note TEXT
            )
        ''')
