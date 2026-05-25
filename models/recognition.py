# # -*- coding: utf-8 -*-
# from extensions import db
#
#
# class RecognitionRecord(db.Model):
#     __tablename__ = 'recognition_record'
#
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
#     image_path = db.Column(db.String(256), nullable=True)
#     result_class = db.Column(db.String(128), nullable=True)
#     confidence = db.Column(db.Float, nullable=True)
#     source = db.Column(db.String(20), default='single')  # single / batch / camera
#     created_at = db.Column(db.DateTime, server_default=db.func.now())
#
#     user = db.relationship('User', backref=db.backref('recognition_records', lazy='dynamic'))


# -*- coding: utf-8 -*-
from extensions import db


class RecognitionRecord(db.Model):
    __tablename__ = "recognition_record"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    image_path = db.Column(db.String(256), nullable=True)

    # 新增：带检测框后的图片路径
    annotated_image_path = db.Column(db.String(256), nullable=True)

    result_class = db.Column(db.String(128), nullable=True)
    confidence = db.Column(db.Float, nullable=True)

    # 新增：保存 YOLO 检测框，多目标结果用 JSON 字符串保存
    bbox_json = db.Column(db.Text, nullable=True)

    source = db.Column(db.String(20), default="single")
    created_at = db.Column(db.DateTime, server_default=db.func.now())