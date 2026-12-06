# -*- coding: utf-8 -*-
"""设备管理：录入、查询、更新、心跳"""
import time
from fastapi import APIRouter, HTTPException

from database import db_cursor
from schemas import DeviceIn, DeviceUpdate
from routers.common import ok, fail

router = APIRouter(prefix='/api/devices', tags=['devices'])


@router.get('')
def list_devices():
    with db_cursor() as cur:
        cur.execute('SELECT * FROM devices ORDER BY device_id')
        rows = [dict(r) for r in cur.fetchall()]
    return ok(rows)


@router.post('')
def add_device(body: DeviceIn):
    with db_cursor() as cur:
        try:
            cur.execute('''
                INSERT INTO devices (device_id, location, lng, lat, threshold)
                VALUES (?, ?, ?, ?, ?)
            ''', (body.device_id, body.location, body.lng, body.lat, body.threshold))
        except Exception:
            raise HTTPException(status_code=409, detail='设备已存在')
    return ok(msg='设备已录入')


@router.put('/{device_id}')
def update_device(device_id: str, body: DeviceUpdate):
    fields, params = [], []
    for col in ('location', 'lng', 'lat', 'threshold', 'status'):
        val = getattr(body, col)
        if val is not None:
            fields.append(f'{col} = ?')
            params.append(val)
    if not fields:
        return fail('无更新字段')
    params.append(device_id)
    with db_cursor() as cur:
        cur.execute(f'UPDATE devices SET {", ".join(fields)} WHERE device_id=?', params)
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail='设备不存在')
    return ok(msg='设备已更新')


@router.post('/{device_id}/heartbeat')
def heartbeat(device_id: str):
    """设备上线心跳，更新在线状态与时间"""
    with db_cursor() as cur:
        cur.execute('''
            UPDATE devices SET status='online', last_heartbeat=?
            WHERE device_id=?
        ''', (time.strftime('%Y-%m-%d %H:%M:%S'), device_id))
    return ok(msg='心跳已记录')
