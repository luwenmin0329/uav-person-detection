# -*- coding: utf-8 -*-
"""
VisDrone -> 单类 Human YOLO 格式 转换脚本
VisDrone 标注格式: x, y, w, h, score, category, truncation, occlusion
category: 1=pedestrian, 2=people  (其余: 3=bicycle, 4=car, ...)
保留 1 和 2，合并为 class 0 (Human)
"""
import shutil
import zipfile
from pathlib import Path
from PIL import Image

RAW = Path('/root/projects/Drone/dataset_raw')
DST = Path('/root/projects/Drone/dataset')

KEEP_CATS = {1, 2}   # pedestrian, people

SPLITS = {
    'train': ('train.zip', 'VisDrone2019-DET-train'),
    'val':   ('val.zip',   'VisDrone2019-DET-val'),
    'test':  ('test.zip',  'VisDrone2019-DET-test-dev'),
}


def parse_annotation(txt_path, img_w, img_h):
    lines = []
    with open(txt_path, 'r') as f:
        for row in f:
            row = row.strip()
            if not row:
                continue
            p = row.split(',')
            if len(p) < 6:
                continue
            x, y, w, h = int(p[0]), int(p[1]), int(p[2]), int(p[3])
            score = int(p[4])
            cat = int(p[5])
            if cat not in KEEP_CATS:
                continue
            if score != 1:
                continue
            if w <= 0 or h <= 0:
                continue
            cx = (x + w / 2) / img_w
            cy = (y + h / 2) / img_h
            nw = w / img_w
            nh = h / img_h
            lines.append(f'0 {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}')
    return lines


def process_split(split, zip_name, inner_dir):
    print(f'\n=== {split} ===', flush=True)
    zip_path = RAW / zip_name
    if not zip_path.exists():
        print(f'  跳过：{zip_path} 不存在')
        return 0

    extract_dir = RAW / f'_x_{split}'
    extract_dir.mkdir(exist_ok=True)
    print(f'  解压 {zip_name} ...', flush=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(extract_dir)

    img_src = extract_dir / inner_dir / 'images'
    ann_src = extract_dir / inner_dir / 'annotations'

    img_dst = DST / 'images' / split
    lab_dst = DST / 'labels' / split
    img_dst.mkdir(parents=True, exist_ok=True)
    lab_dst.mkdir(parents=True, exist_ok=True)

    n_img = 0
    for img_path in sorted(img_src.glob('*.jpg')):
        ann_path = ann_src / (img_path.stem + '.txt')
        if not ann_path.exists():
            continue
        try:
            with Image.open(img_path) as im:
                w, h = im.size
        except Exception:
            continue

        lines = parse_annotation(ann_path, w, h)
        if not lines:
            continue

        shutil.copy2(img_path, img_dst / img_path.name)
        with open(lab_dst / (img_path.stem + '.txt'), 'w') as f:
            f.write('\n'.join(lines))
        n_img += 1
        if n_img % 500 == 0:
            print(f'  已处理 {n_img} 张...', flush=True)

    print(f'  完成: {n_img} 张', flush=True)
    shutil.rmtree(extract_dir, ignore_errors=True)
    return n_img


if __name__ == '__main__':
    # 清空旧输出
    for sub in ['images/train', 'images/val', 'images/test',
                'labels/train', 'labels/val', 'labels/test']:
        d = DST / sub
        if d.exists():
            shutil.rmtree(d)
            d.mkdir(parents=True)

    total = 0
    for split, (zip_name, inner) in SPLITS.items():
        total += process_split(split, zip_name, inner)
    print(f'\n全部完成，共 {total} 张图', flush=True)
