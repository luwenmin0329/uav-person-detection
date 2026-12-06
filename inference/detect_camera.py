# -*- coding: utf-8 -*-
"""摄像头实时检测"""
import cv2
from ultralytics import YOLO

MODEL_PATH = './weights/best.pt'
CONF_THRES = 0.35

if __name__ == '__main__':
    model = YOLO(MODEL_PATH)

    # 自动找一个可用摄像头
    cap = None
    for cam_id in range(10):
        c = cv2.VideoCapture(cam_id)
        if c.isOpened():
            cap = c
            print(f'已打开摄像头 ID={cam_id}')
            break
        c.release()

    if cap is None:
        print('没找到可用摄像头')
        exit()

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        results = model(frame, conf=CONF_THRES)
        annotated = results[0].plot()
        cv2.imshow('YOLO Camera', annotated)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
