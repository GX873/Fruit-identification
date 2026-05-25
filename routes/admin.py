# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from extensions import db
from models.user import User
from utils.decorators import admin_required
from werkzeug.security import generate_password_hash



def password_hash(text):
    return generate_password_hash(text)


admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    query = User.query
    if q:
        query = query.filter(
            db.or_(
                User.username.contains(q),
                User.email.contains(q),
            )
        )
    pagination = query.order_by(User.id.desc()).paginate(page=page, per_page=10)
    return render_template('admin/users.html', pagination=pagination, q=q)


@admin_bp.route('/user/add', methods=['GET', 'POST'])
@login_required
@admin_required
def user_add():
    if request.method == 'GET':
        return render_template('admin/user_edit.html', user=None)
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', 'user')
    phone = request.form.get('phone', '').strip() or None
    email = request.form.get('email', '').strip() or None
    if not username:
        flash('用户名不能为空', 'danger')
        return redirect(url_for('admin.user_add'))
    if User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
        return redirect(url_for('admin.user_add'))
    user = User(
        username=username,
        password_hash=generate_password_hash(password or '123456'),
        role=role,
        phone=phone,
        email=email,
    )
    db.session.add(user)
    db.session.commit()
    flash('用户添加成功', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def user_edit(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'GET':
        return render_template('admin/user_edit.html', user=user)
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', user.role)
    phone = request.form.get('phone', '').strip() or None
    email = request.form.get('email', '').strip() or None
    if not username:
        flash('用户名不能为空', 'danger')
        return redirect(url_for('admin.user_edit', user_id=user_id))
    other = User.query.filter(User.username == username, User.id != user_id).first()
    if other:
        flash('用户名已存在', 'danger')
        return redirect(url_for('admin.user_edit', user_id=user_id))
    user.username = username
    if password:
        user.password_hash = generate_password_hash(password)
    user.role = role
    user.phone = phone
    user.email = email
    db.session.commit()
    flash('用户已更新', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/user/<int:user_id>/disable', methods=['POST'])
@login_required
@admin_required
def user_disable(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('不能禁用自己', 'danger')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    db.session.commit()
    flash('已禁用用户' if not user.is_active else '已启用用户', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/user/<int:user_id>/reset-password', methods=['POST'])
@login_required
@admin_required
def user_reset_password(user_id):
    user = User.query.get_or_404(user_id)
    user.password_hash = generate_password_hash('123456')
    db.session.commit()
    flash('密码已重置为 123456', 'success')
    return redirect(url_for('admin.users'))
