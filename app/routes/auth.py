from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import re

from app import db
from app.models import User
from app.utils import is_valid_foxconn_email

auth_bp = Blueprint('auth', __name__)



@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user_id = request.form.get('user_id').strip()
        user_name = request.form.get('user_name')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        email = request.form.get('email').strip()
        phone = request.form.get('phone')
        department = request.form.get('department')  # 可不填

        if user_id == "" or user_id is None:
            return jsonify({"status": False, "msg": "工號不能為空！"}), 500

        # 检查两次密码是否一致
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return jsonify({"status": False, "msg": "密码不匹配！"}), 500

        # 检查用户是否已经存在
        existing_user = User.query.filter_by(user_id=user_id).first()
        if existing_user:
            flash('User ID already exists!', 'danger')
            return jsonify({"status": False, "msg": "用戶已存在！"}), 500

        if not is_valid_foxconn_email(email):
            return jsonify({"status": False, "msg": "郵箱格式錯誤，需要使用公司郵箱！"}), 500

        if not user_name and not email and not phone:
            flash('User Name, Email or Phone is None!', 'danger')
            return jsonify({"status": False, "msg": "User Name, Email or Phone is None!"}), 500

        # 哈希加密密码
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        # 创建新用户并存入数据库
        new_user = User(
            user_id=user_id,
            user_name=user_name,
            password=hashed_password,
            email=email,
            phone=phone,
            department=department,
            status=1,  # 默认为待审核状态
            permission= 2  # 默认为普通用户
        )

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful! Please wait for approval.', 'success')
            return jsonify({"status": 200, "msg": "註冊成功，等帶管理員審核！"}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({"status": False, "msg": "注册失败！"}), 500

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    return render_template('login.html')


@auth_bp.route('/login_test', methods=['GET'])
def login_test():
    if current_user.is_authenticated:
        return jsonify({'logged_in': True})
    else:
        return jsonify({'logged_in': False})

@auth_bp.route('/login_submit', methods=['POST'])
def login_submit():
    data = request.get_json()
    user_id = data.get('username')
    password = data.get('password')

    existing_user = db.session.get(User, user_id)
    if existing_user:
        get_password = existing_user.password
        if check_password_hash(get_password, password):
            session['current_user_id'] = user_id
            login_user(existing_user)
            return jsonify({"redirect_url": url_for('main.home')}), 200
        else:
            flash('密码错误.')
            return jsonify({"message": "密码错误，请重新输入！"}), 401
    else:
        flash('.')
        return jsonify({"message": "用户不存在！"}), 401


@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))