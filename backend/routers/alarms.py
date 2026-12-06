# -*- coding: utf-8 -*-
"""告警事件查询与处置"""
import csv
import io
import json
import datetime
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from database import db_cursor
from schemas import AlarmHandle
from routers.common import ok

router = APIRouter(prefix='/api/alarms', tags=['alarms'])

TYPE_NAME = {'search': '应急搜救', 'intrusion': '低空安防', 'crowd': '人流监测'}


@router.get('/export')
def export_alarms(
    alarm_type: str = Query(None),
    status: str = Query(None),
    device_id: str = Query(None),
):
    """按当前筛选条件全量导出告警 CSV（UTF-8 BOM，Excel 可直接打开）。"""
    where, params = [], []
    if alarm_type:
        where.append('alarm_type = ?')
        params.append(alarm_type)
    if status:
        where.append('status = ?')
        params.append(status)
    if device_id:
        where.append('device_id = ?')
        params.append(device_id)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''

    with db_cursor() as cur:
        cur.execute(f'SELECT * FROM alarm_events {sql_where} ORDER BY alarm_id DESC', params)
        rows = [dict(r) for r in cur.fetchall()]

    buf = io.StringIO()
    buf.write('\ufeff')  # UTF-8 BOM，防止 Excel 打开中文乱码
    w = csv.writer(buf)
    w.writerow(['告警ID', '时间', '设备号', '场景', '人数', '最高置信', '状态', '处置人', '处置备注', '截图文件'])
    for r in rows:
        boxes = json.loads(r['boxes']) if r['boxes'] else []
        maxc = round(max((b.get('conf', 0) for b in boxes), default=0), 3)
        st = '已处置' if r['status'] == 'handled' else '待处置'
        w.writerow([
            r['alarm_id'], r['timestamp'], r['device_id'],
            TYPE_NAME.get(r['alarm_type'], r['alarm_type']),
            r['count'], maxc if maxc > 0 else '', st,
            r['handler'] or '', r['handle_note'] or '', r['image_path'] or ''
        ])

    fname = 'alarms_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv'
    return Response(
        content=buf.getvalue(),
        media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{fname}"'},
    )


@router.get('')
def list_alarms(
    alarm_type: str = Query(None),
    status: str = Query(None),
    device_id: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    where, params = [], []
    if alarm_type:
        where.append('alarm_type = ?')
        params.append(alarm_type)
    if status:
        where.append('status = ?')
        params.append(status)
    if device_id:
        where.append('device_id = ?')
        params.append(device_id)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''
    offset = (page - 1) * page_size

    with db_cursor() as cur:
        cur.execute(f'SELECT COUNT(*) AS n FROM alarm_events {sql_where}', params)
        total = cur.fetchone()['n']
        cur.execute(f'''
            SELECT * FROM alarm_events {sql_where}
            ORDER BY alarm_id DESC LIMIT ? OFFSET ?
        ''', params + [page_size, offset])
        rows = [dict(r) for r in cur.fetchall()]

    for r in rows:
        r['boxes'] = json.loads(r['boxes']) if r['boxes'] else []

    return ok({'total': total, 'page': page, 'list': rows})


@router.get('/{alarm_id}')
def alarm_detail(alarm_id: int):
    with db_cursor() as cur:
        cur.execute('SELECT * FROM alarm_events WHERE alarm_id = ?', (alarm_id,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail='告警不存在')
    data = dict(row)
    data['boxes'] = json.loads(data['boxes']) if data['boxes'] else []
    return ok(data)


@router.put('/{alarm_id}/handle')
def handle_alarm(alarm_id: int, body: AlarmHandle):
    with db_cursor() as cur:
        cur.execute('''
            UPDATE alarm_events SET status='handled', handler=?, handle_note=?
            WHERE alarm_id=?
        ''', (body.handler, body.handle_note, alarm_id))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail='告警不存在')
    return ok(msg='已标记处置')
