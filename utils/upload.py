# -*- coding: utf-8 -*-
import os
import time
import uuid
from flask import current_app


def allowed_file(filename):
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[-1].lower()
    return ext in current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif', 'webp'})


def save_upload(file, subdir=''):
    """保存上传文件，始终使用 时间戳+uuid 命名，避免后上传覆盖前面的、列表显示同一张图。"""
    if not file or not allowed_file(file.filename):
        return None
    ext = file.filename.rsplit('.', 1)[-1].lower()
    # 时间戳+uuid，保证每次保存都是新文件，绝不覆盖
    name = f"{int(time.time() * 1000)}_{uuid.uuid4().hex}.{ext}"
    base = current_app.config['UPLOAD_FOLDER']
    if subdir:
        folder = os.path.join(base, subdir)
    else:
        folder = base
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    file.save(path)
    rel = os.path.join(subdir, name) if subdir else name
    return rel.replace('\\', '/')
