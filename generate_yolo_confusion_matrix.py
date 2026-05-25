# -*- coding: utf-8 -*-

import os

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")



"""
使用当前 YOLOv5 权重和测试集生成水果识别混淆矩阵。

运行位置：
D:\test\fruit_recognition_cnnsys

运行命令：
python generate_yolo_confusion_matrix.py

默认读取：
权重：FruitRecognition/FruitData/logs/exp-best/weights/best.pt
测试图片：FruitRecognition/FruitData/images1/test
测试标签：FruitRecognition/FruitData/labels/test

输出：
FruitRecognition/FruitData/logs/confusion_matrix/
"""

import argparse
import csv
import sys
import types
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import torch


# 必须和训练 data.yaml 的类别顺序一致
CLASS_NAMES_CN = [
    "苹果",
    "香蕉",
    "火龙果",
    "番石榴",
    "柑橙",
    "梨",
    "菠萝",
    "释迦果",
]

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def yolo_import_context(yolo_dir: Path):
    """
    处理 Flask 项目的 models/utils 与 YOLOv5 的 models/utils 重名问题。
    """
    yolo_dir = yolo_dir.resolve()

    if str(yolo_dir) in sys.path:
        sys.path.remove(str(yolo_dir))
    sys.path.insert(0, str(yolo_dir))

    saved_modules = {}

    for name in list(sys.modules.keys()):
        if (
            name == "models"
            or name.startswith("models.")
            or name == "utils"
            or name.startswith("utils.")
        ):
            saved_modules[name] = sys.modules.pop(name)

    yolo_models_pkg = types.ModuleType("models")
    yolo_models_pkg.__path__ = [str(yolo_dir / "models")]
    yolo_models_pkg.__package__ = "models"
    sys.modules["models"] = yolo_models_pkg

    yolo_utils_pkg = types.ModuleType("utils")
    yolo_utils_pkg.__path__ = [str(yolo_dir / "utils")]
    yolo_utils_pkg.__package__ = "utils"
    sys.modules["utils"] = yolo_utils_pkg

    return saved_modules


def restore_import_context(saved_modules):
    for name in list(sys.modules.keys()):
        if (
            name == "models"
            or name.startswith("models.")
            or name == "utils"
            or name.startswith("utils.")
        ):
            sys.modules.pop(name)

    sys.modules.update(saved_modules)


def import_yolov5_modules(yolo_dir: Path):
    saved = yolo_import_context(yolo_dir)

    try:
        from models.experimental import attempt_load

        try:
            from utils.datasets import letterbox
        except ImportError:
            from utils.augmentations import letterbox

        from utils.general import non_max_suppression

        try:
            from utils.general import scale_coords
        except ImportError:
            from utils.general import scale_boxes as scale_coords

        return attempt_load, letterbox, non_max_suppression, scale_coords

    finally:
        restore_import_context(saved)


def load_model(weights_path: Path, yolo_dir: Path, device: torch.device):
    saved = yolo_import_context(yolo_dir)

    try:
        from models.experimental import attempt_load

        model = attempt_load(str(weights_path), map_location=device)
        model.eval()
        return model

    finally:
        restore_import_context(saved)


def resolve_default_paths(project_root: Path):
    yolo_dir = project_root / "FruitRecognition"
    data_dir = yolo_dir / "FruitData"

    weights = data_dir / "logs" / "exp-best" / "weights" / "best.pt"

    # 你的项目中实际测试图片在 images1/test
    image_candidates = [
        data_dir / "images1" / "test",
        data_dir / "images" / "test",
        data_dir / "test" / "images",
    ]

    label_candidates = [
        data_dir / "labels" / "test",
        data_dir / "test" / "labels",
    ]

    images = next((p for p in image_candidates if p.exists()), image_candidates[0])
    labels = next((p for p in label_candidates if p.exists()), label_candidates[0])
    out_dir = data_dir / "logs" / "confusion_matrix"

    return yolo_dir, weights, images, labels, out_dir


def xywhn_to_xyxy(label_line, img_w, img_h):
    """
    YOLO标签格式：
    class_id center_x center_y width height
    全部为归一化坐标。
    """
    parts = label_line.strip().split()

    if len(parts) < 5:
        return None

    cls = int(float(parts[0]))
    x, y, w, h = map(float, parts[1:5])

    x1 = (x - w / 2.0) * img_w
    y1 = (y - h / 2.0) * img_h
    x2 = (x + w / 2.0) * img_w
    y2 = (y + h / 2.0) * img_h

    return [cls, x1, y1, x2, y2]


def read_labels(label_path: Path, img_w: int, img_h: int, nc: int):
    gt = []

    if not label_path.exists():
        return gt

    lines = label_path.read_text(encoding="utf-8", errors="ignore").splitlines()

    for line in lines:
        if not line.strip():
            continue

        item = xywhn_to_xyxy(line, img_w, img_h)

        if item is None:
            continue

        if 0 <= item[0] < nc:
            gt.append(item)

    return gt


def box_iou(box1, box2):
    x11, y11, x12, y12 = box1
    x21, y21, x22, y22 = box2

    inter_x1 = max(x11, x21)
    inter_y1 = max(y11, y21)
    inter_x2 = min(x12, x22)
    inter_y2 = min(y12, y22)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter = inter_w * inter_h

    area1 = max(0.0, x12 - x11) * max(0.0, y12 - y11)
    area2 = max(0.0, x22 - x21) * max(0.0, y22 - y21)

    union = area1 + area2 - inter

    return inter / union if union > 0 else 0.0


def predict_one(
    img0,
    model,
    device,
    letterbox,
    non_max_suppression,
    scale_coords,
    img_size,
    conf_thres,
    iou_thres,
    stride,
):
    try:
        img = letterbox(img0, new_shape=(img_size, img_size), stride=stride)[0]
    except TypeError:
        img = letterbox(img0, new_shape=(img_size, img_size))[0]

    img = img[:, :, ::-1].transpose(2, 0, 1)
    img = np.ascontiguousarray(img)

    img_tensor = torch.from_numpy(img).to(device).float() / 255.0

    if img_tensor.ndimension() == 3:
        img_tensor = img_tensor.unsqueeze(0)

    with torch.no_grad():
        pred = model(img_tensor)[0]
        pred = non_max_suppression(pred, conf_thres, iou_thres)

    results = []

    for det in pred:
        if det is None or len(det) == 0:
            continue

        det[:, :4] = scale_coords(
            img_tensor.shape[2:],
            det[:, :4],
            img0.shape,
        ).round()

        for *xyxy, conf, cls in det:
            x1, y1, x2, y2 = [float(v.item()) for v in xyxy]

            results.append([
                int(cls.item()),
                float(conf.item()),
                x1,
                y1,
                x2,
                y2,
            ])

    results.sort(key=lambda x: x[1], reverse=True)

    return results


def update_confusion(gt_boxes, pred_boxes, cm8, cm_bg, iou_match_thres):
    """
    cm8:
        只统计成功匹配的真实框和预测框，形状为 8 x 8。

    cm_bg:
        统计漏检和误检，形状为 9 x 9。
        最后一类为“背景/漏检”。
    """
    nc = cm8.shape[0]
    bg = nc

    matched_gt = set()

    for pred in pred_boxes:
        pred_cls = pred[0]
        pred_box = pred[2:6]

        best_iou = 0.0
        best_gt_idx = -1

        for i, gt in enumerate(gt_boxes):
            if i in matched_gt:
                continue

            iou = box_iou(pred_box, gt[1:5])

            if iou > best_iou:
                best_iou = iou
                best_gt_idx = i

        if best_gt_idx >= 0 and best_iou >= iou_match_thres:
            true_cls = gt_boxes[best_gt_idx][0]
            matched_gt.add(best_gt_idx)

            cm8[true_cls, pred_cls] += 1
            cm_bg[true_cls, pred_cls] += 1

        else:
            # 没有匹配到真实目标，属于误检
            cm_bg[bg, pred_cls] += 1

    for i, gt in enumerate(gt_boxes):
        if i not in matched_gt:
            true_cls = gt[0]

            # 真实目标没有被检测出来，属于漏检
            cm_bg[true_cls, bg] += 1


def save_csv(path: Path, matrix: np.ndarray, row_names, col_names):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["真实\\预测"] + list(col_names))

        for name, row in zip(row_names, matrix):
            values = []

            for x in row:
                x = float(x)

                if x.is_integer():
                    values.append(int(x))
                else:
                    values.append(round(x, 4))

            writer.writerow([name] + values)


def plot_matrix(matrix, labels, title, out_path: Path, normalize=False):
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False

    mat = matrix.astype(float)

    if normalize:
        row_sum = mat.sum(axis=1, keepdims=True)
        mat = np.divide(
            mat,
            row_sum,
            out=np.zeros_like(mat),
            where=row_sum != 0,
        )

    fig_w = max(8, len(labels) * 0.9)
    fig_h = max(6, len(labels) * 0.75)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    im = ax.imshow(mat, interpolation="nearest")

    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set(
        xticks=np.arange(len(labels)),
        yticks=np.arange(len(labels)),
        xticklabels=labels,
        yticklabels=labels,
        ylabel="真实类别",
        xlabel="预测类别",
        title=title,
    )

    plt.setp(
        ax.get_xticklabels(),
        rotation=45,
        ha="right",
        rotation_mode="anchor",
    )

    max_val = mat.max() if mat.size else 0
    threshold = max_val / 2.0 if max_val > 0 else 0

    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            if normalize:
                text = f"{mat[i, j]:.2f}"
            else:
                text = str(int(matrix[i, j]))

            ax.text(
                j,
                i,
                text,
                ha="center",
                va="center",
                color="white" if mat[i, j] > threshold else "black",
                fontsize=8,
            )

    fig.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def main():
    project_root = Path(__file__).resolve().parent

    default_yolo_dir, default_weights, default_images, default_labels, default_out = resolve_default_paths(project_root)

    parser = argparse.ArgumentParser(description="Generate YOLOv5 fruit confusion matrix.")

    parser.add_argument("--yolo-dir", type=Path, default=default_yolo_dir)
    parser.add_argument("--weights", type=Path, default=default_weights)
    parser.add_argument("--images", type=Path, default=default_images)
    parser.add_argument("--labels", type=Path, default=default_labels)
    parser.add_argument("--out", type=Path, default=default_out)

    parser.add_argument("--img-size", type=int, default=640)
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--nms-iou", type=float, default=0.45)
    parser.add_argument("--match-iou", type=float, default=0.50)

    # 调试用：只跑前 N 张图。0 表示全部测试集。
    parser.add_argument("--limit", type=int, default=0)

    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)

    if not args.weights.exists():
        raise FileNotFoundError(f"权重文件不存在：{args.weights}")

    if not args.images.exists():
        raise FileNotFoundError(f"测试图片目录不存在：{args.images}")

    if not args.labels.exists():
        raise FileNotFoundError(f"测试标签目录不存在：{args.labels}")

    nc = len(CLASS_NAMES_CN)

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

    _, letterbox, non_max_suppression, scale_coords = import_yolov5_modules(args.yolo_dir)
    model = load_model(args.weights, args.yolo_dir, device)

    try:
        stride = int(model.stride.max())
    except Exception:
        stride = 32

    image_paths = sorted([
        p for p in args.images.rglob("*")
        if p.suffix.lower() in IMAGE_EXTS
    ])

    if args.limit and args.limit > 0:
        image_paths = image_paths[:args.limit]

    cm8 = np.zeros((nc, nc), dtype=np.int64)
    cm_bg = np.zeros((nc + 1, nc + 1), dtype=np.int64)

    total_gt = 0
    total_pred = 0
    used_images = 0
    no_label_images = []

    for idx, img_path in enumerate(image_paths, start=1):
        img0 = cv2.imread(str(img_path))

        if img0 is None:
            print(f"[跳过] 图片读取失败：{img_path}")
            continue

        h, w = img0.shape[:2]

        label_path = args.labels / f"{img_path.stem}.txt"

        if not label_path.exists():
            no_label_images.append(str(img_path))

        gt_boxes = read_labels(label_path, w, h, nc)

        pred_boxes = predict_one(
            img0=img0,
            model=model,
            device=device,
            letterbox=letterbox,
            non_max_suppression=non_max_suppression,
            scale_coords=scale_coords,
            img_size=args.img_size,
            conf_thres=args.conf,
            iou_thres=args.nms_iou,
            stride=stride,
        )

        pred_boxes = [p for p in pred_boxes if 0 <= p[0] < nc]

        update_confusion(
            gt_boxes=gt_boxes,
            pred_boxes=pred_boxes,
            cm8=cm8,
            cm_bg=cm_bg,
            iou_match_thres=args.match_iou,
        )

        total_gt += len(gt_boxes)
        total_pred += len(pred_boxes)
        used_images += 1

        if idx % 25 == 0 or idx == len(image_paths):
            print(f"已处理 {idx}/{len(image_paths)} 张图片")

    labels8 = CLASS_NAMES_CN
    labels_bg = CLASS_NAMES_CN + ["背景/漏检"]

    save_csv(
        args.out / "confusion_matrix_8class_counts.csv",
        cm8,
        labels8,
        labels8,
    )

    save_csv(
        args.out / "confusion_matrix_with_background_counts.csv",
        cm_bg,
        labels_bg,
        labels_bg,
    )

    row_sum = cm8.sum(axis=1, keepdims=True)

    cm8_norm = np.divide(
        cm8.astype(float),
        row_sum,
        out=np.zeros_like(cm8, dtype=float),
        where=row_sum != 0,
    )

    save_csv(
        args.out / "confusion_matrix_8class_normalized.csv",
        cm8_norm,
        labels8,
        labels8,
    )

    plot_matrix(
        cm8,
        labels8,
        "水果识别混淆矩阵（8类，匹配目标）",
        args.out / "confusion_matrix_8class_counts.png",
        normalize=False,
    )

    plot_matrix(
        cm8,
        labels8,
        "水果识别混淆矩阵（8类，按真实类别归一化）",
        args.out / "confusion_matrix_8class_normalized.png",
        normalize=True,
    )

    plot_matrix(
        cm_bg,
        labels_bg,
        "水果识别混淆矩阵（含漏检/误检）",
        args.out / "confusion_matrix_with_background_counts.png",
        normalize=False,
    )

    correct = int(np.trace(cm8))
    matched = int(cm8.sum())

    match_acc = correct / matched if matched else 0.0
    recall_like = correct / total_gt if total_gt else 0.0

    summary = [
        "YOLOv5水果识别混淆矩阵生成完成",
        f"权重文件：{args.weights}",
        f"测试图片目录：{args.images}",
        f"测试标签目录：{args.labels}",
        f"输出目录：{args.out}",
        f"测试图片数量：{used_images}",
        f"真实目标数量：{total_gt}",
        f"预测目标数量：{total_pred}",
        f"成功匹配目标数量：{matched}",
        f"匹配目标分类正确数：{correct}",
        f"匹配目标分类准确率：{match_acc:.4f}",
        f"按真实目标计算的正确检测比例：{recall_like:.4f}",
        f"置信度阈值：{args.conf}",
        f"NMS IoU阈值：{args.nms_iou}",
        f"匹配IoU阈值：{args.match_iou}",
    ]

    if no_label_images:
        summary.append(f"无标签图片数量：{len(no_label_images)}")

    (args.out / "summary.txt").write_text("\n".join(summary), encoding="utf-8")

    print()
    print("\n".join(summary))


if __name__ == "__main__":
    main()