# -*- coding: utf-8 -*-
"""
无人机人员目标检测 - 快速复现版（V100）
目标：最短时间内跑通整个训练+评估流程
"""
import warnings
warnings.filterwarnings('ignore')

from ultralytics import YOLO


if __name__ == '__main__':
    # n 档最快，走流程足够
    model = YOLO('yolo26n.pt')

    model.train(
        data='./dataset/data.yaml',
        cache=False,
        imgsz=640,            # 快速版用 640，正经版才用 1280
        epochs=30,            # 30 轮够走流程
        batch=32,             # V100 32G @640 能开很大
        close_mosaic=5,
        workers=8,
        device='0',
        optimizer='SGD',
        lr0=0.01,
        patience=10,          # 10 轮没提升就停
        project='runs/train',
        name='quick',
        exist_ok=False,
    )

    # 训完自动在 runs/train/quick/weights/ 下生成 best.pt
