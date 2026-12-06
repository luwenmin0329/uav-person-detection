# -*- coding: utf-8 -*-
"""视频流接入：独立读流线程只保留最新帧，推理线程按帧率取最新帧检测。

避坑要点（见方案 10.2）：读流线程持续拉流但覆盖旧帧，推理线程不排队历史帧，
避免视频帧在后台无限积压导致延迟飙升、卡死。
"""
import time
import threading
import asyncio
import cv2

from config import STREAM_FPS, ALARM_COOLDOWN_SEC
from services.pipeline import detect_only, judge_alarm, process_frame
from ws.alarm_ws import alarm_manager


def _open_capture(source):
    """数字串按摄像头索引处理，其余按 RTSP 地址 / 本地视频文件"""
    if str(source).isdigit():
        return cv2.VideoCapture(int(source))
    return cv2.VideoCapture(source)


class StreamTask:
    """单路视频流任务：一个读流线程 + 一个推理线程"""

    def __init__(self, source, device_id, alarm_type, fps,
                 lng=None, lat=None, altitude=None, loop=None):
        self.source = source
        self.device_id = device_id
        self.alarm_type = alarm_type
        self.fps = fps or STREAM_FPS
        self.lng, self.lat, self.altitude = lng, lat, altitude
        self.loop = loop

        self._stop = threading.Event()
        self._frame_lock = threading.Lock()
        self._latest = None
        self._annotated = None
        self.cap = None

        self.frame_count = 0
        self.current_count = 0
        self.current_conf = 0.0
        self.last_alarm_ts = 0.0
        self.error = None
        self.started_at = time.strftime('%Y-%m-%d %H:%M:%S')

        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._worker = threading.Thread(target=self._work_loop, daemon=True)

    def start(self):
        self._reader.start()
        self._worker.start()

    def stop(self):
        self._stop.set()
        if self.cap is not None:
            self.cap.release()
        self._reader.join(timeout=2)
        self._worker.join(timeout=2)

    # ---- 读流线程：只保留最新一帧 ----
    def _read_loop(self):
        self.cap = _open_capture(self.source)
        while not self._stop.is_set():
            if not self.cap.isOpened():
                time.sleep(1)
                self.cap.release()
                self.cap = _open_capture(self.source)
                continue
            ok, frame = self.cap.read()
            if not ok:
                # 本地文件读完 / 流断开：等待重连或退出
                time.sleep(1)
                continue
            with self._frame_lock:
                self._latest = frame
        if self.cap is not None:
            self.cap.release()

    # ---- 推理线程：按帧率取最新帧检测 ----
    def _work_loop(self):
        interval = 1.0 / self.fps
        while not self._stop.is_set():
            with self._frame_lock:
                frame = self._latest.copy() if self._latest is not None else None
            if frame is None:
                time.sleep(interval)
                continue

            try:
                boxes, max_conf, annotated = detect_only(frame)
            except Exception as e:
                self.error = str(e)
                time.sleep(interval)
                continue

            count = len(boxes)
            self.frame_count += 1
            self.current_count = count
            self.current_conf = max_conf

            # 缓存最新标注帧，供网页端 MJPEG 预览
            with self._frame_lock:
                self._annotated = annotated

            # 命中告警且过了冷却期 → 存证入库并推送
            if judge_alarm(self.alarm_type, count, max_conf):
                now = time.time()
                if now - self.last_alarm_ts >= ALARM_COOLDOWN_SEC:
                    self.last_alarm_ts = now
                    result = process_frame(
                        frame, self.device_id, self.lng, self.lat,
                        self.altitude, self.alarm_type)
                    if result['push'] and self.loop is not None:
                        asyncio.run_coroutine_threadsafe(
                            alarm_manager.broadcast(result['push']), self.loop)

            time.sleep(interval)

    def get_preview_frame(self):
        """返回最新标注帧副本；尚无标注帧时回退原始帧；都没有则返回 None"""
        with self._frame_lock:
            if self._annotated is not None:
                return self._annotated.copy()
            if self._latest is not None:
                return self._latest.copy()
            return None

    def status(self):
        return {
            'device_id': self.device_id,
            'source': self.source,
            'alarm_type': self.alarm_type,
            'fps': self.fps,
            'running': not self._stop.is_set(),
            'frame_count': self.frame_count,
            'current_count': self.current_count,
            'current_conf': self.current_conf,
            'error': self.error,
            'started_at': self.started_at,
        }


class StreamManager:
    """管理多路视频流任务"""

    def __init__(self):
        self._tasks = {}
        self._lock = threading.Lock()
        self.loop = None

    def set_loop(self, loop):
        self.loop = loop

    def start(self, source, device_id, alarm_type, fps,
              lng=None, lat=None, altitude=None) -> StreamTask:
        # 同设备先停旧任务
        self.stop(device_id)
        task = StreamTask(source, device_id, alarm_type, fps,
                           lng, lat, altitude, self.loop)
        task.start()
        with self._lock:
            self._tasks[device_id] = task
        return task

    def stop(self, device_id):
        with self._lock:
            task = self._tasks.pop(device_id, None)
        if task is not None:
            task.stop()

    def stop_all(self):
        with self._lock:
            tasks = list(self._tasks.values())
            self._tasks.clear()
        for t in tasks:
            t.stop()

    def get_task(self, device_id):
        with self._lock:
            return self._tasks.get(device_id)

    def status(self):
        with self._lock:
            return [t.status() for t in self._tasks.values()]


stream_manager = StreamManager()
