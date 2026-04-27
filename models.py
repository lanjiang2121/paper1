from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import bcrypt

db = SQLAlchemy()

# 用户表
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))


# 检测历史表
class DetectionHistory(db.Model):
    __tablename__ = 'detection_histories'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    detection_type = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    result = db.Column(db.String(20), nullable=False)
    probability = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('histories', lazy='select', cascade='all, delete-orphan'))


# 用户自定义关键词表（黑白名单）
class UserKeyword(db.Model):
    __tablename__ = 'user_keywords'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    keyword = db.Column(db.String(100), nullable=False)
    keyword_type = db.Column(db.String(10), nullable=False)  # 'black' 或 'white'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'keyword', 'keyword_type', name='unique_user_keyword_type'),
    )

    user = db.relationship('User', backref=db.backref('keywords', lazy='select', cascade='all, delete-orphan'))


def init_db(app):
    db.init_app(app)
    with app.app_context():
        db.create_all()
    print("数据库初始化完成！检测历史表、用户关键词表已就绪")