# -*- coding: utf-8 -*-
"""
YOLOv5 fruit detection wrapper.

返回格式：
{
    "result_class": "苹果",
    "confidence": 0.96,
    "detections": [
        {
            "class_name": "苹果",
            "confidence": 0.96,
            "bbox": [x1, y1, x2, y2]
        }
    ],
    "annotated_image_path": "recognition/annotated_xxx.jpg"
}
"""

import os
import sys
import uuid
from pathlib import Path
import types
import cv2
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont


BASE_DIR = Path(__file__).resolve().parent.parent
YOLO_DIR = BASE_DIR / "FruitRecognition"
WEIGHTS_PATH = YOLO_DIR / "FruitData" / "logs" / "exp-best" / "weights" / "best.pt"

# 固定模型类别，不要从 Fruit 商品表读取
CLASS_NAMES = ["苹果", "香蕉", "火龙果", "番石榴", "柑橙", "梨", "菠萝", "释迦果"]

_model = None
_device = None
_stride = 32


def _enter_yolo_context():
    """
    进入 YOLOv5 导入环境。

    关键原因：
    1. Flask 项目根目录有 models、utils 包；
    2. FruitRecognition 目录下也有 models、utils 包；
    3. FruitRecognition/utils/__init__.py 可能触发 PyQt5；
    4. 所以这里手动创建假的 models、utils 包，绕开 __init__.py。
    """
    if str(YOLO_DIR) in sys.path:
        sys.path.remove(str(YOLO_DIR))
    sys.path.insert(0, str(YOLO_DIR))

    saved_modules = {}

    for name in list(sys.modules.keys()):
        if (
            name == "models"
            or name.startswith("models.")
            or name == "utils"
            or name.startswith("utils.")
        ):
            saved_modules[name] = sys.modules.pop(name)

    # 手动创建 YOLOv5 的 models 包，避免和 Flask 项目的 models 冲突
    yolo_models_pkg = types.ModuleType("models")
    yolo_models_pkg.__path__ = [str(YOLO_DIR / "models")]
    yolo_models_pkg.__package__ = "models"
    sys.modules["models"] = yolo_models_pkg

    # 手动创建 YOLOv5 的 utils 包，重点是绕过 FruitRecognition/utils/__init__.py
    yolo_utils_pkg = types.ModuleType("utils")
    yolo_utils_pkg.__path__ = [str(YOLO_DIR / "utils")]
    yolo_utils_pkg.__package__ = "utils"
    sys.modules["utils"] = yolo_utils_pkg

    return saved_modules


def _exit_yolo_context(saved_modules):
    """
    退出 YOLOv5 导入环境，恢复 Flask 项目的 models、utils 包。
    """
    for name in list(sys.modules.keys()):
        if (
            name == "models"
            or name.startswith("models.")
            or name == "utils"
            or name.startswith("utils.")
        ):
            sys.modules.pop(name)

    sys.modules.update(saved_modules)


def _import_yolov5_modules():
    """
    导入 YOLOv5 推理需要的函数。
    不执行 FruitRecognition/utils/__init__.py，避免 PyQt5 依赖。
    """
    saved_modules = _enter_yolo_context()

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
        _exit_yolo_context(saved_modules)



def load_yolo_model():
    global _model, _device, _stride

    if _model is not None:
        return _model

    if not WEIGHTS_PATH.exists():
        raise FileNotFoundError(f"YOLOv5权重文件不存在：{WEIGHTS_PATH}")

    saved_modules = _enter_yolo_context()

    try:
        from models.experimental import attempt_load

        _device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
        _model = attempt_load(str(WEIGHTS_PATH), map_location=_device)
        _model.eval()

        try:
            _stride = int(_model.stride.max())
        except Exception:
            _stride = 32

        # 检查当前权重类别数
        try:
            model_nc = int(getattr(_model.model[-1], "nc", 0))
        except Exception:
            model_nc = 0

        print("当前加载的YOLO权重：", WEIGHTS_PATH)
        print("当前模型类别数：", model_nc)
        print("当前模型names：", getattr(_model, "names", None))

        if model_nc != 8:
            raise RuntimeError(
                f"当前权重类别数为 {model_nc}，不是论文所需的8类水果模型。"
                f"请检查 WEIGHTS_PATH 是否指向 FruitData/logs/exp-best/weights/best.pt 或 fruit-best1.pt。"
            )

        # 8类水果模型强制使用中文类别名
        _model.names = CLASS_NAMES

        return _model

    finally:
        _exit_yolo_context(saved_modules)



def _get_class_name(cls_id):
    cls_id = int(cls_id)

    if 0 <= cls_id < len(CLASS_NAMES):
        return CLASS_NAMES[cls_id]

    return f"未知类别{cls_id}"


def _get_chinese_font(size=22):
    """
    获取可用于绘制中文的字体。
    Windows 优先使用微软雅黑 / 黑体。
    """
    font_candidates = [
        r"C:\Windows\Fonts\msyh.ttc",      # 微软雅黑
        r"C:\Windows\Fonts\msyhbd.ttc",    # 微软雅黑加粗
        r"C:\Windows\Fonts\simhei.ttf",    # 黑体
        r"C:\Windows\Fonts\simsun.ttc",    # 宋体
    ]

    for font_path in font_candidates:
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception:
            continue

    # 实在找不到就退回默认字体（默认字体不一定支持中文）
    return ImageFont.load_default()


def _draw_boxes(image_bgr, detections):
    """
    在图像上绘制检测框，并直接显示中文水果名称 + 置信度。
    detections 格式示例：
    [
        {"class_name": "香蕉", "confidence": 0.96, "bbox": [x1, y1, x2, y2]},
        ...
    ]
    """
    if image_bgr is None:
        return image_bgr

    # BGR -> RGB -> PIL
    image_rgb = cv2.cvtColor(image_bgr.copy(), cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(image_rgb)
    draw = ImageDraw.Draw(pil_img)
    font = _get_chinese_font(22)

    box_color = (0, 255, 0)       # 绿色框
    text_bg_color = (0, 255, 0)   # 绿色标签底
    text_color = (0, 0, 0)        # 黑色字，更清楚

    for det in detections:
        bbox = det.get("bbox", [])
        if len(bbox) != 4:
            continue

        x1, y1, x2, y2 = [int(v) for v in bbox]
        class_name = str(det.get("class_name", "未知"))
        confidence = float(det.get("confidence", 0.0))

        # 你想显示“水果名 + 置信度”
        label = f"{class_name} {confidence * 100:.1f}%"

        # 画检测框
        draw.rectangle([x1, y1, x2, y2], outline=box_color, width=3)

        # 计算文字区域
        text_bbox = draw.textbbox((0, 0), label, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]

        # 标签位置：优先放框上方；如果超出就放框内上方
        tx = max(0, x1)
        ty = y1 - text_h - 8
        if ty < 0:
            ty = y1 + 2

        # 限制别超出右侧边界
        if tx + text_w + 8 > pil_img.width:
            tx = max(0, pil_img.width - text_w - 8)

        # 画标签背景
        draw.rectangle(
            [tx, ty, tx + text_w + 8, ty + text_h + 6],
            fill=text_bg_color
        )

        # 写文字
        draw.text((tx + 4, ty + 3), label, font=font, fill=text_color)

    # PIL -> RGB -> BGR
    result_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    return result_bgr


def detect_image(image_path, upload_folder, img_size=480, conf_thres=0.25, iou_thres=0.45):
    """
    image_path: 原图绝对路径
    upload_folder: current_app.config['UPLOAD_FOLDER']
    """
    load_yolo_model()
    _, letterbox, non_max_suppression, scale_coords = _import_yolov5_modules()

    image_path = str(image_path)
    img0 = cv2.imread(image_path)

    if img0 is None:
        raise ValueError(f"图片读取失败：{image_path}")

    try:
        img = letterbox(img0, new_shape=(img_size, img_size), stride=_stride)[0]
    except TypeError:
        img = letterbox(img0, new_shape=(img_size, img_size))[0]
    img = img[:, :, ::-1].transpose(2, 0, 1)  # BGR -> RGB, HWC -> CHW
    img = np.ascontiguousarray(img)

    img_tensor = torch.from_numpy(img).to(_device)
    img_tensor = img_tensor.float() / 255.0

    if img_tensor.ndimension() == 3:
        img_tensor = img_tensor.unsqueeze(0)

    with torch.no_grad():
        pred = _model(img_tensor)[0]
        pred = non_max_suppression(pred, conf_thres, iou_thres)

    detections = []

    for det in pred:
        if det is not None and len(det):
            det[:, :4] = scale_coords(img_tensor.shape[2:], det[:, :4], img0.shape).round()

            for *xyxy, conf, cls in det:
                cls_id = int(cls)
                class_name = _get_class_name(cls_id)
                bbox = [int(x.item()) for x in xyxy]

                detections.append({
                    "class_name": class_name,
                    "confidence": round(float(conf.item()), 4),
                    "bbox": bbox,
                })

    detections.sort(key=lambda x: x["confidence"], reverse=True)

    annotated_img = _draw_boxes(img0, detections)

    annotated_name = f"annotated_{uuid.uuid4().hex}.jpg"
    annotated_rel_path = os.path.join("recognition", annotated_name).replace("\\", "/")
    annotated_abs_path = os.path.join(upload_folder, annotated_rel_path)

    os.makedirs(os.path.dirname(annotated_abs_path), exist_ok=True)
    cv2.imwrite(annotated_abs_path, annotated_img)

    if detections:
        main = detections[0]
        result_class = main["class_name"]
        confidence = main["confidence"]
    else:
        result_class = "未识别"
        confidence = 0.0

    return {
        "result_class": result_class,
        "confidence": confidence,
        "detections": detections,
        "annotated_image_path": annotated_rel_path,
    }