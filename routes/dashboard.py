# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, redirect, url_for, jsonify
from flask_login import current_user
from sqlalchemy import func
from extensions import db
from models.fruit import Fruit, FruitType
from models.order import Order

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/dashboard')
def index():
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login'))
    return render_template('index.html')


@dashboard_bp.route('/api/dashboard/pie')
def api_pie():
    """水果种类分布饼图：按类型统计水果数量"""
    if not current_user.is_authenticated:
        return jsonify([])
    rows = db.session.query(FruitType.name, func.count(Fruit.id)).outerjoin(
        Fruit, Fruit.type_id == FruitType.id
    ).group_by(FruitType.id, FruitType.name).all()
    data = [{'name': r[0], 'value': r[1]} for r in rows]
    return jsonify(data)


@dashboard_bp.route('/api/dashboard/bar')
def api_bar():
    """水果产地分布柱状图：按产地统计水果数量"""
    if not current_user.is_authenticated:
        return jsonify({'categories': [], 'values': []})
    rows = db.session.query(Fruit.origin, func.count(Fruit.id)).filter(
        Fruit.origin.isnot(None), Fruit.origin != ''
    ).group_by(Fruit.origin).all()
    categories = [r[0] for r in rows]
    values = [r[1] for r in rows]
    return jsonify({'categories': categories, 'values': values})


@dashboard_bp.route('/api/dashboard/line')
def api_line():
    """近7日销售走势折线图：按日期汇总订单金额"""
    if not current_user.is_authenticated:
        return jsonify({'dates': [], 'values': []})
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    dates = [(today - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]
    # MySQL: DATE(created_at)
    rows = db.session.query(
        func.date(Order.created_at).label('dt'),
        func.coalesce(func.sum(Order.total_amount), 0).label('total')
    ).filter(func.date(Order.created_at) >= dates[0]).group_by(func.date(Order.created_at)).all()
    by_date = {str(r.dt): float(r.total) for r in rows}
    values = [round(by_date.get(d, 0), 2) for d in dates]
    return jsonify({'dates': dates, 'values': values})
