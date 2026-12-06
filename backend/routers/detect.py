# -*- coding: utf-8 -*-
"""图片检测接口：上传图片 → 管道处理 → 返回结果"""
import cv2
import numpy as np
from fastapi import APIRouter, UploadFile, File, Form

from services.pipeline import process_frame
from ws.alarm_ws import alarm_manager
from routers.common import ok, fail

router = APIRouter(prefix='/api/detect', tags=['detect'])


@router.post('')
async def detect_image(
    image: UploadFile = File(...),
    device_id: str = Form('unknown'),
    lng: float = Form(None),
    lat: float = Form(None),
    altitude: float = Form(None),
    alarm_type: str = Form('search'),
):
    raw = await image.read()
    arr = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return fail('图片解析失败')

    result = process_frame(img, device_id, lng, lat, altitude, alarm_type)

    # 有告警则 WebSocket 推送
    if result['push']:
        await alarm_manager.broadcast(result['push'])

    return ok({k: v for k, v in result.items() if k != 'push'})
