# -*- coding: utf-8 -*-
"""
无人机人员检测 PyQt 系统
本地运行：python main_app.py
需要：weights/best.pt
"""
import os
import csv
import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLineEdit, QPushButton, QLabel,
    QVBoxLayout, QHBoxLayout, QFileDialog, QTableWidget, QTableWidgetItem,
    QMessageBox, QGroupBox, QStatusBar
)
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from ultralytics import YOLO

MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'weights', 'best.pt')
CONF_THRES = 0.35
USER = 'admin'
PASSWORD = '123456'


# ============ 后台检测线程，避免界面卡死 ============
class DetectThread(QThread):
    frame_ready = pyqtSignal(QImage, list)   # (画面, 检测行)
    finished_all = pyqtSignal()

    def __init__(self, source):
        super().__init__()
        self.source = source      # 图片路径 / 视频路径 / 数字(摄像头)
        self.running = True
        self.model = YOLO(MODEL_PATH, task='detect')

    def run(self):
        if isinstance(self.source, str) and self.source.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
            self._detect_image(self.source)
        else:
            self._detect_stream(self.source)
        self.finished_all.emit()

    def _detect_image(self, path):
        img = cv2.imread(path)
        if img is None:
            return
        results = self.model(img, conf=CONF_THRES)
        rows = self._collect_rows(results[0])
        out = results[0].plot()
        self._emit_frame(out, rows)

    def _detect_stream(self, source):
        cap = cv2.VideoCapture(source)
        while self.running and cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break
            results = self.model(frame, conf=CONF_THRES)
            rows = self._collect_rows(results[0])
            out = results[0].plot()
            self._emit_frame(out, rows)
        cap.release()

    def _collect_rows(self, result):
        rows = []
        for i, box in enumerate(result.boxes):
            cls = result.names[int(box.cls)]
            conf = float(box.conf)
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            rows.append([i + 1, cls, f'{conf:.3f}',
                         f'{x1:.0f}', f'{y1:.0f}', f'{x2:.0f}', f'{y2:.0f}'])
        return rows

    def _emit_frame(self, cv_img, rows):
        h, w, ch = cv_img.shape
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        self.frame_ready.emit(qimg, rows)

    def stop(self):
        self.running = False


# ============ 登录窗口 ============
class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('无人机人员检测系统 - 登录')
        self.setFixedSize(320, 200)
        self._build()

    def _build(self):
        layout = QVBoxLayout()
        title = QLabel('无人机人员目标检测系统')
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet('font-size:16px; font-weight:bold; margin:10px;')

        self.user_edit = QLineEdit()
        self.user_edit.setPlaceholderText('用户名')
        self.pwd_edit = QLineEdit()
        self.pwd_edit.setPlaceholderText('密码')
        self.pwd_edit.setEchoMode(QLineEdit.Password)

        btn = QPushButton('登 录')
        btn.clicked.connect(self._check)

        layout.addWidget(title)
        layout.addWidget(self.user_edit)
        layout.addWidget(self.pwd_edit)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _check(self):
        if self.user_edit.text() == USER and self.pwd_edit.text() == PASSWORD:
            self.main = MainWindow()
            self.main.show()
            self.close()
        else:
            QMessageBox.warning(self, '错误', '用户名或密码错误')


# ============ 主窗口 ============
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('无人机人员目标检测系统')
        self.resize(1100, 720)
        self.thread = None
        self.csv_rows = []
        self._build()

    def _build(self):
        central = QWidget()
        root = QHBoxLayout()

        # 左侧：按钮区
        left = QVBoxLayout()
        gbtn = QGroupBox('输入源')
        glay = QVBoxLayout()
        self.btn_img = QPushButton('选择图片')
        self.btn_video = QPushButton('选择视频')
        self.btn_cam = QPushButton('开启摄像头')
        self.btn_stop = QPushButton('停止')
        self.btn_export = QPushButton('导出 CSV')
        for b in (self.btn_img, self.btn_video, self.btn_cam, self.btn_stop, self.btn_export):
            glay.addWidget(b)
        gbtn.setLayout(glay)
        left.addWidget(gbtn)
        left.addStretch()

        self.btn_img.clicked.connect(self._open_image)
        self.btn_video.clicked.connect(self._open_video)
        self.btn_cam.clicked.connect(self._open_camera)
        self.btn_stop.clicked.connect(self._stop)
        self.btn_export.clicked.connect(self._export_csv)

        # 右侧：画面 + 表格
        right = QVBoxLayout()
        self.label = QLabel('检测画面')
        self.label.setFixedSize(640, 480)
        self.label.setStyleSheet('background:#222; color:#888;')
        self.label.setAlignment(Qt.AlignCenter)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(['序号', '类别', '置信度', 'x1', 'y1', 'x2', 'y2'])

        right.addWidget(self.label)
        right.addWidget(self.table)

        root.addLayout(left, 1)
        root.addLayout(right, 4)
        central.setLayout(root)
        self.setCentralWidget(central)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage('就绪')

    # ------- 按钮槽函数 -------
    def _open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择图片', '', '图片 (*.jpg *.jpeg *.png *.bmp)')
        if path:
            self._start(path)

    def _open_video(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择视频', '', '视频 (*.mp4 *.avi *.mov)')
        if path:
            self._start(path)

    def _open_camera(self):
        self._start(0)

    def _start(self, source):
        self._stop()
        self.csv_rows = []
        self.table.setRowCount(0)
        self.thread = DetectThread(source)
        self.thread.frame_ready.connect(self._on_frame)
        self.thread.finished_all.connect(lambda: self.statusBar().showMessage('检测结束'))
        self.thread.start()
        self.statusBar().showMessage('检测中...')

    def _stop(self):
        if self.thread and self.thread.isRunning():
            self.thread.stop()
            self.thread.wait(2000)

    def _on_frame(self, qimg, rows):
        # 显示画面
        scaled = qimg.scaled(self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.label.setPixmap(QPixmap.fromImage(scaled))
        # 更新表格（视频只显示最后一帧结果，同时累积到 csv）
        self.table.setRowCount(0)
        for r in rows:
            self.table.insertRow(self.table.rowCount())
            for c, v in enumerate(r):
                self.table.setItem(self.table.rowCount() - 1, c, QTableWidgetItem(str(v)))
        self.csv_rows.extend(rows)

    def _export_csv(self):
        if not self.csv_rows:
            QMessageBox.information(self, '提示', '还没有检测记录')
            return
        path, _ = QFileDialog.getSaveFileName(self, '导出', 'detect_result.csv', 'CSV (*.csv)')
        if path:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.writer(f)
                w.writerow(['序号', '类别', '置信度', 'x1', 'y1', 'x2', 'y2'])
                w.writerows(self.csv_rows)
            QMessageBox.information(self, '完成', f'已导出到 {path}')

    def closeEvent(self, e):
        self._stop()
        super().closeEvent(e)


if __name__ == '__main__':
    import sys
    app = QApplication(sys.argv)
    win = LoginWindow()
    win.show()
    sys.exit(app.exec_())
