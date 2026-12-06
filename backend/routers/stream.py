# -*- coding: utf-8 -*-
"""视频流接入接口：启动 / 停止 / 状态查询 / 网页端 MJPEG 预览"""
import time
import cv2
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from schemas import StreamStart
from services.stream import stream_manager
from services.auth import verify_token
from routers.common import ok

router = APIRouter(prefix='/api/stream', tags=['stream'])
# 预览端点用 <img> 标签加载，带不了请求头，单独走 query token 校验，不挂 Header 鉴权依赖
preview_router = APIRouter(prefix='/api/stream', tags=['stream-preview'])


@router.post('/start')
def start_stream(body: StreamStart):
    if body.device_id in [t['device_id'] for t in stream_manager.status()]:
        raise HTTPException(status_code=409, detail='该设备流已在运行')
    task = stream_manager.start(
        source=body.source,
        device_id=body.device_id,
        alarm_type=body.alarm_type,
        fps=body.fps,
        lng=body.lng, lat=body.lat, altitude=body.altitude,
    )
    return ok(task.status(), msg='视频流已启动')


@router.post('/stop/{device_id}')
def stop_stream(device_id: str):
    stream_manager.stop(device_id)
    return ok(msg='视频流已停止')


@router.get('/status')
def stream_status():
    return ok(stream_manager.status())


def _mjpeg(task):
    """逐帧编码为 JPEG，按 multipart/x-mixed-replace 分片推送"""
    boundary = b'--frame'
    jpeg_params = [cv2.IMWRITE_JPEG_QUALITY, 70]
    interval = 1.0 / max(1, task.fps)
    while not task._stop.is_set():
        frame = task.get_preview_frame()
        if frame is None:
            time.sleep(0.1)
            continue
        ok, buf = cv2.imencode('.jpg', frame, jpeg_params)
        if not ok:
            time.sleep(interval)
            continue
        yield (boundary + b'\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(buf)).encode() + b'\r\n\r\n'
               + buf.tobytes() + b'\r\n')
        time.sleep(interval)


@preview_router.get('/preview/{device_id}')
def preview(device_id: str, token: str = Query(None)):
    if verify_token(token) is None:
        raise HTTPException(status_code=403, detail='未登录或登录已过期')
    task = stream_manager.get_task(device_id)
    if task is None:
        raise HTTPException(status_code=404, detail='视频流不存在或已停止')
    return StreamingResponse(
        _mjpeg(task),
        media_type='multipart/x-mixed-replace; boundary=frame',
    )
