from flask import Blueprint, request, jsonify, session
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import or_, desc
from werkzeug.security import generate_password_hash, check_password_hash

from app import db
from app.models import User, Room, Reservation, Information
from app.utils import is_time_conflict

api_bp = Blueprint('api', __name__)


@api_bp.route('/data')
def data():
    # 获取今天、明天、后天的日期
    today = datetime.today().date()
    tomorrow = today + timedelta(days=1)
    day_after_tomorrow = today + timedelta(days=2)

    # 查询这三天内的所有预订记录
    reservations = Reservation.query.filter(
        Reservation.date.in_([today, tomorrow, day_after_tomorrow])
    ).order_by(Reservation.date, Reservation.start_time).all()

    # 将预订信息按房间名分组
    room_data = {}
    # 初始化房间名键
    rooms = Room.query.all()
    for room in rooms:
        room_name = room.room_en_name
        room_data[room_name] = {'name': room_name, 'schedule': []}

    for res in reservations:
        room_name = Room.query.filter_by(room_id=res.room_id).first().room_en_name
        exist_user = User.query.filter_by(user_id=res.reserve_user_id).first()

        room_data[room_name]['schedule'].append({
            'date': res.date.strftime('%Y-%m-%d'),
            'time': f"{res.start_time.strftime('%H:%M')} - {res.end_time.strftime('%H:%M')}",
            'department': res.department,
            'reserve_user_name': exist_user.user_name,
            'reserve_user_phone': exist_user.phone,
            'number_of_people': res.number_of_people,
            'item': res.item,
            'category': res.category,
            'reserve_user_id': res.reserve_user_id,  # 添加用户ID字段
            'reserve_id': res.reserve_id  # 添加预约ID字段
        })

    # 将房间数据转换为列表并返回 JSON 响应
    return jsonify(list(room_data.values()))


@api_bp.route('/reserve', methods=['GET'])
@login_required
def get_reservations():
    reserve_user_id = None
    if 'current_user_id' in session and session['current_user_id'] is not None:
        reserve_user_id = session['current_user_id']

    if not reserve_user_id:
        return jsonify({"message": "User not found"}), 404
    else:
        exist_user = User.query.filter_by(user_id=reserve_user_id).first()
        if exist_user.status == 0:
            return jsonify({"status": "error", "message": "您的账号没有激活，请联系管理员！"}), 500
        if exist_user.permission == 1 or exist_user.permission == 2:
            reservations = Reservation.query.order_by(desc(Reservation.date), Reservation.room_id,
                                                      Reservation.start_time).all()
        else:
            reservations = (Reservation.query.filter_by(reserve_user_id=reserve_user_id).
                            order_by(desc(Reservation.date), Reservation.room_id, Reservation.start_time).
                            all())

        reserve_data = {
            "columns": ["ID", "会议室", "日期", "开始时间", "结束时间", "类别", "事项", "参会人数", "预约人",
                        "联系方式"],
            "data": []
        }
        list_i = 1
        for reservation in reservations:
            exist_room = Room.query.filter_by(room_id=reservation.room_id).first()
            exist_user = User.query.filter_by(user_id=reservation.reserve_user_id).first()
            reserve_data['data'].append({"reserve_id": reservation.reserve_id,
                                         "id": list_i,
                                         "room_en_name": exist_room.room_en_name,
                                         "date": reservation.date.isoformat(),
                                         "start_time": reservation.start_time.strftime('%H:%M'),
                                         "end_time": reservation.end_time.strftime('%H:%M'),
                                         "category": reservation.category,
                                         "item": reservation.item,
                                         "number_of_people": reservation.number_of_people,
                                         "reserve_user_id": reservation.reserve_user_id,
                                         "reserve_user_name": exist_user.user_name,
                                         "reserve_user_phone": exist_user.phone
                                         })
            list_i = list_i + 1
        return jsonify(reserve_data)


@api_bp.route('/reserve/<int:reserve_id>', methods=['PUT'])
@login_required
def update_reserve_data(reserve_id):
    update_data = request.get_json()

    exist_reservation = Reservation.query.filter_by(reserve_id=reserve_id).first()
    exist_room = Room.query.filter_by(room_en_name=update_data['room_en_name']).first()
    update_data['date'] = datetime.strptime(update_data['date'], '%Y-%m-%d').date()
    update_data['start_time'] = datetime.strptime(update_data['start_time'], '%H:%M').time()
    update_data['end_time'] = datetime.strptime(update_data['end_time'], '%H:%M').time()
    update_start_time, update_end_time, Time_Conflict = None, None, False

    if update_data['start_time'] > update_data['end_time']:
        return jsonify({"message": "開始時間不得大於結束時間"}), 500

    if exist_room.open == 0 and User.query.filter_by(user_id=exist_reservation.reserve_user_id).first().permission == 0:
        return jsonify({"message": f"你沒有足夠的權限操作 {exist_room.room_en_name} ."}), 500

    # 检查时间冲突
    if update_data['date'] == exist_reservation.date and exist_reservation.room_id == exist_room.room_id:
        if exist_reservation.start_time <= update_data['start_time'] <= exist_reservation.end_time:
            update_start_time = exist_reservation.end_time
        if exist_reservation.start_time <= update_data['end_time'] <= exist_reservation.end_time:
            update_end_time = exist_reservation.start_time

    if update_start_time and update_end_time:
        Time_Conflict = False
    elif update_start_time or update_end_time:
        update_start_time = update_start_time or update_data['start_time']
        update_end_time = update_end_time or update_data['end_time']
        Time_Conflict = is_time_conflict(exist_room.room_id, update_data['date'], update_start_time, update_end_time)
    else:
        Time_Conflict = is_time_conflict(exist_room.room_id, update_data['date'], update_data['start_time'],
                                         update_data['end_time'])

    if Time_Conflict:
        return jsonify({"message": f"{exist_room.room_en_name} 在這個時間段已經被預約！"}), 500
    else:
        exist_reservation.room_id = exist_room.room_id
        exist_reservation.date = update_data['date']
        exist_reservation.start_time = update_data['start_time']
        exist_reservation.end_time = update_data['end_time']
        exist_reservation.category = update_data['category']
        exist_reservation.item = update_data['item']
        exist_reservation.number_of_people = update_data['number_of_people']
        db.session.commit()
        return jsonify({"message": "數據更新成功"}), 200


@api_bp.route('/reserve/<int:item_id>', methods=['DELETE'])
@login_required
def delete_reserve(item_id):
    reservation = Reservation.query.filter_by(reserve_id=item_id).first()
    if reservation:
        db.session.delete(reservation)
        db.session.commit()
        return f"Reservation with id {item_id} deleted.", 204
    else:
        return f"No reservation found with id {item_id}.", 404


@api_bp.route('/user_info', methods=['GET'])
@login_required
def get_user_info():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        UserInfo = User.query.filter_by(user_id=session['current_user_id']).first()
        return jsonify({"user_id": UserInfo.user_id,
                        "user_name": UserInfo.user_name,
                        "phone": UserInfo.phone,
                        "email": UserInfo.email,
                        "department": UserInfo.department})


@api_bp.route('/update_user_info', methods=['POST'])
@login_required
def update_user_info():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        data = request.json
        UserInfo = User.query.filter_by(user_id=session['current_user_id']).first()
        UserInfo.user_name = data['user_name']
        UserInfo.phone = data['phone']
        UserInfo.email = data['email']
        UserInfo.department = data['department']
        db.session.commit()
        return jsonify({"message": "信息更新成功"})


@api_bp.route('/get_user_role', methods=['GET'])
@login_required
def get_user_role():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        UserInfo = User.query.filter_by(user_id=session['current_user_id']).first()
        role = UserInfo.permission  # 0,1,2
        status = UserInfo.status  # 0,1
        return jsonify({"role": role, "status": status})


@api_bp.route('/get_user_status', methods=['GET'])
def get_user_status():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        UserInfo = User.query.filter_by(user_id=session['current_user_id']).first()
        return jsonify({"status": UserInfo.status})
    else:
        return jsonify({"status": False})


@api_bp.route('/admin_get_room_info', methods=['GET'])
@login_required
def admin_get_room_info():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        current_user = User.query.filter_by(user_id=session['current_user_id']).first()
        if current_user.permission > 0:
            admin_room_data_dict = {
                "columns": ["會議室号", "會議室"],
                "data": []}
            RoomsInfo = Room.query.all()
            for RoomInfo in RoomsInfo:
                admin_room_data_dict['data'].append({"room_id": RoomInfo.room_id, "room_name": RoomInfo.room_en_name,
                                                     "open": "否" if RoomInfo.open == 1 else "是",
                                                     "ope_user_permission": "superadmin" if current_user.permission == 2 else "admin"})
            return jsonify(admin_room_data_dict)
        else:
            return jsonify({"message": "用戶沒有權限"}), 201
    else:
        return jsonify({"message": "用戶沒有發現"}), 404


@api_bp.route('/admin_get_user_info', methods=['GET'])
@login_required
def admin_get_user_info():
    if 'current_user_id' in session and session['current_user_id'] is not None:
        current_user = User.query.filter_by(user_id=session['current_user_id']).first()

        if current_user.status == 0:
            return jsonify({"message": "您的账号没有激活，请联系管理员！"}), 500

        if current_user.permission == 1:
            admin_user_data_dict = {
                "columns": ["部门", "工号", "姓名", "电话", "邮箱"],
                "data": []}
            UsersInfo = User.query.filter_by(permission=0).all()
            for UserInfo in UsersInfo:
                if UserInfo.user_id != session['current_user_id']:
                    admin_user_data_dict['data'].append({"user_id": UserInfo.user_id, "user_name": UserInfo.user_name,
                                                         "phone": UserInfo.phone, "email": UserInfo.email,
                                                         "department": UserInfo.department,
                                                         "status": "可用" if UserInfo.status == 1 else "不可用",
                                                         "permission": "user", "opeUser_permission": "admin"})
            return jsonify(admin_user_data_dict)
        elif current_user.permission == 2:
            admin_user_data_dict = {
                "columns": ["部门", "工号", "姓名", "电话", "邮箱"],
                "data": []}
            UsersInfo = User.query.filter(or_(User.permission == 1, User.permission == 0)).all()
            for UserInfo in UsersInfo:
                if UserInfo.user_id != session['current_user_id']:
                    admin_user_data_dict['data'].append({"user_id": UserInfo.user_id, "user_name": UserInfo.user_name,
                                                         "phone": UserInfo.phone, "email": UserInfo.email,
                                                         "department": UserInfo.department,
                                                         "status": "可用" if UserInfo.status == 1 else "不可用",
                                                         "permission": "user" if UserInfo.permission == 0 else "admin",
                                                         "ope_user_permission": "superadmin"})
            return jsonify(admin_user_data_dict)
        else:
            return jsonify({"message": "您沒有權限操作！"}), 500
    else:
        return jsonify({"message": "用戶沒有不存在"}), 404


@api_bp.route('/room/<string:room_id>', methods=['PUT'])
@login_required
def update_room(room_id):
    updatedData = request.json
    RoomInfo = Room.query.filter_by(room_id=room_id).first()
    RoomInfo.room_en_name = updatedData['room_name']
    db.session.commit()
    return jsonify({"message": "數據更新成功"}), 200


@api_bp.route('/room/<string:room_id>', methods=['DELETE'])
@login_required
def delete_room(room_id):
    RoomInfo = Room.query.filter_by(room_id=room_id).first()
    Reservations = Reservation.query.filter_by(room_id=room_id).all()
    for reservation in Reservations:
        db.session.delete(reservation)
    db.session.delete(RoomInfo)
    db.session.commit()
    return 'success', 204


@api_bp.route('/admin_update_room', methods=['POST'])
@login_required
def update_room_open():
    updatedData = request.json
    RoomInfo = Room.query.filter_by(room_id=updatedData['room_id']).first()
    RoomInfo.open = 0 if updatedData['open'] == "是" else 1
    db.session.commit()
    return 'success', 204


@api_bp.route('/new_room', methods=['POST'])
@login_required
def create_new_room():
    updatedData = request.json
    new_room = Room(
        room_id=updatedData['room_id'],
        room_en_name=updatedData['room_en_name'],
        open=0 if updatedData['open'] == '是' else 1,
        unable="all"
    )

    try:
        db.session.add(new_room)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "會議室已經存在"}), 500

    return 'success', 204


@api_bp.route('/user/<string:user_id>', methods=['PUT'])
@login_required
def update_user(user_id):
    updatedData = request.json
    UserInfo = User.query.filter_by(user_id=user_id).first()
    UserInfo.user_name = updatedData['user_name']
    UserInfo.phone = updatedData['phone']
    UserInfo.email = updatedData['email']
    UserInfo.department = updatedData['department']

    if updatedData['permission_name'] == 'user':
        UserInfo.permission = 0
    elif updatedData['permission_name'] == 'admin':
        UserInfo.permission = 1
    db.session.commit()
    return jsonify({"message": "數據更新成功"}), 200


@api_bp.route('/user/<string:user_id>', methods=['DELETE'])
@login_required
def delete_user(user_id):
    UserInfo = User.query.filter_by(user_id=user_id).first()
    ReservationInfo = Reservation.query.filter_by(reserve_user_id=user_id).all()
    for reservation in ReservationInfo:
        db.session.delete(reservation)
    db.session.delete(UserInfo)
    db.session.commit()
    return 'success', 204


@api_bp.route('/admin_update_user', methods=['POST'])
@login_required
def admin_update_user():
    updatedData = request.json
    UserInfo = User.query.filter_by(user_id=updatedData['user_id']).first()
    UserInfo.status = 0 if updatedData['user_status'] == "不可用" else 1
    if updatedData['user_status'] == "不可用":
        UserInfo.permission = 0
    db.session.commit()
    return jsonify({"message": "數據更新成功"}), 200


@api_bp.route('/changePassword', methods=['POST'])
@login_required
def user_change_password():
    data = request.json
    oPass = data['oPass']
    nPass = data['nPass']
    nCPass = data['nCPass']

    if nPass != nCPass:
        return jsonify({"message": "新密码与确认密码不一致"}), 500

    current_user = db.session.get(User, session['current_user_id'])
    if current_user:
        get_password = current_user.password
        if check_password_hash(get_password, oPass):
            hashed_password = generate_password_hash(nPass, method='pbkdf2:sha256')
            current_user.password = hashed_password
            try:
                db.session.commit()
                return 'success', 204
            except Exception as e:
                db.session.rollback()
                return jsonify({"message": "发生错误，请重试！"}), 500
        else:
            return jsonify({"message": "原密码错误！"}), 500
    else:
        return jsonify({"message": "用户获取错误，请重试！"}), 500

@api_bp.route('/current_user_id')
@login_required
def get_current_user_id():
    if 'current_user_id' in session:
        return jsonify({'user_id': session['current_user_id']})
    else:
        return jsonify({'user_id': None})
