# -*- coding: utf-8 -*-
"""鉴权：用户表 + pbkdf2 密码哈希 + JWT。

- 密码用 pbkdf2_hmac(sha256) + 随机 salt 哈希入库，不存明文
- 登录成功签发 JWT（HS256），无状态；logout 把 jti 加入内存黑名单兜底吊销
- 黑名单为内存态，重启后清空（Demo 形态；生产环境可换 Redis 持久化）
"""
import hmac
import hashlib
import secrets
import threading
import time

import jwt
from fastapi import Header, HTTPException

from config import (
    JWT_SECRET, JWT_ALGORITHM, TOKEN_EXPIRE_SEC,
    DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD,
)
from database import db_cursor

ITERATIONS = 120_000
_revoked = set()       # 已吊销 token 的 jti
_lock = threading.Lock()


# ---------- 密码哈希 ----------
def _hash(password: str, salt: str) -> str:
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), ITERATIONS)
    return dk.hex()


def hash_password(password: str):
    """生成随机 salt 并返回 (密码哈希, salt)，均为十六进制字符串"""
    salt = secrets.token_hex(16)
    return _hash(password, salt), salt


def verify_password(password: str, salt: str, expected: str) -> bool:
    candidate = _hash(password, salt)
    return hmac.compare_digest(candidate, expected)


# ---------- 默认管理员初始化 ----------
def ensure_default_admin():
    """用户表为空时，用默认密码哈希写入初始管理员"""
    with db_cursor() as cur:
        cur.execute('SELECT COUNT(*) AS n FROM users')
        if cur.fetchone()['n'] > 0:
            return
        h, salt = hash_password(DEFAULT_ADMIN_PASSWORD)
        cur.execute(
            'INSERT INTO users (username, password_hash, salt, role) VALUES (?,?,?,?)',
            (DEFAULT_ADMIN_USERNAME, h, salt, 'admin'),
        )


# ---------- JWT ----------
def _create_token(username: str, role: str) -> str:
    now = int(time.time())
    payload = {
        'sub': username,
        'role': role,
        'iat': now,
        'exp': now + TOKEN_EXPIRE_SEC,
        'jti': secrets.token_hex(16),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _decode(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get('jti') in _revoked:
        return None
    return payload


def login(username: str, password: str):
    """校验账号密码，成功返回 (token, username, role)，失败返回 None"""
    with db_cursor() as cur:
        cur.execute('SELECT * FROM users WHERE username=?', (username,))
        row = cur.fetchone()
    if not row:
        return None
    if not verify_password(password, row['salt'], row['password_hash']):
        return None
    return _create_token(row['username'], row['role']), row['username'], row['role']


def logout(token: str):
    payload = _decode(token)
    if payload and payload.get('jti'):
        with _lock:
            _revoked.add(payload['jti'])


def verify_token(token: str):
    """供 WebSocket 握手等场景校验 token，返回用户名或 None"""
    if not token:
        return None
    payload = _decode(token)
    return payload.get('sub') if payload else None


async def get_current_user(authorization: str = Header(None)):
    """FastAPI 依赖：校验请求头中的 Bearer token，返回用户名"""
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(status_code=401, detail='未登录或缺少认证信息')
    token = authorization[7:].strip()
    username = verify_token(token)
    if username is None:
        raise HTTPException(status_code=401, detail='登录已过期，请重新登录')
    return username
