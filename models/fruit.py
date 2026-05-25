# -*- coding: utf-8 -*-
from extensions import db


class FruitType(db.Model):
    __tablename__ = 'fruit_type'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    # 一个水果类型对应多个水果
    fruits = db.relationship(
        'Fruit',
        back_populates='type',
        lazy='dynamic'
    )


class Fruit(db.Model):
    __tablename__ = 'fruit'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    type_id = db.Column(db.Integer, db.ForeignKey('fruit_type.id'), nullable=True)
    origin = db.Column(db.String(128), nullable=True)
    price = db.Column(db.Numeric(10, 2), default=0)
    stock = db.Column(db.Integer, default=0)
    image_path = db.Column(db.String(256), nullable=True)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='on_sale')  # on_sale / off_sale
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    # 多个水果属于一个水果类型
    type = db.relationship(
        'FruitType',
        back_populates='fruits'
    )