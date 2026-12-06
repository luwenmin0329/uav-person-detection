# -*- coding: utf-8 -*-
"""截图过期清理：删除超期图片文件，并清空库表中对应的死链路径"""
import os
import time
import threading

from config import UPLOAD_DIR, IMAGE_RETENTION_DAYS, CLEANUP_INTERVAL_HOURS
from database import db_cursor


def cleanup_expired_images() -> int:
    """删除超过保留天数的截图；库表记录保留，仅把 image_path 置空。返回删除文件数"""
    cutoff = time.time() - IMAGE_RETENTION_DAYS * 86400
    removed = 0

    if not os.path.isdir(UPLOAD_DIR):
        return 0

    for fname in os.listdir(UPLOAD_DIR):
        fpath = os.path.join(UPLOAD_DIR, fname)
        if not os.path.isfile(fpath):
            continue
        if os.path.getmtime(fpath) < cutoff:
            try:
                os.remove(fpath)
                removed += 1
                # 同步清空两张表里指向该文件的路径（记录本身保留）
                with db_cursor() as cur:
                    cur.execute('UPDATE detect_records SET image_path=NULL WHERE image_path=?', (fname,))
                    cur.execute('UPDATE alarm_events SET image_path=NULL WHERE image_path=?', (fname,))
            except OSError:
                pass

    return removed


def _scheduler_loop():
    """后台线程：按周期扫描清理"""
    while True:
        try:
            cleanup_expired_images()
        except Exception:
            pass
        time.sleep(CLEANUP_INTERVAL_HOURS * 3600)


def start_cleanup_scheduler():
    """启动后台清理线程（守护线程，随主进程退出）"""
    thread = threading.Thread(target=_scheduler_loop, daemon=True)
    thread.start()
