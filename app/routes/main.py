from flask import Blueprint, render_template, request, session, jsonify, redirect, url_for
from flask_login import login_required, current_user

from app import db
from app.models import User, Information
from sqlalchemy import or_

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return redirect(url_for('main.billboard'))


@main_bp.route('/billboard')
def billboard():
    return render_template('billboard.html')


@main_bp.route('/home')
@login_required
def home():
    current_user_id = None
    if 'current_user_id' in session and session['current_user_id'] is not None:
        current_user_id = session['current_user_id']
    exist_user = User.query.filter_by(user_id=current_user_id).first()
    return render_template('home.html', user=exist_user)


@main_bp.route('/feedback', methods=['GET', 'POST'])
@login_required
def feedback():
    from app.models import Information
    from datetime import datetime

    if request.method == 'POST':
        user_id = None
        if 'current_user_id' in session and session['current_user_id'] is not None:
            user_id = session['current_user_id']
        info = request.form['info']
        feedback_type = request.form.get('type', 0)

        if user_id and info:
            new_feedback = Information(
                time=datetime.utcnow().date(),
                user_id=user_id,
                info=info,
                type=int(feedback_type),
                solved=0
            )
            db.session.add(new_feedback)
            db.session.commit()
            return jsonify({'status': 'success', 'message': '反饋成功'}), 200
        else:
            return jsonify({'status': 'error', 'message': '数据不完整'}), 500

    return render_template('feedback.html')


@main_bp.route('/user')
@login_required
def user():
    return render_template('user.html')


@main_bp.route('/booking')
@login_required
def booking():
    return render_template('index.html')


@main_bp.route('/test')
def test():
    return render_template('test.html')


@main_bp.route('/linshi')
def linshi():
    return render_template('linshi.html')


@main_bp.route('/forget')
def forget():
    return render_template('forget.html')