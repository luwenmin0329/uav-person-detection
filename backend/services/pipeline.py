# -*- coding: utf-8 -*-
"""检测处理管道：推理 → 存截图 → 入库 → 告警判断与推送。图片接口与视频流共用。"""
import os
import time
import json
import cv2

from config import UPLOAD_DIR, ALARM_RULES, DEFAULT_RULE
from database import db_cursor
from services.detector import Detector
from ws.alarm_ws import alarm_manager


def _save_image(img_bgr, device_id: str) -> str:
    """保存标注后的截图，返回相对文件名"""
    ts = time.strftime('%Y%m%d_%H%M%S')
    fname = f'{device_id}_{ts}_{int(time.time() * 1000)}.jpg'
    cv2.imwrite(os.path.join(UPLOAD_DIR, fname), img_bgr)
    return fname


def detect_only(img_bgr, conf=None):
    """只推理不入库，返回 (boxes, max_conf, annotated_img)"""
    if conf is None:
        return Detector.detect(img_bgr)
    return Detector.detect(img_bgr, conf=conf)


def judge_alarm(alarm_type: str, count: int, max_conf: float) -> bool:
    """按场景规则判断是否触发告警"""
    rule = ALARM_RULES.get(alarm_type, DEFAULT_RULE)
    return count >= rule['min_count'] or max_conf >= rule['min_conf']


def process_frame(img_bgr, device_id: str, lng=None, lat=None,
                  altitude=None, alarm_type: str = 'search') -> dict:
    """完整处理一帧：推理、存证、入库、必要时生成告警并推送。"""
    if alarm_type not in ALARM_RULES:
        alarm_type = 'search'

    boxes, max_conf, annotated = detect_only(img_bgr)
    count = len(boxes)
    fname = _save_image(annotated, device_id)

    # 写入检测记录
    with db_cursor() as cur:
        cur.execute('''
            INSERT INTO detect_records
                (device_id, lng, lat, altitude, image_path, count, max_conf, boxes, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (device_id, lng, lat, altitude, fname, count, max_conf,
              json.dumps(boxes, ensure_ascii=False), 'normal'))
        record_id = cur.lastrowid

    # 告警判断
    is_alarm = judge_alarm(alarm_type, count, max_conf)
    alarm_id = None
    if is_alarm:
        with db_cursor() as cur:
            cur.execute('''
                INSERT INTO alarm_events
                    (device_id, lng, lat, altitude, alarm_type, count, image_path, boxes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (device_id, lng, lat, altitude, alarm_type, count, fname,
                  json.dumps(boxes, ensure_ascii=False)))
            alarm_id = cur.lastrowid

        with db_cursor() as cur:
            cur.execute('UPDATE detect_records SET status=? WHERE id=?',
                        ('alarm', record_id))

        await_push = {
            'type': 'alarm',
            'alarm_id': alarm_id,
            'device_id': device_id,
            'lng': lng,
            'lat': lat,
            'altitude': altitude,
            'alarm_type': alarm_type,
            'count': count,
            'max_conf': max_conf,
            'image': fname,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        }
        return {
            'record_id': record_id, 'alarm_id': alarm_id,
            'count': count, 'max_conf': max_conf,
            'boxes': boxes, 'image': fname, 'is_alarm': is_alarm,
            'push': await_push,
        }

    return {
        'record_id': record_id, 'alarm_id': None,
        'count': count, 'max_conf': max_conf,
        'boxes': boxes, 'image': fname, 'is_alarm': False, 'push': None,
    }
