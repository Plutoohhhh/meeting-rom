from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, session, app
from flask_login import login_required
from sqlalchemy import or_, and_, desc
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

from app import db
from app.models import User, Room, Reservation, Information, Report

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/admin')
@login_required
def admin():
    return render_template('admin.html')


@admin_bp.route('/admin/view_feedback', methods=['GET', 'POST'])
@login_required
def admin_view_feedback():
    current_user_id = None
    if 'current_user_id' in session and session['current_user_id'] is not None:
        current_user_id = session['current_user_id']
    exist_user = User.query.filter_by(user_id=current_user_id).first()

    if request.method == 'POST':
        query = Information.query
        user_id = current_user_id if exist_user.permission == 0 else request.form.get('user_id')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        solved = request.form.get('solved')

        # 根据条件动态过滤
        if user_id:
            query = query.filter_by(user_id=user_id)
        if start_date and end_date:
            query = query.filter(Information.time.between(start_date, end_date))
        if solved:
            query = query.filter_by(solved=int(solved))

        feedbacks = query.all()
        return render_template('feedback_view.html', feedbacks=feedbacks,
                               user_id=user_id, start_date=start_date,
                               end_date=end_date, solved=solved)
    else:
        if exist_user.permission == 0:
            feedbacks = Information.query.filter_by(user_id=current_user_id).all()
        else:
            feedbacks = Information.query.all()
        return render_template('feedback_view.html', feedbacks=feedbacks)


@admin_bp.route('/solve/<int:info_id>', methods=['POST'])
@login_required
def solve(info_id):
    feedback = Information.query.get_or_404(info_id)
    feedback.solved = 1  # 将反馈标记为"已解决"
    db.session.commit()
    flash(f'反馈 {info_id} 已标记为已解决！')
    return redirect(url_for('admin.admin_view_feedback'))


@admin_bp.route('/room_admin')
@login_required
def room_admin():
    return render_template('room_admin.html')


@admin_bp.route('/admin/changePassword', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        admin_id = request.form['aduser_id']
        admin_password = request.form.get('adpassword')
        user_id = request.form.get('user_id')
        new_password = request.form.get('new_password')

        admin_user = db.session.get(User, admin_id)
        if admin_user and admin_user.permission == 2:
            get_password = admin_user.password
            if check_password_hash(get_password, admin_password):
                pass
            else:
                return jsonify({"error": "管理员密码错误"}), 404
        else:
            return jsonify({"error": "管理员不存在"}), 404

        hashed_password = generate_password_hash(new_password, method='pbkdf2:sha256')
        existing_user = db.session.get(User, user_id)

        if existing_user:
            existing_user.password = hashed_password
            db.session.commit()
            return jsonify({"message": "密码修改成功"}), 200
        else:
            return jsonify({"error": "用户不存在"}), 404

    return render_template('password.html')


# 在admin.py中添加以下路由
@admin_bp.route('/report', methods=['GET', 'POST'])
@login_required
def report():
    print("报告路由被访问")
    if request.method == 'POST':
        try:
            # 获取当前用户ID
            reporter_id = session.get('current_user_id')

            # 检查请求内容类型
            if request.is_json:
                print("请求是JSON格式")
                data = request.get_json()
                reported_user_id = data.get('reported_user_id')
                reservation_id = data.get('reservation_id')
                report_type = int(data.get('report_type'))
                content = data.get('content')
            else:
                print("请求是表单格式")
                reported_user_id = request.form.get('reported_user_id')
                reservation_id = request.form.get('reservation_id')
                report_type = int(request.form.get('report_type'))
                content = request.form.get('content')

            # 检查是否尝试自我举报
            if reporter_id == reported_user_id:
                print("不允许自我举报")
                if request.is_json:
                    return jsonify({'error': '不允许自我举报'}), 400
                else:
                    flash('不允许自我举报')
                    return redirect(url_for('main.home'))

            # 检查用户ID是否有效
            if not reported_user_id or reported_user_id == 'undefined' or reported_user_id == 'null':
                print("被举报用户ID无效")
                if request.is_json:
                    return jsonify({'error': '被举报用户ID无效'}), 400
                else:
                    flash('被举报用户ID无效')
                    return redirect(url_for('main.home'))

            # 新增：检查会议是否已开始（允许举报过去和当前会议）
            if reservation_id:
                reservation = Reservation.query.get(reservation_id)
                # 改为：
                if isinstance(reservation.start_time, str):
                    # 如果 start_time 是字符串，需要解析
                    meeting_start_time = datetime.combine(
                        reservation.date,
                        datetime.strptime(reservation.start_time, '%H:%M').time()
                    )
                else:
                    # 如果 start_time 已经是 time 对象，直接使用
                    meeting_start_time = datetime.combine(
                        reservation.date,
                        reservation.start_time
                    )

                    # 如果会议尚未开始，不允许举报
                    if datetime.now() < meeting_start_time:
                        if request.is_json:
                            return jsonify({'error': '会议尚未开始，不能举报'}), 400
                        else:
                            flash('会议尚未开始，不能举报')
                            return redirect(url_for('main.home'))

            # 获取被举报用户
            reported_user = User.query.get(reported_user_id)
            print(f"查询到的被举报用户: {reported_user}")

            if not reported_user:
                print("被举报用户不存在")
                if request.is_json:
                    return jsonify({'error': '被举报用户不存在'}), 404
                else:
                    flash('被举报用户不存在')
                    return redirect(url_for('main.home'))

            # 检查内容长度
            if content and len(content) > 200:
                print("举报内容过长")
                if request.is_json:
                    return jsonify({'error': '举报内容不能超过200字'}), 400
                else:
                    flash('举报内容不能超过200字')
                    return redirect(url_for('main.home'))

            # 检查用户对象是否有举报计数属性
            if not hasattr(reported_user, 'normal_report_count'):
                reported_user.normal_report_count = 0
            if not hasattr(reported_user, 'severe_report_count'):
                reported_user.severe_report_count = 0

            # 创建举报记录
            new_report = Report(
                reporter_id=reporter_id,
                reported_user_id=reported_user_id,
                reservation_id=reservation_id if reservation_id else None,
                report_type=report_type,
                content=content
            )

            db.session.add(new_report)

            # 更新被举报用户的举报计数
            if report_type == 0:  # 一般举报
                reported_user.normal_report_count += 1
            else:  # 恶劣举报
                reported_user.severe_report_count += 1

            db.session.commit()

            # 根据请求类型返回响应
            if request.is_json:
                return jsonify({'message': '举报已提交，管理员会尽快处理。'}), 200
            else:
                flash('举报已提交，管理员会尽快处理。')
                return redirect(url_for('main.home'))

        except Exception as e:
            db.session.rollback()
            app.logger.error(f"举报提交错误: {str(e)}")

            if request.is_json:
                return jsonify({'error': f'举报提交失败: {str(e)}'}), 500
            else:
                flash(f'举报提交失败: {str(e)}')
                return redirect(url_for('main.home'))

    # GET请求时显示举报表单
    reservation_id = request.args.get('reservation_id')
    reported_user_id = request.args.get('reported_user_id')

    return render_template('report_form.html',
                           reservation_id=reservation_id,
                           reported_user_id=reported_user_id)


@admin_bp.route('/check_reports')
@login_required
def check_reports():
    """检查当前用户是否有未读的举报通知（7天内）"""
    user_id = session.get('current_user_id')
    user = User.query.get(user_id)

    # 检查用户是否被封禁
    if user.is_banned:
        return jsonify({'banned': True, 'message': '您的账号已被封禁，请联系管理员。'})

    # 检查是否有新的举报通知（7天内）
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_reports = Report.query.filter(
        Report.reported_user_id == user_id,
        Report.report_time > seven_days_ago
    ).all()

    # 更新最后通知时间
    user.last_report_notification = datetime.utcnow()
    db.session.commit()

    if recent_reports:
        reports_data = []
        for report in recent_reports:
            reports_data.append({
                'report_type': '一般举报' if report.report_type == 0 else '恶劣举报',
                'content': report.content,
                'time': report.report_time.strftime('%Y-%m-%d %H:%M')
                # 注意：我们不返回举报人信息以保护隐私
            })

        return jsonify({'has_reports': True, 'reports': reports_data})

    return jsonify({'has_reports': False})


@admin_bp.route('/admin/user_reports/<user_id>')
@login_required
def user_reports(user_id):
    """查看指定用户的举报记录"""
    # 权限检查
    current_user_id = session.get('current_user_id')
    current_user = User.query.get(current_user_id)

    if current_user.permission < 1:
        flash('您没有权限查看此页面。')
        return redirect(url_for('main.home'))

    user = User.query.get_or_404(user_id)
    reports = Report.query.filter_by(reported_user_id=user_id).order_by(desc(Report.report_time)).all()

    return render_template('user_reports.html', user=user, reports=reports)


@admin_bp.route('/admin/ban_user/<user_id>', methods=['POST'])
@login_required
def ban_user(user_id):
    """封禁用户"""
    # 权限检查
    current_user_id = session.get('current_user_id')
    current_user = User.query.get(current_user_id)

    if current_user.permission < 1:
        return jsonify({'error': '没有权限执行此操作'}), 403

    user = User.query.get_or_404(user_id)
    user.is_banned = 1
    db.session.commit()

    flash(f'用户 {user.user_name} 已被封禁。')
    return jsonify({'message': '用户已封禁'}), 200


@admin_bp.route('/admin/unban_user/<user_id>', methods=['POST'])
@login_required
def unban_user(user_id):
    """解封用户"""
    # 权限检查
    current_user_id = session.get('current_user_id')
    current_user = User.query.get(current_user_id)

    if current_user.permission < 1:
        return jsonify({'error': '没有权限执行此操作'}), 403

    user = User.query.get_or_404(user_id)
    user.is_banned = 0
    # 重置举报计数
    user.normal_report_count = 0
    user.severe_report_count = 0
    db.session.commit()

    flash(f'用户 {user.user_name} 已解封，举报计数已重置。')
    return jsonify({'message': '用户已解封'}), 200


@admin_bp.route('/api/admin_get_user_info')
@login_required
def admin_get_user_info():
    # 权限检查
    current_user_id = session.get('current_user_id')
    current_user = User.query.get(current_user_id)

    if current_user.permission < 1:
        return jsonify({'error': '没有权限查看此页面'}), 403

    users = User.query.all()
    data = []
    for user in users:
        user_data = {
            'department': user.department,
            'user_id': user.user_id,
            'user_name': user.user_name,
            'phone': user.phone,
            'email': user.email,
            'normal_report_count': user.normal_report_count,
            'severe_report_count': user.severe_report_count,
            'status': '可用' if user.status == 1 else '不可用',
            'permission': user.permission,
            'ope_user_permission': current_user.permission  # 当前操作者的权限
        }
        data.append(user_data)

    return jsonify({
        'columns': ['部门', '用户ID', '用户名', '电话', '邮箱', '一般举报', '恶劣举报', '状态'],
        'data': data
    })


@admin_bp.route('/admin/user_reports_data/<user_id>')
@login_required
def user_reports_data(user_id):
    """获取指定用户的举报记录数据（JSON格式）"""
    # 权限检查
    current_user_id = session.get('current_user_id')
    current_user = User.query.get(current_user_id)

    if current_user.permission < 1:
        return jsonify({'error': '没有权限查看此页面'}), 403

    user = User.query.get_or_404(user_id)
    reports = Report.query.filter_by(reported_user_id=user_id).order_by(desc(Report.report_time)).all()

    # 准备数据
    reports_data = []
    for report in reports:
        reporter = User.query.get(report.reporter_id)
        reports_data.append({
            'report_time': report.report_time.isoformat(),
            'report_type': report.report_type,
            'content': report.content,
            'reporter_name': reporter.user_name if reporter else '未知用户'
        })

    return jsonify({
        'user': {
            'user_name': user.user_name,
            'normal_report_count': user.normal_report_count,
            'severe_report_count': user.severe_report_count,
            'is_banned': user.is_banned
        },
        'reports': reports_data
    })
