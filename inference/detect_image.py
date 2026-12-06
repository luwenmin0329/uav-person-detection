# -*- coding: utf-8 -*-
"""单张图片检测"""
from ultralytics import YOLO
import cv2

# ===== 配置 =====
MODEL_PATH = './weights/best.pt'   # 训练好的权重
IMG_PATH = './test.jpg'            # 待检测图片
CONF_THRES = 0.35                  # 置信度阈值

if __name__ == '__main__':
    model = YOLO(MODEL_PATH, task='detect')
    results = model(IMG_PATH, conf=CONF_THRES)

    # 打印检测结果
    for r in results:
        for box in r.boxes:
            cls = r.names[int(box.cls)]
            conf = float(box.conf)
            xyxy = box.xyxy[0].tolist()
            print(f'类别={cls}  置信度={conf:.3f}  框={[round(x,1) for x in xyxy]}')

    # 画框显示
    res = results[0].plot()
    cv2.imshow('YOLO Detection', res)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
