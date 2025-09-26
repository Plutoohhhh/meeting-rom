from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()


def create_app(config_class='config.Config'):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # 设置用户加载器
    from app.models import User
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, user_id)

    # 注册蓝图
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.reservation import reservation_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.notice import notice_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(reservation_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(notice_bp)
    app.register_blueprint(api_bp, url_prefix='/api')

    # 创建数据库表
    with app.app_context():
        db.create_all()
        # 创建默认管理员用户
        from app.utils import create_admin_user
        create_admin_user()

    return app