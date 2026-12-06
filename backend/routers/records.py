# -*- coding: utf-8 -*-
"""历史检测记录查询"""
import csv
import io
import json
import datetime
from fastapi import APIRouter, Query
from fastapi.responses import Response

from database import db_cursor
from routers.common import ok

router = APIRouter(prefix='/api/records', tags=['records'])


@router.get('/export')
def export_records(
    device_id: str = Query(None),
    status: str = Query(None),
):
    """按当前筛选条件全量导出检测记录 CSV（UTF-8 BOM）。"""
    where, params = [], []
    if device_id:
        where.append('device_id = ?')
        params.append(device_id)
    if status:
        where.append('status = ?')
        params.append(status)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''

    with db_cursor() as cur:
        cur.execute(f'SELECT * FROM detect_records {sql_where} ORDER BY id DESC', params)
        rows = [dict(r) for r in cur.fetchall()]

    buf = io.StringIO()
    buf.write('\ufeff')
    w = csv.writer(buf)
    w.writerow(['记录ID', '时间', '设备号', '经度', '纬度', '高度', '人数', '最高置信', '状态', '截图文件'])
    for r in rows:
        st = '告警' if r['status'] == 'alarm' else '正常'
        w.writerow([
            r['id'], r['timestamp'], r['device_id'],
            r['lng'] if r['lng'] is not None else '',
            r['lat'] if r['lat'] is not None else '',
            r['altitude'] if r['altitude'] is not None else '',
            r['count'],
            r['max_conf'] if r['max_conf'] is not None else '',
            st, r['image_path'] or ''
        ])

    fname = 'records_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.csv'
    return Response(
        content=buf.getvalue(),
        media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename="{fname}"'},
    )


@router.get('')
def list_records(
    device_id: str = Query(None),
    status: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    where, params = [], []
    if device_id:
        where.append('device_id = ?')
        params.append(device_id)
    if status:
        where.append('status = ?')
        params.append(status)
    sql_where = ('WHERE ' + ' AND '.join(where)) if where else ''

    offset = (page - 1) * page_size

    with db_cursor() as cur:
        cur.execute(f'SELECT COUNT(*) AS n FROM detect_records {sql_where}', params)
        total = cur.fetchone()['n']

        cur.execute(f'''
            SELECT * FROM detect_records {sql_where}
            ORDER BY id DESC LIMIT ? OFFSET ?
        ''', params + [page_size, offset])
        rows = [dict(r) for r in cur.fetchall()]

    for r in rows:
        r['boxes'] = json.loads(r['boxes']) if r['boxes'] else []

    return ok({'total': total, 'page': page, 'list': rows})
