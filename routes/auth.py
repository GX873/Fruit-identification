# -*- coding: utf-8 -*-
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models.user import User


auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return redirect(url_for('auth.login'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'GET':
        return render_template('user/login.html')

    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')

    if not username or not password:
        flash('请输入用户名和密码', 'danger')
        return redirect(url_for('auth.login'))

    user = User.query.filter_by(username=username).first()

    if not user:
        flash('用户不存在', 'danger')
        return redirect(url_for('auth.login'))

    if not user.is_active:
        flash('该账号已被禁用', 'danger')
        return redirect(url_for('auth.login'))

    if not check_password_hash(user.password_hash, password):
        flash('密码错误', 'danger')
        return redirect(url_for('auth.login'))

    login_user(user)
    flash('登录成功', 'success')
    return redirect(url_for('dashboard.index'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'GET':
        return render_template('user/register.html')

    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()

    if not username:
        flash('用户名不能为空', 'danger')
        return redirect(url_for('auth.register'))

    if not password:
        flash('密码不能为空', 'danger')
        return redirect(url_for('auth.register'))

    if password != confirm_password:
        flash('两次输入的密码不一致', 'danger')
        return redirect(url_for('auth.register'))

    if User.query.filter_by(username=username).first():
        flash('用户名已存在', 'danger')
        return redirect(url_for('auth.register'))

    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        role='user',
        phone=phone or None,
        email=email or None
    )

    db.session.add(user)
    db.session.commit()

    flash('注册成功，请登录', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已退出登录', 'success')
    return redirect(url_for('auth.login'))