# BCI商會引薦系統

一個功能完整的商會會員管理和引薦系統，支援會員註冊、分會管理、引薦追蹤和管理員後台。

## 🌟 功能特色

### 會員功能
- 📝 會員註冊與登入
- 👤 個人資料管理
- 🏢 分會選擇
- 📊 個人儀表板
- 💼 引薦記錄查看

### 管理員功能
- 🔐 管理員登入系統
- ✅ 會員申請審核
- 🏛️ 分會管理
- 📈 統計數據查看
- 💰 引薦金額追蹤
- 📅 面談安排管理

### 系統特色
- 📱 響應式設計，支援手機和桌面
- 🎨 現代化UI設計
- 🔒 安全的身份驗證
- 📊 即時統計數據
- 🗄️ SQLite資料庫

## 🚀 快速開始

### 本地運行

1. 克隆項目
```bash
git clone <your-repo-url>
cd BCI
```

2. 安裝依賴
```bash
pip install -r requirements.txt
```

3. 運行應用程式
```bash
python server.py
```

4. 開啟瀏覽器訪問 `http://localhost:5002`

### 部署到雲端

#### 方法一：使用自動部署腳本（Heroku）
```bash
./deploy.sh
```

#### 方法二：手動部署
詳細步驟請參考 [DEPLOYMENT.md](DEPLOYMENT.md)

## 🔑 預設帳號

### 管理員
- 用戶名：`admin`
- 密碼：`admin123`

### 測試會員
- 用戶名：`張小明`
- 密碼：`test123`

**⚠️ 重要：部署到生產環境後請立即更改預設密碼！**

## 📁 項目結構

```
BCI/
├── server.py              # Flask 主應用程式
├── requirements.txt       # Python 依賴
├── Procfile              # Heroku 部署配置
├── runtime.txt           # Python 版本
├── deploy.sh             # 自動部署腳本
├── bci_database.db       # SQLite 資料庫
├── templates/            # HTML 模板
│   ├── index.html        # 首頁
│   ├── register.html     # 會員註冊
│   ├── login.html        # 會員登入
│   ├── dashboard.html    # 會員儀表板
│   ├── admin_login.html  # 管理員登入
│   └── admin.html        # 管理員後台
└── styles.css            # 樣式文件
```

## 🛠️ 技術棧

- **後端**: Python Flask
- **資料庫**: SQLite
- **前端**: HTML5, CSS3, JavaScript
- **部署**: Heroku, Railway, Render
- **認證**: JWT + Session

## 📊 資料庫結構

- `admins` - 管理員帳號
- `chapters` - 分會資訊
- `members` - 會員資料
- `referrals` - 引薦記錄
- `meetings` - 面談安排

## 🔧 環境變數

```
FLASK_ENV=production
SECRET_KEY=your-secret-key
JWT_SECRET=your-jwt-secret
PORT=5000
```

## 📝 API 端點

### 會員相關
- `POST /api/register` - 會員註冊
- `POST /api/login` - 會員登入
- `GET /api/user-info` - 獲取用戶資訊

### 管理員相關
- `POST /api/admin/login` - 管理員登入
- `GET /api/admin/pending-members` - 獲取待審核會員
- `POST /api/admin/approve-member` - 批准會員
- `GET /api/stats` - 獲取統計數據

### 分會相關
- `GET /api/chapters` - 獲取分會列表
- `POST /api/admin/chapters` - 新增分會
- `PUT /api/admin/chapters/:id` - 更新分會

## 🤝 貢獻

歡迎提交 Issue 和 Pull Request！

## 📄 授權

MIT License

## 📞 支援

如有問題，請查看 [DEPLOYMENT.md](DEPLOYMENT.md) 或提交 Issue。