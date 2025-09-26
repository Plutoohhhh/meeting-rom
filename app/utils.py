from app import db
from app.models import User
from werkzeug.security import generate_password_hash
import re


def create_admin_user():
    admin_user = User(
        user_id='admin',
        password=generate_password_hash('dsbg123.'),  # 替换为你的管理员密码
        user_name='系统管理员',
        email='admin@example.com',
        phone='13800138000',
        status=1,  # 状态为可用
        department='IT部门',
        permission= 1  # 权限为管理员
    )

    # 检查是否已存在
    if not User.query.filter_by(user_id='admin').first():
        db.session.add(admin_user)
        db.session.commit()
        print("管理员用户已创建")


def is_valid_foxconn_email(email):
    pattern = r"^[\w\.-]+@(foxconn\.com|mail\.foxconn\.com)$"
    return bool(re.match(pattern, email))


def is_time_conflict(room_id, date, start_time, end_time):
    """检查是否有时间冲突的预订"""
    from app.models import Reservation
    from sqlalchemy import and_

    conflict = Reservation.query.filter(
        and_(
            Reservation.room_id == room_id,
            Reservation.date == date,
            Reservation.start_time < end_time,  # 结束时间在现有预订的开始之后
            Reservation.end_time > start_time  # 开始时间在现有预订的结束之前
        )
    ).first()
    return conflict is not None