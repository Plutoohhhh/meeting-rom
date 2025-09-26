from flask import render_template, request, jsonify, flash, redirect, url_for, Blueprint, session
from app import db
from app.models import  Notice
from datetime import datetime
from flask_login import login_required, current_user

notice_bp = Blueprint('notice', __name__)

@notice_bp.route('/notices')
@login_required
def notice_manegemant():
    if current_user.permission < 1:
        # 直接返回403状态码，不返回任何内容
        return '', 403

    notices = Notice.query.order_by(Notice.create_time.desc()).all()
    return render_template('notice_management.html', notices=notices)

@notice_bp.route('/add_notice',methods=['post'])
@login_required
def add_notice():
    if current_user.permission < 1:
        return jsonify({'succes':False,'message':'权限不足'})

    try:
        title = request.form.get('title')
        content = request.form.get('content')
        start_date = datetime.strptime(request.form.get('start_date'),'%Y-%m-%d').date()
        end_date = datetime.strptime(request.form.get('end_date'),'%Y-%m-%d').date()

        notice = Notice(
            title =title,
            content =content,
            start_date =start_date,
            end_date =end_date,
            user_id =current_user.user_id
        )

        db.session.add(notice)
        db.session.commit()

        return jsonify({'success':True,'message':'通知添加成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success':False,'message':'通知添加失败'})

@notice_bp.route('/delete_notice/<int:notice_id>',methods=['post'])
@login_required
def delect_notice(notice_id):
    if current_user.permission < 1 :
        return jsonify({'success':False,'message':'权限不足'})

    try:
        notice = Notice.query.get_or_404(notice_id)
        db.session.delete(notice)
        db.session.commit()

        return jsonify({'success':True,'message':'通知删除成功'})
    except Exception as e :
        db.session.rollback()
        return jsonify({'success':False,'message':f'通知删除失败{str(e)}'})

@notice_bp.route('/edit_notice/<int:notice_id>',methods=['post'])
@login_required
def update_notice(notice_id):
    if current_user.permission < 1:
        return jsonify({'succes':False,'message':'权限不足'})
    try:
        notice = Notice.query.get_or_404(notice_id)
        title = request.form.get('title')
        content = request.form.get('content')
        start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()

        notice.title = title
        notice.content = content
        notice.start_date = start_date
        notice.end_date = end_date

        db.session.commit()

        return jsonify({'success': True, 'message': '通知更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'})




@notice_bp.route('/get_active_notices')
def get_active_notices():
    try:
        today = datetime.now().date()
        notices = Notice.query.filter(
            Notice.start_date <= today,
            Notice.end_date >= today
        ).order_by(Notice.create_time.desc()).all()

        notices_list = []
        for notice in notices:
            notices_list.append({
                'title': notice.title,
                'content': notice.content,
                'start_date': notice.start_date.strftime('%Y-%m-%d'),
                'end_date': notice.end_date.strftime('%Y-%m-%d')
            })

        return jsonify(notices_list)
    except Exception as e:
        print(f"获取通知失败: {str(e)}")
        return jsonify([])

