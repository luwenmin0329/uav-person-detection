# -*- coding: utf-8 -*-
"""登录鉴权接口"""
from fastapi import APIRouter, Header, Depends, HTTPException

from schemas import LoginIn
from services import auth
from services.auth import get_current_user
from routers.common import ok, fail

router = APIRouter(prefix='/api/auth', tags=['auth'])


@router.post('/login')
def login(body: LoginIn):
    result = auth.login(body.username, body.password)
    if result is None:
        raise HTTPException(status_code=401, detail='用户名或密码错误')
    token, username, role = result
    return ok({'token': token, 'username': username, 'role': role}, msg='登录成功')


@router.post('/logout')
def logout(authorization: str = Header(None)):
    if authorization and authorization.startswith('Bearer '):
        auth.logout(authorization[7:].strip())
    return ok(msg='已退出登录')


@router.get('/me')
def me(username: str = Depends(get_current_user)):
    return ok({'username': username})
