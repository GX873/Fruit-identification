# -*- coding: utf-8 -*-
import base64
import io
import json
import os

from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.datastructures import FileStorage

from extensions import db
from models.recognition import RecognitionRecord
from utils.upload import save_upload, allowed_file
from models.fruit_recognition_yolo import detect_image

import json

recognition_bp = Blueprint("recognition", __name__)


def _abs_upload_path(relative_path):
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    full_path = os.path.join(upload_folder, relative_path)

    if os.path.isfile(full_path):
        return full_path

    # 兼容旧目录结构
    return os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "static",
        "uploads",
        relative_path,
    )


def _run_yolo_detection(image_path):
    return detect_image(
        image_path=image_path,
        upload_folder=current_app.config["UPLOAD_FOLDER"],
        img_size=640,
        conf_thres=0.45,
        iou_thres=0.45,
    )


@recognition_bp.route("/")
@login_required
def index():
    return render_template("recognition/index.html")


@recognition_bp.route("/upload", methods=["POST"])
@login_required
def upload():
    """单张上传识别"""
    if "image" not in request.files:
        return jsonify({"ok": False, "msg": "未选择图片"})

    f = request.files["image"]

    if not f or not f.filename:
        return jsonify({"ok": False, "msg": "未选择图片"})

    if not allowed_file(f.filename):
        return jsonify({"ok": False, "msg": "仅支持 png、jpg、jpeg、gif、webp 图片格式"})

    path = save_upload(f, "recognition")
    if not path:
        return jsonify({"ok": False, "msg": "图片保存失败"})

    full_path = _abs_upload_path(path)

    try:
        result = _run_yolo_detection(full_path)
    except Exception as e:
        return jsonify({
            "ok": False,
            "msg": f"YOLOv5识别失败：{str(e)}"
        })

    return jsonify({
        "ok": True,
        "image_url": "/static/uploads/" + path,
        "image_path": path,

        "annotated_image_url": "/static/uploads/" + result["annotated_image_path"],
        "annotated_image_path": result["annotated_image_path"],

        "result_class": result["result_class"],
        "confidence": result["confidence"],
        "detections": result["detections"],
        "bbox_json": json.dumps(result["detections"], ensure_ascii=False),
    })


@recognition_bp.route("/batch", methods=["POST"])
@login_required
def batch():
    """批量上传识别，最多20张"""
    files = request.files.getlist("images")

    if not files:
        return jsonify({"ok": False, "msg": "未选择图片", "results": []})

    results = []

    for f in files[:20]:
        if not f or not f.filename or not allowed_file(f.filename):
            continue

        path = save_upload(f, "recognition")
        if not path:
            continue

        full_path = _abs_upload_path(path)

        try:
            result = _run_yolo_detection(full_path)
            results.append({
                "ok": True,
                "image_url": "/static/uploads/" + path,
                "image_path": path,

                "annotated_image_url": "/static/uploads/" + result["annotated_image_path"],
                "annotated_image_path": result["annotated_image_path"],

                "result_class": result["result_class"],
                "confidence": result["confidence"],
                "detections": result["detections"],
                "bbox_json": json.dumps(result["detections"], ensure_ascii=False),
            })
        except Exception as e:
            results.append({
                "ok": False,
                "image_url": "/static/uploads/" + path,
                "image_path": path,
                "msg": f"识别失败：{str(e)}",
                "result_class": "识别失败",
                "confidence": 0,
                "detections": [],
                "bbox_json": "[]",
            })

    return jsonify({"ok": True, "results": results})


@recognition_bp.route("/camera", methods=["POST"])
@login_required
def camera():
    """摄像头拍照识别：base64 单帧图片"""
    data = request.get_json() or {}
    b64 = data.get("image") or request.form.get("image")

    if not b64:
        return jsonify({"ok": False, "msg": "未收到图片数据"})

    try:
        if "," in b64:
            b64 = b64.split(",", 1)[1]
        raw = base64.b64decode(b64)
    except Exception:
        return jsonify({"ok": False, "msg": "图片数据无效"})

    fs = FileStorage(stream=io.BytesIO(raw), filename="camera.jpg")
    path = save_upload(fs, "recognition")

    if not path:
        return jsonify({"ok": False, "msg": "摄像头图片保存失败"})

    full_path = _abs_upload_path(path)

    try:
        result = _run_yolo_detection(full_path)
    except Exception as e:
        return jsonify({
            "ok": False,
            "msg": f"YOLOv5识别失败：{str(e)}"
        })

    return jsonify({
        "ok": True,
        "image_url": "/static/uploads/" + path,
        "image_path": path,

        "annotated_image_url": "/static/uploads/" + result["annotated_image_path"],
        "annotated_image_path": result["annotated_image_path"],

        "result_class": result["result_class"],
        "confidence": result["confidence"],
        "detections": result["detections"],
        "bbox_json": json.dumps(result["detections"], ensure_ascii=False),
    })


@recognition_bp.route("/save_result", methods=["POST"])
@login_required
def save_result():
    """保存识别结果到 recognition_record"""
    data = request.get_json() or request.form

    image_path = data.get("image_path")
    annotated_image_path = data.get("annotated_image_path")
    result_class = data.get("result_class")
    source = data.get("source") or "single"

    try:
        confidence = float(data.get("confidence")) if data.get("confidence") is not None else None
    except (TypeError, ValueError):
        confidence = None

    bbox_json = data.get("bbox_json")

    if not bbox_json and data.get("detections"):
        try:
            bbox_json = json.dumps(data.get("detections"), ensure_ascii=False)
        except Exception:
            bbox_json = None

    rec = RecognitionRecord(
        user_id=current_user.id,
        image_path=image_path,
        annotated_image_path=annotated_image_path,
        result_class=result_class,
        confidence=confidence,
        bbox_json=bbox_json,
        source=source,
    )

    db.session.add(rec)
    db.session.commit()

    return jsonify({"ok": True, "id": rec.id})


@recognition_bp.route("/records")
@login_required
def records():
    """识别记录列表"""
    page = request.args.get("page", 1, type=int)

    if current_user.role == "admin":
        q = RecognitionRecord.query
    else:
        q = RecognitionRecord.query.filter_by(user_id=current_user.id)

    pagination = q.order_by(RecognitionRecord.id.desc()).paginate(page=page, per_page=12)

    for r in pagination.items:

        try:
            r.detections = json.loads(r.bbox_json) if r.bbox_json else []
        except:
            r.detections = []

    return render_template("recognition/records.html", pagination=pagination)