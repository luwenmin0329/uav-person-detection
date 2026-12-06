# -*- coding: utf-8 -*-
"""FastAPI 后端入口
启动：uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""
import asyncio
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from config import UPLOAD_DIR, WEB_DIR, FRONTEND_DIST, HOST, PORT
from database import init_db
from routers import detect, records, alarms, devices, stream, auth
from ws.alarm_ws import alarm_manager
from services.cleanup import cleanup_expired_images, start_cleanup_scheduler
from services.stream import stream_manager
from services.auth import get_current_user, verify_token, ensure_default_admin

app = FastAPI(title='无人机人员检测后端服务', version='1.0.0')

# 鉴权路由（登录/登出/当前用户，免登录访问）
app.include_router(auth.router)

# 业务路由统一加登录依赖
auth_dep = [Depends(get_current_user)]
app.include_router(detect.router, dependencies=auth_dep)
app.include_router(records.router, dependencies=auth_dep)
app.include_router(alarms.router, dependencies=auth_dep)
app.include_router(devices.router, dependencies=auth_dep)
app.include_router(stream.router, dependencies=auth_dep)
app.include_router(stream.preview_router)

# 截图静态访问：/uploads/xxx.jpg
app.mount('/uploads', StaticFiles(directory=UPLOAD_DIR), name='uploads')

# 旧单文件前端保留作回退入口：/web/
app.mount('/web', StaticFiles(directory=WEB_DIR, html=True), name='web')

# 工程化前端（Vue3 + Vite）：构建产物静态资源目录；SPA history 回退路由在文件末尾统一注册
_DIST_EXISTS = os.path.isdir(FRONTEND_DIST)
if _DIST_EXISTS:
    _assets_dir = os.path.join(FRONTEND_DIST, 'assets')
    if os.path.isdir(_assets_dir):
        app.mount('/assets', StaticFiles(directory=_assets_dir), name='frontend-assets')


@app.on_event('startup')
async def startup():
    init_db()
    ensure_default_admin()       # 用户表为空时初始化默认管理员
    cleanup_expired_images()      # 启动时先清一次超期截图
    start_cleanup_scheduler()     # 后台定时清理
    stream_manager.set_loop(asyncio.get_running_loop())


@app.on_event('shutdown')
def shutdown():
    stream_manager.stop_all()     # 退出时停止所有视频流


@app.get('/api/health')
def health():
    return {'code': 0, 'msg': 'ok', 'data': {'status': 'running'}}


@app.websocket('/ws/alarm')
async def alarm_ws(ws: WebSocket):
    token = ws.query_params.get('token')
    if verify_token(token) is None:
        await ws.close(code=1008)
        return
    await alarm_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()   # 保持连接，忽略客户端消息
    except WebSocketDisconnect:
        await alarm_manager.disconnect(ws)


# 前端入口兜底：必须在所有 /api、/ws、/uploads、/web 路由之后注册，避免拦截后端接口
if _DIST_EXISTS:
    @app.get('/{full_path:path}')
    def spa_entry(full_path: str):
        candidate = os.path.join(FRONTEND_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(os.path.join(FRONTEND_DIST, 'index.html'))
else:
    @app.get('/')
    def root():
        return RedirectResponse(url='/web/')


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
