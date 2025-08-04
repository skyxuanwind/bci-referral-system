#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from flask import Flask, request, jsonify, render_template, session, redirect, url_for, send_from_directory
from flask_cors import CORS
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta
import jwt
import os
import json
from functools import wraps
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading

app = Flask(__name__)
app.secret_key = 'bci_secret_key_2024'
JWT_SECRET = 'your-jwt-secret-key-here'  # JWT密鑰
CORS(app)

# 資料庫初始化
def init_database():
    conn = sqlite3.connect('bci_database.db')
    cursor = conn.cursor()
    
    # 創建管理員表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 創建分會表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chapters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            location TEXT,
            contact_person TEXT,
            contact_phone TEXT,
            contact_email TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 創建會員表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            company TEXT,
            position TEXT,
            industry TEXT,
            expertise TEXT,
            chapter_id INTEGER,
            status TEXT DEFAULT 'pending',
            application_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            approved_date TIMESTAMP,
            approved_by INTEGER,
            FOREIGN KEY (approved_by) REFERENCES admins (id),
            FOREIGN KEY (chapter_id) REFERENCES chapters (id)
        )
    ''')
    
    # 檢查並添加 chapter_id 欄位（如果不存在）
    try:
        cursor.execute("PRAGMA table_info(members)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'chapter_id' not in columns:
            print("正在添加 chapter_id 欄位到 members 表...")
            cursor.execute('ALTER TABLE members ADD COLUMN chapter_id INTEGER')
            print("chapter_id 欄位添加成功")
    except Exception as e:
        print(f"添加 chapter_id 欄位時發生錯誤: {e}")
    
    # 創建引薦表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER NOT NULL,
            referee_id INTEGER NOT NULL,
            amount DECIMAL(10,2),
            description TEXT,
            status TEXT DEFAULT 'pending',
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_date TIMESTAMP,
            FOREIGN KEY (referrer_id) REFERENCES members (id),
            FOREIGN KEY (referee_id) REFERENCES members (id)
        )
    ''')
    
    # 創建面談表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant1_id INTEGER NOT NULL,
            participant2_id INTEGER NOT NULL,
            meeting_date TIMESTAMP NOT NULL,
            location TEXT NOT NULL,
            purpose TEXT,
            status TEXT DEFAULT 'upcoming',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (participant1_id) REFERENCES members (id),
            FOREIGN KEY (participant2_id) REFERENCES members (id)
        )
    ''')
    
    # 創建預設管理員帳號
    admin_password = hash_password('admin123')
    cursor.execute('''
        INSERT OR IGNORE INTO admins (username, password_hash, email)
        VALUES (?, ?, ?)
    ''', ('admin', admin_password, 'admin@bci.com'))
    
    # 創建預設分會
    cursor.execute('SELECT COUNT(*) FROM chapters')
    chapter_count = cursor.fetchone()[0]
    if chapter_count == 0:
        default_chapters = [
            ('台北分會', '台北地區商會分會', '台北市', '張經理', '02-1234-5678', 'taipei@bci.org.tw'),
            ('台中分會', '台中地區商會分會', '台中市', '李經理', '04-1234-5678', 'taichung@bci.org.tw'),
            ('高雄分會', '高雄地區商會分會', '高雄市', '王經理', '07-1234-5678', 'kaohsiung@bci.org.tw')
        ]
        
        for chapter in default_chapters:
            cursor.execute('''
                INSERT INTO chapters (name, description, location, contact_person, contact_phone, contact_email)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', chapter)
    
    # 創建測試會員
    cursor.execute('SELECT COUNT(*) FROM members')
    member_count = cursor.fetchone()[0]
    if member_count == 0:
        test_members = [
            ('張小明', 'test123', '張小明', 'zhang@test.com', '0912-345-678', '科技公司', '總經理', '科技業', '軟體開發', 1),
            ('李小華', 'test123', '李小華', 'li@test.com', '0923-456-789', '貿易公司', '業務經理', '貿易業', '國際貿易', 1),
            ('王小美', 'test123', '王小美', 'wang@test.com', '0934-567-890', '設計工作室', '創意總監', '設計業', '平面設計', 2),
            ('陳小強', 'test123', '陳小強', 'chen@test.com', '0945-678-901', '建設公司', '工程師', '建築業', '土木工程', 2),
            ('林小雅', 'test123', '林小雅', 'lin@test.com', '0956-789-012', '餐飲集團', '店長', '餐飲業', '餐廳管理', 3)
        ]
        
        for member in test_members:
            password_hash = hash_password(member[1])
            cursor.execute('''
                INSERT INTO members (username, password_hash, name, email, phone, company, position, industry, expertise, chapter_id, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved')
            ''', (member[0], password_hash, member[2], member[3], member[4], member[5], member[6], member[7], member[8], member[9]))
    
    conn.commit()
    conn.close()

def hash_password(password):
    """密碼雜湊函數"""
    return hashlib.sha256(password.encode()).hexdigest()

def generate_token(user_id, username):
    """生成JWT令牌"""
    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.utcnow() + timedelta(days=7)  # 7天過期
    }
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

def verify_token(token):
    """驗證JWT令牌"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def token_required(f):
    """需要令牌的裝飾器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': '缺少認證令牌'}), 401
        
        try:
            # 移除 "Bearer " 前綴
            token = token.replace('Bearer ', '')
            payload = verify_token(token)
            if not payload:
                return jsonify({'error': '無效的令牌'}), 401
            
            # 將用戶資訊添加到請求中
            request.current_user = payload
        except Exception as e:
            return jsonify({'error': '令牌驗證失敗'}), 401
        
        return f(*args, **kwargs)
    return decorated

def get_db_connection():
    conn = sqlite3.connect('bci_database.db')
    conn.row_factory = sqlite3.Row
    return conn

def send_email_notification(to_email, subject, body, referrer_name=None):
    """發送email通知（異步）"""
    def send_email():
        try:
            # 這裡使用Gmail SMTP作為示例，實際部署時需要配置真實的SMTP服務器
            # 為了演示，我們只是記錄日誌
            print(f"[EMAIL通知] 收件人: {to_email}")
            print(f"[EMAIL通知] 主題: {subject}")
            print(f"[EMAIL通知] 內容: {body}")
            print(f"[EMAIL通知] 引薦人: {referrer_name}")
            print("=" * 50)
            
            # 實際的email發送代碼（需要配置SMTP服務器）
            # smtp_server = "smtp.gmail.com"
            # smtp_port = 587
            # smtp_username = "your-email@gmail.com"
            # smtp_password = "your-app-password"
            
            # msg = MIMEMultipart()
            # msg['From'] = smtp_username
            # msg['To'] = to_email
            # msg['Subject'] = subject
            # msg.attach(MIMEText(body, 'html'))
            
            # server = smtplib.SMTP(smtp_server, smtp_port)
            # server.starttls()
            # server.login(smtp_username, smtp_password)
            # text = msg.as_string()
            # server.sendmail(smtp_username, to_email, text)
            # server.quit()
            
        except Exception as e:
            print(f"發送email失敗: {str(e)}")
    
    # 在背景執行緒中發送email，避免阻塞主程序
    email_thread = threading.Thread(target=send_email)
    email_thread.daemon = True
    email_thread.start()

# 路由定義
@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/register')
def register_page():
    return render_template('register.html')

@app.route('/member')
def member_page():
    """會員系統主頁"""
    return render_template('index.html')

@app.route('/admin')
def admin_page():
    if 'admin_id' not in session:
        return redirect(url_for('admin_login_page'))
    return render_template('admin.html')

# 靜態文件路由
@app.route('/styles.css')
def styles():
    return send_from_directory('.', 'styles.css', mimetype='text/css')

@app.route('/script.js')
def script():
    return send_from_directory('.', 'script.js', mimetype='application/javascript')

@app.route('/<path:filename>')
def static_files(filename):
    """處理其他靜態文件"""
    if filename.endswith('.css'):
        return send_from_directory('.', filename, mimetype='text/css')
    elif filename.endswith('.js'):
        return send_from_directory('.', filename, mimetype='application/javascript')
    elif filename.endswith('.html'):
        return send_from_directory('templates', filename)
    else:
        return send_from_directory('.', filename)

@app.route('/admin/login')
def admin_login_page():
    return render_template('admin_login.html')

# API 路由
@app.route('/api/register', methods=['POST'])
def register():
    """會員註冊"""
    try:
        data = request.get_json()
        
        # 驗證必要欄位
        required_fields = ['username', 'password', 'name', 'email', 'company', 'position', 'industry', 'chapter_id']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'缺少必要欄位：{field}'}), 400
        
        conn = get_db_connection()
        
        # 檢查電子郵件是否已存在
        existing_email = conn.execute(
            'SELECT id FROM members WHERE email = ?',
            (data['email'],)
        ).fetchone()
        
        if existing_email:
            conn.close()
            return jsonify({'success': False, 'message': '電子郵件已存在'}), 400
        
        # 生成唯一的用戶名（基於真實姓名）
        base_username = data['username']  # 這裡是真實姓名
        username = base_username
        counter = 1
        
        while True:
            existing_username = conn.execute(
                'SELECT id FROM members WHERE username = ?',
                (username,)
            ).fetchone()
            
            if not existing_username:
                break
            
            username = f"{base_username}{counter}"
            counter += 1
        
        # 檢查分會是否存在
        chapter = conn.execute(
            'SELECT id FROM chapters WHERE id = ? AND status = "active"',
            (data['chapter_id'],)
        ).fetchone()
        
        if not chapter:
            conn.close()
            return jsonify({'success': False, 'message': '所選分會不存在或已停用'}), 400
        
        # 創建新會員
        password_hash = hash_password(data['password'])
        conn.execute('''
            INSERT INTO members (username, password_hash, name, email, phone, company, position, industry, expertise, chapter_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            username,  # 使用生成的唯一用戶名
            password_hash,
            data['name'],
            data['email'],
            data.get('phone', ''),
            data['company'],
            data['position'],
            data['industry'],
            data.get('expertise', ''),
            data['chapter_id']
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '註冊成功，等待管理員審核'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'註冊失敗：{str(e)}'}), 500

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        print(f"登入嘗試 - 用戶名: {username}")
        
        if not username or not password:
            return jsonify({'success': False, 'message': '請輸入信箱或用戶名和密碼'})
        
        conn = get_db_connection()
        # 支援使用信箱或用戶名登入
        user = conn.execute(
            'SELECT * FROM members WHERE (username = ? OR email = ?) AND password_hash = ?',
            (username, username, hash_password(password))
        ).fetchone()
        
        if not user:
            print(f"用戶不存在或密碼錯誤 - 用戶名: {username}")
            return jsonify({'success': False, 'message': '信箱/用戶名或密碼錯誤'})
        
        print(f"找到用戶 - ID: {user['id']}, 狀態: {user['status']}")
        
        if user['status'] != 'approved':
            status_msg = {
                'pending': '您的申請正在審核中，請耐心等待',
                'rejected': '您的申請已被拒絕，請聯繫管理員'
            }
            return jsonify({'success': False, 'message': status_msg.get(user['status'], '帳號狀態異常')})
        
        # 生成JWT令牌
        token = generate_token(user['id'], user['username'])
        
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['name'] = user['name']
        
        user_info = {
            'id': user['id'],
            'username': user['username'],
            'name': user['name'],
            'email': user['email'],
            'phone': user['phone'],
            'company': user['company'],
            'position': user['position'],
            'industry': user['industry'],
            'expertise': user['expertise']
        }
        
        conn.close()
        return jsonify({
            'success': True, 
            'message': '登入成功',
            'token': token,
            'user': user_info
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'登入失敗：{str(e)}'})

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'success': False, 'message': '請輸入用戶名和密碼'})
        
        conn = get_db_connection()
        admin = conn.execute(
            'SELECT * FROM admins WHERE username = ? AND password_hash = ?',
            (username, hash_password(password))
        ).fetchone()
        
        if not admin:
            return jsonify({'success': False, 'message': '管理員用戶名或密碼錯誤'})
        
        session['admin_id'] = admin['id']
        session['admin_username'] = admin['username']
        
        conn.close()
        return jsonify({'success': True, 'message': '管理員登入成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'登入失敗：{str(e)}'})

@app.route('/api/admin/pending-members')
def get_pending_members():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': '請先登入管理員帳號'})
    
    try:
        conn = get_db_connection()
        members = conn.execute('''
            SELECT m.id, m.username, m.name, m.email, m.phone, m.company, m.position, 
                   m.industry, m.expertise, m.application_date, m.chapter_id,
                   c.name as chapter_name
            FROM members m
            LEFT JOIN chapters c ON m.chapter_id = c.id
            WHERE m.status = 'pending'
            ORDER BY m.application_date DESC
        ''').fetchall()
        
        members_list = []
        for member in members:
            members_list.append({
                'id': member['id'],
                'username': member['username'],
                'name': member['name'],
                'email': member['email'],
                'phone': member['phone'],
                'company': member['company'],
                'position': member['position'],
                'industry': member['industry'],
                'expertise': member['expertise'],
                'application_date': member['application_date'],
                'chapter_id': member['chapter_id'],
                'chapter_name': member['chapter_name']
            })
        
        conn.close()
        return jsonify({'success': True, 'members': members_list})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'獲取待審核會員失敗：{str(e)}'})

@app.route('/api/admin/approve-member', methods=['POST'])
def approve_member():
    if 'admin_id' not in session:
        return jsonify({'success': False, 'message': '請先登入管理員帳號'})
    
    try:
        data = request.get_json()
        member_id = data.get('member_id')
        action = data.get('action')  # 'approve' or 'reject'
        
        if not member_id or action not in ['approve', 'reject']:
            return jsonify({'success': False, 'message': '無效的請求參數'})
        
        conn = get_db_connection()
        
        if action == 'approve':
            conn.execute('''
                UPDATE members SET status = 'approved', approved_date = CURRENT_TIMESTAMP, approved_by = ?
                WHERE id = ?
            ''', (session['admin_id'], member_id))
            message = '會員申請已批准'
        else:
            conn.execute('''
                UPDATE members SET status = 'rejected', approved_by = ?
                WHERE id = ?
            ''', (session['admin_id'], member_id))
            message = '會員申請已拒絕'
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': message})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'操作失敗：{str(e)}'})

@app.route('/api/members')
@token_required
def get_members():
    print("收到 /api/members 請求")
    print(f"當前用戶: {request.current_user}")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, name, email, phone, company, position, industry, expertise
            FROM members WHERE status = 'approved'
        ''')
        
        members = []
        for row in cursor.fetchall():
            members.append({
                'id': row[0],
                'name': row[1],
                'email': row[2],
                'phone': row[3],
                'company': row[4],
                'position': row[5],
                'industry': row[6],
                'expertise': row[7]
            })
        
        print(f"返回 {len(members)} 個會員")
        return jsonify(members)
        
    except Exception as e:
        print(f"獲取會員列表錯誤: {str(e)}")
        return jsonify({'error': f'獲取會員列表失敗: {str(e)}'}), 500
    finally:
        conn.close()

# 獲取引薦列表
@app.route('/api/referrals')
@token_required
def get_referrals():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT r.id, r.referrer_id, r.referee_id, r.amount, r.description, 
                   r.status, r.created_date, r.completed_date,
                   m1.name as referrer_name, m2.name as referee_name
            FROM referrals r
            LEFT JOIN members m1 ON r.referrer_id = m1.id
            LEFT JOIN members m2 ON r.referee_id = m2.id
            ORDER BY r.created_date DESC
        ''')
        
        referrals = []
        for row in cursor.fetchall():
            referrals.append({
                'id': row[0],
                'referrer_id': row[1],
                'referee_id': row[2],
                'amount': row[3],
                'description': row[4],
                'status': row[5],
                'date': row[6],
                'completed_date': row[7],
                'referrer_name': row[8],
                'referee_name': row[9]
            })
        
        return jsonify(referrals)
        
    except Exception as e:
        return jsonify({'error': f'獲取引薦列表失敗: {str(e)}'}), 500
    finally:
        conn.close()

# 新增引薦
@app.route('/api/referrals', methods=['POST'])
@token_required
def create_referral():
    """新增引薦並發送email通知"""
    try:
        data = request.get_json()
        
        # 驗證必要欄位
        required_fields = ['referee_id', 'amount', 'description']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'缺少必要欄位：{field}'}), 400
        
        referrer_id = request.current_user['user_id']
        referee_id = data['referee_id']
        amount = data['amount']
        description = data['description']
        
        # 驗證引薦人和被引薦人不能是同一人
        if referrer_id == referee_id:
            return jsonify({'success': False, 'message': '引薦人和被引薦人不能是同一人'}), 400
        
        conn = get_db_connection()
        
        # 獲取引薦人和被引薦人資訊
        referrer = conn.execute(
            'SELECT name, email FROM members WHERE id = ? AND status = "approved"',
            (referrer_id,)
        ).fetchone()
        
        referee = conn.execute(
            'SELECT name, email FROM members WHERE id = ? AND status = "approved"',
            (referee_id,)
        ).fetchone()
        
        if not referrer:
            conn.close()
            return jsonify({'success': False, 'message': '引薦人不存在或未通過審核'}), 400
        
        if not referee:
            conn.close()
            return jsonify({'success': False, 'message': '被引薦人不存在或未通過審核'}), 400
        
        # 新增引薦記錄
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO referrals (referrer_id, referee_id, amount, description, status, created_date)
            VALUES (?, ?, ?, ?, 'pending', CURRENT_TIMESTAMP)
        ''', (referrer_id, referee_id, amount, description))
        
        referral_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # 發送email通知給被引薦人
        email_subject = f"BCI商會引薦通知 - 來自 {referrer['name']}"
        email_body = f"""
        <html>
        <body>
            <h2>您收到了一個新的商業引薦！</h2>
            <p>親愛的 {referee['name']}，</p>
            <p><strong>{referrer['name']}</strong> 在BCI商會系統中向您發起了一個商業引薦。</p>
            
            <div style="background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0;">
                <h3>引薦詳情：</h3>
                <p><strong>引薦人：</strong> {referrer['name']}</p>
                <p><strong>引薦金額：</strong> NT$ {amount:,}</p>
                <p><strong>引薦描述：</strong> {description}</p>
                <p><strong>引薦時間：</strong> {datetime.now().strftime('%Y年%m月%d日 %H:%M')}</p>
            </div>
            
            <p>請登入BCI商會系統查看詳細資訊並與引薦人聯繫。</p>
            <p>系統網址：<a href="http://localhost:5001">http://localhost:5001</a></p>
            
            <hr>
            <p style="color: #666; font-size: 12px;">
                此郵件由BCI商會引薦系統自動發送，請勿直接回覆。<br>
                如有疑問，請聯繫系統管理員。
            </p>
        </body>
        </html>
        """
        
        # 異步發送email通知
        send_email_notification(
            to_email=referee['email'],
            subject=email_subject,
            body=email_body,
            referrer_name=referrer['name']
        )
        
        return jsonify({
            'success': True, 
            'message': '引薦新增成功，已發送通知email給被引薦人',
            'referral_id': referral_id
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'新增引薦失敗：{str(e)}'}), 500

# 完成引薦
@app.route('/api/referrals/<int:referral_id>/complete', methods=['PUT'])
@token_required
def complete_referral(referral_id):
    """完成引薦 - 只有被引薦人可以標記為完成"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 獲取引薦資料
        cursor.execute('''
            SELECT referee_id, status 
            FROM referrals 
            WHERE id = ?
        ''', (referral_id,))
        
        referral = cursor.fetchone()
        if not referral:
            return jsonify({'success': False, 'message': '引薦記錄不存在'}), 404
        
        referee_id, current_status = referral
        
        # 檢查權限：只有被引薦人可以標記為完成
        current_user_id = session.get('user_id')
        if current_user_id != referee_id:
            return jsonify({'success': False, 'message': '只有被引薦人可以標記引薦為完成'}), 403
        
        # 檢查狀態：只有待處理的引薦可以標記為完成
        if current_status != 'pending':
            return jsonify({'success': False, 'message': '此引薦已經處理過了'}), 400
        
        # 更新引薦狀態為完成
        cursor.execute('''
            UPDATE referrals 
            SET status = 'completed', completed_date = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (referral_id,))
        
        conn.commit()
        
        return jsonify({
            'success': True, 
            'message': '引薦已標記為完成'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'完成引薦失敗：{str(e)}'}), 500
    finally:
        conn.close()

# 獲取會議列表
@app.route('/api/meetings')
@token_required
def get_meetings():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT m.id, m.participant1_id, m.participant2_id, m.meeting_date, 
                   m.location, m.purpose, m.status, m.notes, m.created_at,
                   m1.name as participant1_name, m2.name as participant2_name
            FROM meetings m
            LEFT JOIN members m1 ON m.participant1_id = m1.id
            LEFT JOIN members m2 ON m.participant2_id = m2.id
            ORDER BY m.meeting_date DESC
        ''')
        
        meetings = []
        for row in cursor.fetchall():
            meetings.append({
                'id': row[0],
                'participant1_id': row[1],
                'participant2_id': row[2],
                'date': row[3],
                'location': row[4],
                'purpose': row[5],
                'status': row[6],
                'notes': row[7],
                'created_at': row[8],
                'participant1_name': row[9],
                'participant2_name': row[10]
            })
        
        return jsonify(meetings)
        
    except Exception as e:
        return jsonify({'error': f'獲取會議列表失敗: {str(e)}'}), 500
    finally:
        conn.close()

# 創建新面談
@app.route('/api/meetings', methods=['POST'])
@token_required
def create_meeting():
    try:
        data = request.get_json()
        
        # 驗證必要欄位
        required_fields = ['participant1_id', 'participant2_id', 'date', 'location']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'缺少必要欄位：{field}'}), 400
        
        # 驗證參與者不能是同一人
        if data['participant1_id'] == data['participant2_id']:
            return jsonify({'success': False, 'message': '面談參與者不能是同一人'}), 400
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 檢查參與者是否存在
        for participant_id in [data['participant1_id'], data['participant2_id']]:
            participant = cursor.execute(
                'SELECT id FROM members WHERE id = ? AND status = "approved"',
                (participant_id,)
            ).fetchone()
            
            if not participant:
                conn.close()
                return jsonify({'success': False, 'message': f'參與者 ID {participant_id} 不存在或未通過審核'}), 400
        
        # 創建新面談
        cursor.execute('''
            INSERT INTO meetings (participant1_id, participant2_id, meeting_date, location, purpose, status)
            VALUES (?, ?, ?, ?, ?, 'upcoming')
        ''', (
            data['participant1_id'],
            data['participant2_id'],
            data['date'],
            data['location'],
            data.get('purpose', '')
        ))
        
        conn.commit()
        meeting_id = cursor.lastrowid
        
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': '面談安排成功',
            'meeting_id': meeting_id
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'安排面談失敗: {str(e)}'}), 500

# 分會管理API
@app.route('/api/chapters')
def get_chapters():
    """獲取分會列表"""
    conn = get_db_connection()
    chapters = conn.execute('''
        SELECT * FROM chapters 
        WHERE status = 'active'
        ORDER BY name
    ''').fetchall()
    conn.close()
    
    return jsonify([dict(chapter) for chapter in chapters])

def admin_required(f):
    """需要管理員權限的裝飾器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            return jsonify({'success': False, 'message': '需要管理員權限'}), 403
        return f(*args, **kwargs)
    return decorated

@app.route('/api/admin/chapters')
@admin_required
def admin_get_chapters():
    """管理員獲取所有分會列表"""
    try:
        conn = get_db_connection()
        chapters = conn.execute('''
            SELECT c.*, 
                   COUNT(m.id) as member_count
            FROM chapters c
            LEFT JOIN members m ON c.id = m.chapter_id AND m.status = 'approved'
            GROUP BY c.id
            ORDER BY c.name
        ''').fetchall()
        conn.close()
        
        return jsonify({'success': True, 'chapters': [dict(chapter) for chapter in chapters]})
    except Exception as e:
        return jsonify({'success': False, 'message': f'獲取分會列表失敗：{str(e)}'}), 500

@app.route('/api/admin/chapters', methods=['POST'])
@admin_required
def admin_create_chapter():
    """管理員新增分會"""
    try:
        data = request.get_json()
        
        # 驗證必要欄位
        required_fields = ['name', 'location']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'缺少必要欄位：{field}'}), 400
        
        conn = get_db_connection()
        
        # 檢查分會名稱是否已存在
        existing_chapter = conn.execute(
            'SELECT id FROM chapters WHERE name = ?',
            (data['name'],)
        ).fetchone()
        
        if existing_chapter:
            conn.close()
            return jsonify({'success': False, 'message': '分會名稱已存在'}), 400
        
        # 創建新分會
        conn.execute('''
            INSERT INTO chapters (name, description, location, contact_person, contact_phone, contact_email)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data['name'],
            data.get('description', ''),
            data['location'],
            data.get('contact_person', ''),
            data.get('contact_phone', ''),
            data.get('contact_email', '')
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '分會新增成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'新增失敗：{str(e)}'}), 500

@app.route('/api/admin/chapters/<int:chapter_id>', methods=['PUT'])
@admin_required
def admin_update_chapter(chapter_id):
    """管理員修改分會"""
    try:
        data = request.get_json()
        
        conn = get_db_connection()
        
        # 檢查分會是否存在
        chapter = conn.execute(
            'SELECT id FROM chapters WHERE id = ?',
            (chapter_id,)
        ).fetchone()
        
        if not chapter:
            conn.close()
            return jsonify({'success': False, 'message': '分會不存在'}), 404
        
        # 如果要修改名稱，檢查是否與其他分會重複
        if 'name' in data:
            existing_chapter = conn.execute(
                'SELECT id FROM chapters WHERE name = ? AND id != ?',
                (data['name'], chapter_id)
            ).fetchone()
            
            if existing_chapter:
                conn.close()
                return jsonify({'success': False, 'message': '分會名稱已存在'}), 400
        
        # 更新分會資料
        update_fields = []
        update_values = []
        
        for field in ['name', 'description', 'location', 'contact_person', 'contact_phone', 'contact_email', 'status']:
            if field in data:
                update_fields.append(f'{field} = ?')
                update_values.append(data[field])
        
        if update_fields:
            update_values.append(chapter_id)
            conn.execute(f'''
                UPDATE chapters 
                SET {', '.join(update_fields)}
                WHERE id = ?
            ''', update_values)
            
            conn.commit()
        
        conn.close()
        
        return jsonify({'success': True, 'message': '分會修改成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'修改失敗：{str(e)}'}), 500

@app.route('/api/admin/chapters/<int:chapter_id>/members', methods=['GET'])
@admin_required
def get_chapter_members(chapter_id):
    """獲取分會成員列表"""
    try:
        conn = get_db_connection()
        
        # 檢查分會是否存在
        chapter = conn.execute(
            'SELECT name FROM chapters WHERE id = ?',
            (chapter_id,)
        ).fetchone()
        
        if not chapter:
            conn.close()
            return jsonify({'success': False, 'message': '分會不存在'}), 404
        
        # 獲取分會成員
        members = conn.execute('''
            SELECT id, name, email, phone, company, position, industry, expertise, status, application_date
            FROM members 
            WHERE chapter_id = ?
            ORDER BY application_date DESC
        ''', (chapter_id,)).fetchall()
        
        conn.close()
        
        members_list = []
        for member in members:
            members_list.append({
                'id': member['id'],
                'name': member['name'],
                'email': member['email'],
                'phone': member['phone'],
                'company': member['company'],
                'position': member['position'],
                'industry': member['industry'],
                'expertise': member['expertise'],
                'status': member['status'],
                'created_at': member['application_date']
            })
        
        return jsonify({
            'success': True,
            'chapter_name': chapter['name'],
            'members': members_list
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'獲取成員列表失敗：{str(e)}'}), 500

@app.route('/api/admin/chapters/<int:chapter_id>', methods=['DELETE'])
@admin_required
def admin_delete_chapter(chapter_id):
    """管理員刪除分會"""
    try:
        conn = get_db_connection()
        
        # 檢查分會是否存在
        chapter = conn.execute(
            'SELECT id FROM chapters WHERE id = ?',
            (chapter_id,)
        ).fetchone()
        
        if not chapter:
            conn.close()
            return jsonify({'success': False, 'message': '分會不存在'}), 404
        
        # 檢查是否有會員屬於此分會
        member_count = conn.execute(
            'SELECT COUNT(*) FROM members WHERE chapter_id = ?',
            (chapter_id,)
        ).fetchone()[0]
        
        if member_count > 0:
            # 如果有會員，則將分會狀態設為停用而不是刪除
            conn.execute(
                'UPDATE chapters SET status = "inactive" WHERE id = ?',
                (chapter_id,)
            )
            message = '分會已停用（因為仍有會員屬於此分會）'
        else:
            # 如果沒有會員，則可以直接刪除
            conn.execute(
                'DELETE FROM chapters WHERE id = ?',
                (chapter_id,)
            )
            message = '分會已刪除'
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': message})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'刪除失敗：{str(e)}'}), 500

@app.route('/api/admin/clear-members', methods=['POST'])
@admin_required
def admin_clear_members():
    """管理員清空所有會員資料"""
    try:
        conn = get_db_connection()
        
        # 獲取清空前的統計數據
        member_count = conn.execute('SELECT COUNT(*) FROM members').fetchone()[0]
        referral_count = conn.execute('SELECT COUNT(*) FROM referrals').fetchone()[0]
        meeting_count = conn.execute('SELECT COUNT(*) FROM meetings').fetchone()[0]
        
        # 清空相關表格（按照外鍵依賴順序）
        # 1. 先清空引薦表（依賴會員表）
        conn.execute('DELETE FROM referrals')
        
        # 2. 清空會議表（依賴會員表）
        conn.execute('DELETE FROM meetings')
        
        # 3. 最後清空會員表
        conn.execute('DELETE FROM members')
        
        # 重置自增ID
        conn.execute('DELETE FROM sqlite_sequence WHERE name IN ("members", "referrals", "meetings")')
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': f'資料清空成功！已清除 {member_count} 位會員、{referral_count} 筆引薦記錄、{meeting_count} 筆會議記錄',
            'cleared_counts': {
                'members': member_count,
                'referrals': referral_count,
                'meetings': meeting_count
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'清空失敗：{str(e)}'}), 500

@app.route('/api/stats')
def get_stats():
    """獲取系統統計數據"""
    try:
        conn = get_db_connection()
        
        # 獲取已批准會員數量
        approved_members = conn.execute(
            'SELECT COUNT(*) FROM members WHERE status = "approved"'
        ).fetchone()[0]
        
        # 獲取已拒絕申請數量
        rejected_members = conn.execute(
            'SELECT COUNT(*) FROM members WHERE status = "rejected"'
        ).fetchone()[0]
        
        # 獲取待審核會員數量
        pending_members = conn.execute(
            'SELECT COUNT(*) FROM members WHERE status = "pending"'
        ).fetchone()[0]
        
        # 獲取總申請數量
        total_applications = conn.execute(
            'SELECT COUNT(*) FROM members'
        ).fetchone()[0]
        
        # 獲取成功引薦數量和總金額
        completed_referrals_result = conn.execute(
            'SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM referrals WHERE status = "completed"'
        ).fetchone()
        total_referrals = completed_referrals_result[0]
        total_referral_amount = completed_referrals_result[1]
        
        # 獲取所有引薦數量（包括進行中的）
        all_referrals = conn.execute(
            'SELECT COUNT(*) FROM referrals'
        ).fetchone()[0]
        
        # 獲取進行中的引薦數量
        pending_referrals = conn.execute(
            'SELECT COUNT(*) FROM referrals WHERE status = "pending"'
        ).fetchone()[0]
        
        # 獲取會議數量
        total_meetings = conn.execute(
            'SELECT COUNT(*) FROM meetings'
        ).fetchone()[0]
        
        # 獲取活躍分會數量
        active_chapters = conn.execute(
            'SELECT COUNT(*) FROM chapters WHERE status = "active"'
        ).fetchone()[0]
        
        # 獲取本月數據
        current_month = datetime.now().strftime('%Y-%m')
        monthly_referrals = conn.execute(
            'SELECT COUNT(*) FROM referrals WHERE strftime("%Y-%m", created_date) = ?',
            (current_month,)
        ).fetchone()[0]
        
        monthly_meetings = conn.execute(
            'SELECT COUNT(*) FROM meetings WHERE strftime("%Y-%m", meeting_date) = ?',
            (current_month,)
        ).fetchone()[0]
        
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'approvedMembers': approved_members,
                'rejectedMembers': rejected_members,
                'pendingMembers': pending_members,
                'totalApplications': total_applications,
                'totalReferrals': total_referrals,
                'allReferrals': all_referrals,
                'pendingReferrals': pending_referrals,
                'totalReferralAmount': total_referral_amount,
                'totalMeetings': total_meetings,
                'activeChapters': active_chapters,
                'monthlyReferrals': monthly_referrals,
                'monthlyMeetings': monthly_meetings
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'獲取統計數據失敗：{str(e)}'}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True, 'message': '已登出'})

@app.route('/api/user-info')
def get_user_info():
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'username': session['username'],
            'name': session['name']
        })
    else:
        return jsonify({'logged_in': False})

# 確保templates目錄存在
if not os.path.exists('templates'):
    os.makedirs('templates')

# 初始化資料庫
init_database()

if __name__ == '__main__':
    print("BCI商會引薦系統啟動中...")
    print("管理員帳號：admin")
    print("管理員密碼：admin123")
    
    # 從環境變數獲取端口，如果沒有則使用5002
    port = int(os.environ.get('PORT', 5002))
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    
    app.run(debug=debug_mode, host='0.0.0.0', port=port)