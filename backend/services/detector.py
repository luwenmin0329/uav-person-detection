# -*- coding: utf-8 -*-
"""YOLO 检测服务：全局单例加载模型，推理加锁避免并发抢占"""
import threading

from ultralytics import YOLO

from config import MODEL_PATH, CONF_THRES


class Detector:
    _model = None
    _lock = threading.Lock()

    @classmethod
    def get_model(cls):
        if cls._model is None:
            cls._model = YOLO(MODEL_PATH, task='detect')
        return cls._model

    @classmethod
    def detect(cls, img_bgr, conf: float = CONF_THRES):
        """
        对 BGR 图像推理
        返回: (boxes: list[dict], max_conf: float, annotated_img)
        """
        model = cls.get_model()
        with cls._lock:                      # 模型推理串行化
            results = model(img_bgr, conf=conf, verbose=False)

        result = results[0]
        boxes = []
        max_conf = 0.0

        for box in result.boxes:
            cls_name = result.names[int(box.cls)]
            conf = float(box.conf)
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            boxes.append({
                'cls': cls_name,
                'conf': round(conf, 3),
                'x1': round(x1, 1),
                'y1': round(y1, 1),
                'x2': round(x2, 1),
                'y2': round(y2, 1),
            })
            max_conf = max(max_conf, conf)

        annotated = result.plot()
        return boxes, round(max_conf, 3), annotated
