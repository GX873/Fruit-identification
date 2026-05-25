# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required
from extensions import db
from models.fruit import FruitType, Fruit
from utils.decorators import admin_required
from utils.upload import save_upload

fruit_bp = Blueprint('fruit', __name__)

# ---------- 水果类型 ----------
@fruit_bp.route('/types')
@login_required
@admin_required
def type_list():
    types = FruitType.query.order_by(FruitType.id).all()
    return render_template('fruit/type_list.html', types=types)


@fruit_bp.route('/type/add', methods=['GET', 'POST'])
@login_required
@admin_required
def type_add():
    if request.method == 'GET':
        return render_template('fruit/type_edit.html', ft=None)
    name = request.form.get('name', '').strip()
    if not name:
        flash('类型名称不能为空', 'danger')
        return redirect(url_for('fruit.type_add'))
    ft = FruitType(name=name)
    db.session.add(ft)
    db.session.commit()
    flash('类型添加成功', 'success')
    return redirect(url_for('fruit.type_list'))


@fruit_bp.route('/type/<int:type_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def type_edit(type_id):
    ft = FruitType.query.get_or_404(type_id)
    if request.method == 'GET':
        return render_template('fruit/type_edit.html', ft=ft)
    name = request.form.get('name', '').strip()
    if not name:
        flash('类型名称不能为空', 'danger')
        return redirect(url_for('fruit.type_edit', type_id=type_id))
    ft.name = name
    db.session.commit()
    flash('类型已更新', 'success')
    return redirect(url_for('fruit.type_list'))


@fruit_bp.route('/type/<int:type_id>/delete', methods=['POST'])
@login_required
@admin_required
def type_delete(type_id):
    ft = FruitType.query.get_or_404(type_id)
    if Fruit.query.filter_by(type_id=type_id).first():
        flash('该类型下还有水果，无法删除', 'danger')
        return redirect(url_for('fruit.type_list'))
    db.session.delete(ft)
    db.session.commit()
    flash('类型已删除', 'success')
    return redirect(url_for('fruit.type_list'))


# ---------- 水果 CRUD ----------
@fruit_bp.route('/list')
@login_required
@admin_required
def list():
    page = request.args.get('page', 1, type=int)
    type_id = request.args.get('type_id', type=int)
    origin = request.args.get('origin', '').strip()
    query = Fruit.query
    if type_id:
        query = query.filter_by(type_id=type_id)
    if origin:
        query = query.filter(Fruit.origin.contains(origin))
    pagination = query.order_by(Fruit.id.desc()).paginate(page=page, per_page=10)
    # 强制加载每条记录的 image_path，避免懒加载或缓存导致列表显示同一张图
    for item in pagination.items:
        _ = item.image_path
    types = FruitType.query.order_by(FruitType.id).all()
    return render_template('fruit/list.html', pagination=pagination, types=types, type_id=type_id, origin=origin)


@fruit_bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add():
    if request.method == 'GET':
        types = FruitType.query.order_by(FruitType.id).all()
        return render_template('fruit/edit.html', fruit=None, types=types)
    name = request.form.get('name', '').strip()
    type_id = request.form.get('type_id', type=int) or None
    origin = request.form.get('origin', '').strip() or None
    price = request.form.get('price', type=float) or 0
    stock = request.form.get('stock', type=int) or 0
    description = request.form.get('description', '').strip() or None
    if not name:
        flash('水果名称不能为空', 'danger')
        return redirect(url_for('fruit.add'))
    image_path = None
    if 'image' in request.files:
        f = request.files['image']
        if f and getattr(f, 'filename', None) and f.filename.strip():
            # 每次添加都保存为新文件（uuid 命名），确保每条记录对应独立图片
            image_path = save_upload(f, 'fruit')
    fruit = Fruit(
        name=name,
        type_id=type_id,
        origin=origin,
        price=price,
        stock=stock,
        image_path=image_path,
        description=description,
    )
    db.session.add(fruit)
    db.session.commit()
    flash('水果添加成功', 'success')
    return redirect(url_for('fruit.list'))


@fruit_bp.route('/<int:fruit_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit(fruit_id):
    fruit = Fruit.query.get_or_404(fruit_id)
    types = FruitType.query.order_by(FruitType.id).all()
    if request.method == 'GET':
        return render_template('fruit/edit.html', fruit=fruit, types=types)
    name = request.form.get('name', '').strip()
    type_id = request.form.get('type_id', type=int) or None
    origin = request.form.get('origin', '').strip() or None
    price = request.form.get('price', type=float) or 0
    stock = request.form.get('stock', type=int) or 0
    description = request.form.get('description', '').strip() or None
    if not name:
        flash('水果名称不能为空', 'danger')
        return redirect(url_for('fruit.edit', fruit_id=fruit_id))
    if 'image' in request.files:
        f = request.files['image']
        if f and f.filename:
            path = save_upload(f, 'fruit')
            if path:
                fruit.image_path = path
    fruit.name = name
    fruit.type_id = type_id
    fruit.origin = origin
    fruit.price = price
    fruit.stock = stock
    fruit.description = description
    db.session.commit()
    flash('水果已更新', 'success')
    return redirect(url_for('fruit.list'))


@fruit_bp.route("/<int:fruit_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete(fruit_id):
    fruit = Fruit.query.get_or_404(fruit_id)

    # 已产生订单的水果不要物理删除，改为下架
    if fruit.order_items.first():
        fruit.status = "off_sale"
        db.session.commit()
        flash("该水果已有订单记录，已改为下架状态", "warning")
        return redirect(url_for("fruit.list"))

    db.session.delete(fruit)
    db.session.commit()
    flash("水果已删除", "success")
    return redirect(url_for("fruit.list"))
