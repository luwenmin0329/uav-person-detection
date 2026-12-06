# 无人机人员目标检测系统

基于 YOLO26 的无人机航拍人员检测，包含训练、推理、PyQt 桌面界面。

## 目录结构

```
Drone/
├── dataset/                 # 数据集（下载后把图片按划分放进来）
│   ├── images/train|val|test/
│   ├── labels/train|val|test/
│   ├── classes.txt
│   └── data.yaml
├── inference/               # 推理脚本
│   ├── detect_image.py
│   ├── detect_video.py
│   └── detect_camera.py
├── pyqt_app/
│   └── main_app.py          # PyQt 桌面系统（本地跑）
├── weights/                 # 放训练好的 best.pt
├── output/                  # 输出
├── train.py                 # 训练脚本（云服务器跑）
├── requirements.txt
└── README.md
```

## 使用流程

### 1. 云服务器训练
```bash
pip install -r requirements.txt
python train.py
# 产出 runs/train/exp/weights/best.pt，下载放回本地 weights/
```

### 2. 本地推理
```bash
# 单图
python inference/detect_image.py
# 视频
python inference/detect_video.py
```

### 3. PyQt 系统
```bash
pip install pyqt5
python pyqt_app/main_app.py
# 默认账号 admin / 123456
```

## 数据集

下载后按上面目录结构放好。
