# 临时测试脚本（新建test_models.py，执行后删除）
from flask import Flask
from models import init_db, db

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'  # 用sqlite临时测试
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

init_db(app)

# 验证表创建
with app.app_context():
    from models import DetectionHistory, User
    # 检查DetectionHistory表字段
    cols = [c.name for c in DetectionHistory.__table__.columns]
    assert 'updated_at' in cols, "updated_at字段未创建"
    assert 'user_id' in cols, "user_id字段存在"
    print("✅ models.py修改验证通过，历史记录表字段完整")