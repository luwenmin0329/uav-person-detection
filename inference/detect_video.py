# -*- coding: utf-8 -*-
"""本地视频检测"""
import cv2
from ultralytics import YOLO

# ===== 配置 =====
MODEL_PATH = './weights/best.pt'
VIDEO_PATH = './test.mp4'     # 视频路径，填 0 则调用摄像头
CONF_THRES = 0.35

if __name__ == '__main__':
    model = YOLO(MODEL_PATH)
    cap = cv2.VideoCapture(VIDEO_PATH)

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        results = model(frame, conf=CONF_THRES)
        annotated = results[0].plot()
        annotated = cv2.resize(annotated, fx=0.5, fy=0.5, dsize=None,
                               interpolation=cv2.INTER_LINEAR)

        cv2.imshow('YOLO Video', annotated)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
