import flask_login

from app import db
from flask_login import UserMixin
from datetime import datetime


# 定义用户表模型
class User(db.Model, flask_login.UserMixin):
    __tablename__ = 'Users'

    user_id = db.Column(db.String(50), primary_key=True)  # 工号，主键
    password = db.Column(db.String(128), nullable=False)  # 加密后的密码
    user_name = db.Column(db.String(100), nullable=False)  # 用户名
    email = db.Column(db.String(120), nullable=False)  # 邮箱，唯一且不为空
    phone = db.Column(db.String(20), nullable=False)  # 手机号，不为空
    status = db.Column(db.Integer, default=0)  # 状态，0表示待审核，1表示可用
    department = db.Column(db.String)  # 部门
    permission = db.Column(db.Integer, default=0)  # 权限，0表示普通用户，1表示管理员, 2表示超级管理员
    normal_report_count = db.Column(db.Integer, default=0)  # 一般举报计数
    severe_report_count = db.Column(db.Integer, default=0)  # 恶劣举报计数
    is_banned = db.Column(db.Integer, default=0)  # 是否被封禁: 0-正常, 1-封禁
    last_report_notification = db.Column(db.DateTime, nullable=True)  # 上次收到举报通知的时间

    def __repr__(self):
        return f'<User {self.user_id} {self.user_name} {self.email} {self.phone} {self.department} ' \
               f'{self.status} {self.permission}>'

    def get_id(self):
        return self.user_id


# 定义会议室表模型
class Room(db.Model):
    __tablename__ = 'Rooms'

    room_id = db.Column(db.String, primary_key=True)  # 主键
    room_en_name = db.Column(db.String, nullable=False)  # 英文名称，不为空
    room_ch_name = db.Column(db.String)  # 中文名
    unable = db.Column(db.String)  # 可以存储多个user_id，以逗号分隔或用其他格式
    open = db.Column(db.Integer, default=0)  # 0表示只有管理员可操作

    def __repr__(self):
        return f'<User {self.room_id} {self.room_en_name} {self.unable}>'


# 定义预订表模型
class Reservation(db.Model):
    __tablename__ = 'Reservations'

    reserve_id = db.Column(db.Integer, primary_key=True, autoincrement=True)  # 自增主键
    room_id = db.Column(db.String, db.ForeignKey('Rooms.room_id'), nullable=False)
    reserve_user_id = db.Column(db.String, db.ForeignKey('Users.user_id'), nullable=False)
    date = db.Column(db.Date, nullable=False)  # 可以用日期类型
    start_time = db.Column(db.Time, nullable=False)  # 这里可以换成时间类型
    end_time = db.Column(db.Time, nullable=False)  # 这里可以换成时间类型
    category = db.Column(db.String)  # 内会/外会
    item = db.Column(db.Text, nullable=False)  # 内容
    number_of_people = db.Column(db.Integer)
    department = db.Column(db.String)  # 可以存储多个字符串的子表

    def __repr__(self):
        return f'<User {self.room_id} {self.reserve_user_id} {self.date} {self.start_time}-{self.end_time} ' \
               f'{self.category} {self.item}>'

# 定义反馈表
class Information(db.Model):
    __tablename__ = 'InfoFeedback'

    info_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    time = db.Column(db.Date, nullable=False)
    user_id = db.Column(db.String, db.ForeignKey('Users.user_id'), nullable=False)
    info = db.Column(db.String, nullable=False)
    type = db.Column(db.Integer, default=0)
    solved = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f'<User {self.info_id} {self.time} {self.user_id} {self.info} {self.type}>'

# 定义通知表模型
class Notice(db.Model):
    __tablename__ = 'Notices'

    notice_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)  # 通知标题
    content = db.Column(db.Text, nullable=False)  # 通知内容
    start_date = db.Column(db.Date, nullable=False)  # 通知开始日期
    end_date = db.Column(db.Date, nullable=False)  # 通知结束日期
    create_time = db.Column(db.DateTime, default=datetime.utcnow)  # 创建时间
    user_id = db.Column(db.String(50), db.ForeignKey('Users.user_id'), nullable=False)  # 创建者

    def __repr__(self):
        return f'<Notice {self.notice_id} {self.title} {self.start_date}-{self.end_date}>'

# 定义举报表模型
class Report(db.Model):
    __tablename__ = 'Reports'

    report_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reporter_id = db.Column(db.String(50), db.ForeignKey('Users.user_id'), nullable=False)  # 举报人ID
    reported_user_id = db.Column(db.String(50), db.ForeignKey('Users.user_id'), nullable=False)  # 被举报人ID
    reservation_id = db.Column(db.Integer, db.ForeignKey('Reservations.reserve_id'), nullable=True)  # 关联的预约ID
    report_type = db.Column(db.Integer, nullable=False)  # 举报类型: 0-一般举报, 1-恶劣举报
    content = db.Column(db.Text, nullable=False)  # 举报内容
    report_time = db.Column(db.DateTime, default=datetime.utcnow)  # 举报时间
    status = db.Column(db.Integer, default=0)  # 处理状态: 0-未处理, 1-已处理
    severity_count = db.Column(db.Integer, default=0)  # 严重程度计数

    def __repr__(self):
        return f'<Report {self.report_id} {self.reporter_id}->{self.reported_user_id} {self.report_type}>'