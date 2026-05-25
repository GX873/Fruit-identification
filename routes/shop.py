# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from extensions import db
from models.fruit import Fruit, FruitType
from models.order import Order, OrderItem

shop_bp = Blueprint('shop', __name__)


def get_cart():
    return session.get('cart') or []

def available_stock(fruit):
    if fruit is None:
        return 0
    return fruit.stock if fruit.stock is not None else 0

def set_cart(cart):
    session['cart'] = cart


@shop_bp.route('/')
def index():
    """水果商城：卡片展示，分页与筛选"""
    page = request.args.get('page', 1, type=int)
    type_id = request.args.get('type_id', type=int)
    origin = request.args.get('origin', '').strip()
    query = Fruit.query.filter(Fruit.stock > 0, Fruit.status == "on_sale")
    if type_id:
        query = query.filter_by(type_id=type_id)
    if origin:
        query = query.filter(Fruit.origin == origin)
    pagination = query.order_by(Fruit.id.desc()).paginate(page=page, per_page=12)
    types = FruitType.query.order_by(FruitType.id).all()
    origins = [r[0] for r in db.session.query(Fruit.origin).filter(
        Fruit.origin.isnot(None), Fruit.origin != ''
    ).distinct().all()]
    return render_template('shop/index.html', pagination=pagination, types=types, origins=origins, type_id=type_id, origin=origin)


@shop_bp.route('/cart', methods=['GET', 'POST'])
@login_required
def cart():
    if request.method == 'POST':
        action = request.form.get('action')
        fruit_id = request.form.get('fruit_id', type=int)
        quantity = request.form.get('quantity', type=int)
        if action == "add" and fruit_id:
            fruit = Fruit.query.get(fruit_id)
            stock = available_stock(fruit)

            if not fruit:
                flash("水果不存在", "danger")
                return redirect(url_for("shop.cart"))

            if stock <= 0:
                flash("库存不足，无法加入购物车", "warning")
                return redirect(url_for("shop.cart"))

            if quantity is None or quantity <= 0:
                flash("购买数量无效", "warning")
                return redirect(url_for("shop.cart"))

            quantity = min(quantity, stock)

            cart = get_cart()
            found = False

            for i, item in enumerate(cart):
                if item.get("fruit_id") == fruit_id:
                    old_qty = item.get("quantity") or 0
                    cart[i]["quantity"] = min(old_qty + quantity, stock)
                    found = True
                    break

            if not found:
                cart.append({
                    "fruit_id": fruit.id,
                    "name": fruit.name,
                    "price": float(fruit.price),
                    "quantity": quantity,
                    "image_path": fruit.image_path or "",
                })

            set_cart(cart)
            flash("已加入购物车", "success")
        elif action == 'update' and fruit_id is not None:
            cart = get_cart()
            for i, item in enumerate(cart):
                if item.get('fruit_id') == fruit_id:
                    fruit = Fruit.query.get(fruit_id)
                    q = max(0, quantity) if quantity is not None else 0
                    if fruit:
                        q = min(q, available_stock(fruit))
                    if q <= 0:
                        cart.pop(i)
                    else:
                        cart[i]['quantity'] = q
                    break
            set_cart(cart)
        elif action == 'remove' and fruit_id:
            cart = [x for x in get_cart() if x.get('fruit_id') != fruit_id]
            set_cart(cart)
        return redirect(url_for('shop.cart'))
    cart_list = get_cart()
    total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart_list)
    return render_template('shop/cart.html', cart_list=cart_list, total=total)


@shop_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_list = get_cart()
    if not cart_list:
        flash('购物车为空', 'warning')
        return redirect(url_for('shop.index'))
    if request.method == 'POST':
        province = request.form.get('province', '').strip() or current_user.province or '未知'
        order = Order(user_id=current_user.id, total_amount=0, status='pending', province=province)
        db.session.add(order)
        db.session.flush()

        total = 0

        for item in cart_list:
            fruit = Fruit.query.get(item.get('fruit_id'))

            if not fruit:
                continue

            stock = available_stock(fruit)
            qty = min(item.get('quantity', 0), stock)

            if qty <= 0:
                continue

            price = float(fruit.price)

            oi = OrderItem(
                order_id=order.id,
                fruit_id=fruit.id,
                quantity=qty,
                price=price
            )

            db.session.add(oi)
            total += price * qty
            fruit.stock = stock - qty

        if total <= 0:
            db.session.rollback()
            flash("库存不足，订单提交失败", "warning")
            return redirect(url_for("shop.cart"))

        order.total_amount = total
        db.session.commit()
        set_cart([])
        flash('订单提交成功', 'success')
        return redirect(url_for('shop.order_detail', order_id=order.id))
    total = sum(item.get('price', 0) * item.get('quantity', 0) for item in cart_list)
    return render_template('shop/checkout.html', cart_list=cart_list, total=total)


@shop_bp.route('/orders')
@login_required
def orders():
    page = request.args.get('page', 1, type=int)
    if current_user.role == 'admin':
        q = Order.query
    else:
        q = Order.query.filter_by(user_id=current_user.id)
    pagination = q.order_by(Order.id.desc()).paginate(page=page, per_page=10)
    return render_template('shop/orders.html', pagination=pagination)


@shop_bp.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and current_user.role != 'admin':
        flash('无权查看', 'danger')
        return redirect(url_for('shop.orders'))
    return render_template('shop/order_detail.html', order=order)
