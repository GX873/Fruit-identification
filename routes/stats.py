# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from extensions import db
from models.fruit import Fruit
from models.order import Order, OrderItem

stats_bp = Blueprint('stats', __name__)


@stats_bp.route('/')
@login_required
def index():
    return render_template('statistics/index.html')


@stats_bp.route('/api/sales')
@login_required
def api_sales():
    """不同水果销售分布：按水果汇总订单项数量/金额"""
    rows = db.session.query(
        Fruit.name,
        func.coalesce(func.sum(OrderItem.quantity), 0).label('qty'),
        func.coalesce(func.sum(OrderItem.quantity * OrderItem.price), 0).label('amount')
    ).outerjoin(OrderItem, OrderItem.fruit_id == Fruit.id).group_by(Fruit.id, Fruit.name).all()
    data = [{'name': r.name, 'quantity': int(r.qty), 'amount': float(r.amount)} for r in rows]
    return jsonify(data)


@stats_bp.route('/api/origin')
@login_required
def api_origin():
    """不同水果产地分布：按产地统计销量（订单项数量）"""
    rows = db.session.query(
        Fruit.origin,
        func.coalesce(func.sum(OrderItem.quantity), 0).label('qty')
    ).outerjoin(OrderItem, OrderItem.fruit_id == Fruit.id).filter(
        Fruit.origin.isnot(None), Fruit.origin != ''
    ).group_by(Fruit.origin).all()
    data = [{'name': r.origin, 'value': int(r.qty)} for r in rows]
    return jsonify(data)


@stats_bp.route('/api/province')
@login_required
def api_province():
    """全国省份销售统计：按订单省份汇总金额"""
    rows = db.session.query(
        Order.province,
        func.coalesce(func.sum(Order.total_amount), 0).label('total')
    ).filter(Order.province.isnot(None), Order.province != '').group_by(Order.province).all()
    data = [{'name': r.province, 'value': float(r.total)} for r in rows]
    return jsonify(data)


@stats_bp.route('/api/rank')
@login_required
def api_rank():
    """水果消费排名：按销量 Top N"""
    rows = db.session.query(
        Fruit.name,
        func.coalesce(func.sum(OrderItem.quantity), 0).label('qty')
    ).join(OrderItem, OrderItem.fruit_id == Fruit.id).group_by(Fruit.id, Fruit.name).order_by(
        func.sum(OrderItem.quantity).desc()
    ).limit(15).all()
    data = [{'name': r.name, 'value': int(r.qty)} for r in rows]
    return jsonify(data)
