from flask import Flask, request, jsonify, render_template, session
import imaplib
import email
from email.header import decode_header
import traceback
import os
import ssl
import re
import socket
from models import db, User, DetectionHistory, UserKeyword, init_db
import bcrypt

imaplib.Commands['ID'] = ('AUTH', 'SELECTED')
from email_predict import predict_single_email_optimized

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///data.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-123456'

init_db(app)

MODEL_PATH = "E:/paper1/spam_email_model.pkl"
VECTORIZER_PATH = "E:/paper1/tfidf_vectorizer.pkl"


# ========== 通用工具函数 ==========
def decode_str(s):
    if not s:
        return ""
    decoded_parts = []
    for part, charset in decode_header(s):
        if isinstance(part, bytes):
            if charset:
                try:
                    decoded_parts.append(part.decode(charset))
                except (UnicodeDecodeError, LookupError):
                    decoded_parts.append(part.decode('utf-8', errors='ignore'))
            else:
                decoded_parts.append(part.decode('utf-8', errors='ignore'))
        else:
            decoded_parts.append(part)
    return ''.join(decoded_parts)


def get_email_text(msg):
    text_content = ""
    html_content = ""
    for part in msg.walk():
        if part.get_content_maintype() == 'text':
            charset = part.get_content_charset() or 'utf-8'
            try:
                payload = part.get_payload(decode=True)
                if payload:
                    decoded = payload.decode(charset, errors='ignore')
                    if part.get_content_subtype() == 'plain':
                        text_content += decoded + "\n"
                    elif part.get_content_subtype() == 'html':
                        html_content += decoded + "\n"
            except Exception:
                continue
    if text_content.strip():
        return text_content.strip()
    elif html_content.strip():
        clean_text = re.sub(r'<style.*?>.*?</style>', '', html_content, flags=re.IGNORECASE | re.DOTALL)
        clean_text = re.sub(r'<script.*?>.*?</script>', '', clean_text, flags=re.IGNORECASE | re.DOTALL)
        clean_text = re.sub(r'<[^>]+>', ' ', clean_text)
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        return clean_text
    return ""


def save_detection_history(user_id, detection_type, content, result, probability):
    try:
        history = DetectionHistory(
            user_id=user_id,
            detection_type=detection_type,
            content=content[:500],
            result=result,
            probability=probability
        )
        db.session.add(history)
        db.session.commit()
        return True
    except Exception as e:
        print(f"保存历史记录失败：{e}")
        db.session.rollback()
        return False


# ========== 用户注册/登录 ==========
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    if not all([username, email, password]):
        return jsonify({'error': '用户名、邮箱、密码不能为空'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': '用户名已存在'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'error': '邮箱已存在'}), 400
    new_user = User(username=username, email=email)
    new_user.set_password(password)
    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({
            'success': True,
            'msg': '注册成功',
            'user_id': new_user.id,
            'username': new_user.username
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'注册失败：{str(e)}'}), 500


@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    login_account = data.get('account')
    password = data.get('password')
    if not all([login_account, password]):
        return jsonify({'error': '账号、密码不能为空'}), 400
    user = User.query.filter(
        (User.username == login_account) | (User.email == login_account)
    ).first()
    if not user or not user.check_password(password):
        return jsonify({'error': '账号或密码错误'}), 401
    session['user_id'] = user.id
    session['username'] = user.username
    session['is_admin'] = user.is_admin
    return jsonify({
        'success': True,
        'msg': '登录成功',
        'user_info': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'is_admin': user.is_admin
        }
    }), 200


@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True}), 200


# ========== 历史记录 ==========
@app.route('/api/history', methods=['GET'])
def get_history():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': '请先登录'}), 401
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    pagination = DetectionHistory.query.filter_by(user_id=user_id)\
        .order_by(DetectionHistory.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    history_list = []
    for h in pagination.items:
        history_list.append({
            'id': h.id,
            'detection_type': h.detection_type,
            'content': h.content,
            'result': h.result,
            'probability': h.probability,
            'created_at': h.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    return jsonify({
        'success': True,
        'data': history_list,
        'total': pagination.total,
        'page': page,
        'per_page': per_page
    }), 200


# ========== 管理员接口 ==========
def admin_required():
    if not session.get('user_id') or not session.get('is_admin'):
        return jsonify({'error': '需要管理员权限'}), 403
    return None


@app.route('/api/admin/users', methods=['GET'])
def admin_get_users():
    error = admin_required()
    if error:
        return error
    users = User.query.order_by(User.created_at.desc()).all()
    user_list = []
    for u in users:
        user_list.append({
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'is_admin': u.is_admin,
            'created_at': u.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    return jsonify({'success': True, 'data': user_list}), 200


@app.route('/api/admin/user/<int:user_id>/reset-password', methods=['POST'])
def admin_reset_password(user_id):
    error = admin_required()
    if error:
        return error
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    user.set_password("123456")
    try:
        db.session.commit()
        return jsonify({'success': True, 'msg': f'用户 {user.username} 的密码已重置为 123456'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/admin/user/<int:user_id>', methods=['DELETE'])
def admin_delete_user(user_id):
    error = admin_required()
    if error:
        return error
    if user_id == session.get('user_id'):
        return jsonify({'error': '不能删除自己'}), 400
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    try:
        db.session.delete(user)
        db.session.commit()
        return jsonify({'success': True, 'msg': f'用户 {user.username} 已删除'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ========== 用户自定义关键词接口 ==========
@app.route('/api/keywords', methods=['GET'])
def get_keywords():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': '请先登录'}), 401
    keywords = UserKeyword.query.filter_by(user_id=user_id).order_by(UserKeyword.created_at.desc()).all()
    blacklist = [kw.keyword for kw in keywords if kw.keyword_type == 'black']
    whitelist = [kw.keyword for kw in keywords if kw.keyword_type == 'white']
    return jsonify({
        'success': True,
        'data': {
            'blacklist': blacklist,
            'whitelist': whitelist,
            'all': [{'id': kw.id, 'keyword': kw.keyword, 'type': kw.keyword_type, 'created_at': kw.created_at.strftime('%Y-%m-%d %H:%M:%S')} for kw in keywords]
        }
    }), 200


@app.route('/api/keywords', methods=['POST'])
def add_keyword():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': '请先登录'}), 401
    data = request.json
    keyword = data.get('keyword', '').strip()
    keyword_type = data.get('type', '').strip()
    if not keyword or keyword_type not in ['black', 'white']:
        return jsonify({'error': '参数错误：关键词和类型必填，类型为 black 或 white'}), 400

    # 检查是否已存在
    existing = UserKeyword.query.filter_by(user_id=user_id, keyword=keyword, keyword_type=keyword_type).first()
    if existing:
        return jsonify({'error': '该关键词已存在'}), 400

    new_kw = UserKeyword(user_id=user_id, keyword=keyword, keyword_type=keyword_type)
    try:
        db.session.add(new_kw)
        db.session.commit()
        return jsonify({'success': True, 'msg': '添加成功'}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/keywords/<int:keyword_id>', methods=['DELETE'])
def delete_keyword(keyword_id):
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': '请先登录'}), 401
    kw = UserKeyword.query.filter_by(id=keyword_id, user_id=user_id).first()
    if not kw:
        return jsonify({'error': '关键词不存在或无权限'}), 404
    try:
        db.session.delete(kw)
        db.session.commit()
        return jsonify({'success': True, 'msg': '删除成功'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ========== 页面路由 ==========
@app.route('/')
def index():
    return render_template('index.html')


# ========== 文本预测接口（整合用户自定义名单） ==========
def get_user_keywords(user_id):
    """获取用户的黑白名单词语列表"""
    if not user_id:
        return [], []
    keywords = UserKeyword.query.filter_by(user_id=user_id).all()
    blacklist = [kw.keyword for kw in keywords if kw.keyword_type == 'black']
    whitelist = [kw.keyword for kw in keywords if kw.keyword_type == 'white']
    return blacklist, whitelist


@app.route('/api/predict_text', methods=['POST'])
def predict_text():
    data = request.json
    content = data.get('content', '')
    if not content:
        return jsonify({'error': '邮件内容不能为空'})
    try:
        user_id = session.get('user_id')
        # 获取用户自定义名单
        user_blacklist, user_whitelist = get_user_keywords(user_id)

        # 调用预测函数，传入自定义名单
        from email_predict import predict_single_email_optimized
        result, prob = predict_single_email_optimized(
            content, MODEL_PATH, VECTORIZER_PATH,
            extra_blacklist=user_blacklist,
            extra_whitelist=user_whitelist
        )

        if user_id:
            save_detection_history(
                user_id=user_id,
                detection_type='文本直测',
                content=content,
                result=result,
                probability=prob
            )
        return jsonify({'result': result, 'probability': prob})
    except Exception as e:
        return jsonify({'error': str(e)})


# ========== 163邮箱拉取+预测接口（整合用户自定义名单） ==========
@app.route('/api/fetch_163', methods=['POST'])
def fetch_163():
    data = request.json
    num_emails = min(int(data.get('count', 3)), 20)
    email_user = "lanjiang721@163.com"
    email_pass = "GBQq6BvPsGL23VpW"
    results = []
    mail = None
    user_id = session.get('user_id')
    user_blacklist, user_whitelist = get_user_keywords(user_id)

    try:
        context = ssl.create_default_context()
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        context.set_ciphers('DEFAULT:@SECLEVEL=1')
        mail = imaplib.IMAP4_SSL(
            host="imap.163.com",
            port=993,
            ssl_context=context,
            timeout=30
        )
        try:
            mail.login(email_user, email_pass)
        except imaplib.IMAP4.error as e:
            err_msg = str(e).lower()
            if "authentication failed" in err_msg or "password error" in err_msg:
                return jsonify({'error': '登录失败：请检查163邮箱IMAP授权码是否正确'})
            elif "account locked" in err_msg:
                return jsonify({'error': '账号被锁定：请登录163邮箱解除限制'})
            else:
                return jsonify({'error': f'登录失败：{str(e)}'})
        try:
            mail._simple_command('ID', '("name" "foxmail" "version" "7.2")')
        except Exception:
            pass
        status, select_info = mail.select("INBOX", readonly=True)
        if status != "OK":
            error_msg = select_info[0].decode('utf-8', errors='ignore') if select_info else "未知原因"
            return jsonify({'error': f'打开收件箱失败：{error_msg}'})
        status, messages = mail.search(None, "ALL")
        if status != "OK":
            return jsonify({'error': f'搜索邮件失败：{messages}'})
        mail_ids = messages[0].split()
        if not mail_ids:
            return jsonify({'success': True, 'data': [], 'msg': '收件箱暂无邮件'})
        fetch_count = min(num_emails, len(mail_ids))
        latest_ids = mail_ids[-fetch_count:]
        latest_ids.reverse()

        for mail_id in latest_ids:
            try:
                res, msg_data = mail.fetch(mail_id, "(RFC822)")
                if res != "OK":
                    continue
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        subject = decode_str(msg.get("Subject", "无主题"))
                        sender = decode_str(msg.get("From", "未知发件人"))
                        body = get_email_text(msg)
                        full_text = f"{subject}\n{sender}\n{body}"

                        pred_res, pred_prob = predict_single_email_optimized(
                            full_text, MODEL_PATH, VECTORIZER_PATH,
                            extra_blacklist=user_blacklist,
                            extra_whitelist=user_whitelist
                        )
                        results.append({
                            'subject': subject,
                            'sender': sender,
                            'content_preview': body[:100] + '...' if len(body) > 100 else body,
                            'result': pred_res,
                            'probability': pred_prob
                        })
                        if user_id:
                            save_detection_history(
                                user_id=user_id,
                                detection_type='163邮箱联动',
                                content=subject,
                                result=pred_res,
                                probability=pred_prob
                            )
            except Exception:
                continue
        return jsonify({
            'success': True,
            'data': results,
            'msg': f'成功拉取{len(results)}封邮件'
        })
    except socket.timeout:
        return jsonify({'error': '连接超时：请检查网络或163邮箱IMAP服务状态'})
    except ssl.SSLError as e:
        return jsonify({'error': f'SSL连接错误：{str(e)}'})
    except imaplib.IMAP4.error as e:
        return jsonify({'error': f'IMAP协议错误：{str(e)}'})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'系统异常：{str(e)}'})
    finally:
        if mail is not None:
            try:
                mail.logout()
            except:
                pass


if __name__ == '__main__':
    app.run(debug=True, port=5000, host='127.0.0.1')