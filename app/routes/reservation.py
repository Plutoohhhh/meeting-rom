from flask import Blueprint, render_template, request, jsonify, session
from flask_login import login_required
from datetime import datetime, timedelta
from sqlalchemy import desc

from app import db
from app.models import Reservation, Room, User
from app.utils import is_time_conflict

reservation_bp = Blueprint('reservation', __name__)


@reservation_bp.route('/reserve')
@login_required
def reserve():
    rooms = Room.query.all()
    return render_template('reserve.html', rooms=rooms)


@reservation_bp.route('/reserve_submit', methods=['POST'])
@login_required
def reserve_submit():
    reservationType = request.form.get('reservation_type')
    dates = {}

    if reservationType == 'single':
        date = request.form.get('date')
        if not date:
            return {'status': 'error', 'message': '請填寫所有數據'}
        dates = {'type': 'oneday', 'date': date}
    else:
        frequency = request.form.get('repeat_frequency')
        start_date = request.form.get('bulk_start_date')
        end_date = request.form.get('bulk_end_date')
        if not start_date or not end_date:
            return {'status': 'error', 'message': '請填寫開始時間和結束時間'}

        start_date = datetime.strptime(start_date, "%Y-%m-%d")
        end_date = datetime.strptime(end_date, "%Y-%m-%d")

        # 检查日期范围是否超过21天
        time_diff = end_date - start_date
        if time_diff.days > 14:
            return jsonify({'status': 'error', 'message': '批量预约的日期范围不能超过21天!'})

        current_date = start_date
        dates = {'type': frequency, 'dates': []}
        while current_date <= end_date:
            try:
                dates['dates'].append(current_date.strftime("%Y-%m-%d"))
            except ValueError:
                pass  # 如果日期无效则跳过

            if frequency == 'everyday':
                current_date += timedelta(days=1)
            elif frequency == 'weekly':
                current_date += timedelta(days=7)
            elif frequency == 'biweekly':
                current_date += timedelta(days=14)
            elif frequency == 'monthly':
                # 跳转到下个月的固定天
                if current_date.month == 12:
                    # 跨年处理：如果是 12 月，则跳转到下一年的 1 月
                    current_date = current_date.replace(year=current_date.year + 1, month=1)
                else:
                    # 正常增加一个月
                    current_date = current_date.replace(month=current_date.month + 1)

    room_id = request.form.get('room_id')
    start_time = request.form.get('start_time')
    end_time = request.form.get('end_time')
    department = request.form.get('department')
    number_of_people = request.form.get('number_of_people')
    item = request.form.get('item')
    category = request.form.get('category')
    reserve_user_id = None

    if 'current_user_id' in session and session['current_user_id'] is not None:
        reserve_user_id = session['current_user_id']

    # 根据 room_id 查找 room
    room = Room.query.filter_by(room_id=room_id).first()
    if not room:
        return jsonify({'status': 'error', 'message': '會議室沒有找到！'})
    else:
        if room.open == 0 and User.query.filter_by(user_id=reserve_user_id).first().permission == 0:
            return jsonify({'status': 'error', 'message': '你沒有足夠的權限預約該會議室！'})

    room_id = room.room_id

    # 检查时间冲突
    if dates['type'] == 'oneday':
        if is_time_conflict(room_id, dates['date'], start_time, end_time):
            return jsonify({'status': 'error', 'message': '會議室這個時間段已經被預約！'})
    else:
        for current_date in dates['dates']:
            if is_time_conflict(room_id, current_date, start_time, end_time):
                return jsonify({'status': 'error', 'message': f'會議室已經被預約 {current_date}.'})

    exist_user = User.query.filter_by(user_id=reserve_user_id).first()
    if not reserve_user_id or not room_id or not start_time or not end_time or not item \
            or not category:
        return jsonify({'status': 'error', 'message': '請填寫所有的數據！'})
    elif exist_user.status == 0:
        return jsonify({'status': 'error', 'message': '你的帳號無效，請聯繫管理員！'})
    else:
        # 创建新的预订记录
        start_time = datetime.strptime(start_time, '%H:%M').time()
        end_time = datetime.strptime(end_time, '%H:%M').time()
        if dates['type'] == 'oneday':
            date = datetime.strptime(dates['date'], '%Y-%m-%d').date()
            new_reservation = Reservation(
                room_id=room_id,
                reserve_user_id=reserve_user_id,
                date=date,
                start_time=start_time,
                end_time=end_time,
                category=category,
                item=item,
                number_of_people=number_of_people,
                department=department
            )
            # 提交到数据库
            db.session.add(new_reservation)
        else:
            for current_date in dates['dates']:
                date = datetime.strptime(current_date, '%Y-%m-%d').date()
                new_reservation = Reservation(
                    room_id=room_id,
                    reserve_user_id=reserve_user_id,
                    date=date,
                    start_time=start_time,
                    end_time=end_time,
                    category=category,
                    item=item,
                    number_of_people=number_of_people,
                    department=department
                )
                # 提交到数据库
                db.session.add(new_reservation)

        db.session.commit()
        return jsonify({'status': 'success'})


@reservation_bp.route('/reserve_info')
@login_required
def reserve_info():
    rooms = Room.query.all()
    return render_template('reserve_info.html', rooms=rooms)