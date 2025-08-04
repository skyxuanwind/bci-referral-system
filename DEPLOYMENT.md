# BCI商會引薦系統 - 部署指南

## 🚀 推薦部署選項（按簡易程度排序）

### 1. Railway 部署（最簡單 - 免費）⭐⭐⭐

**優點**: 無需CLI，自動部署，支援GitHub同步
**步驟**:
1. 前往 [Railway](https://railway.app/)
2. 使用 GitHub 帳號登入
3. 點擊 "New Project" → "Deploy from GitHub repo"
4. 選擇你的倉庫（需要先上傳到GitHub）
5. Railway 會自動檢測並部署
6. 完成！🎉

### 2. Render 部署（簡單 - 免費）⭐⭐

**優點**: 界面友好，配置簡單
**步驟**:
1. 前往 [Render](https://render.com/)
2. 註冊並連接 GitHub
3. 點擊 "New" → "Web Service"
4. 選擇你的倉庫
5. 設定：
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn server:app`
6. 點擊 "Create Web Service"

### 3. Vercel 部署（超簡單 - 免費）⭐⭐⭐

**優點**: 最快部署，自動HTTPS
**步驟**:
1. 前往 [Vercel](https://vercel.com/)
2. 使用 GitHub 登入
3. 點擊 "New Project"
4. 選擇你的倉庫
5. 自動部署完成！

### 4. Heroku 部署（需要CLI）⭐

**注意**: 需要安裝CLI工具
**步驟**:
```bash
# 1. 初始化 Git 倉庫
git init
git add .
git commit -m "Initial commit"

# 2. 登入 Heroku
heroku login

# 3. 創建 Heroku 應用程式
heroku create your-app-name

# 4. 部署到 Heroku
git push heroku main

# 5. 開啟應用程式
heroku open
```

### 4. PythonAnywhere 部署

1. 註冊 [PythonAnywhere](https://www.pythonanywhere.com/) 免費帳號
2. 上傳文件到你的帳號
3. 在 Web 標籤中創建新的 Web 應用程式
4. 設定 WSGI 文件指向你的 Flask 應用程式

## 環境變數設定

在生產環境中，建議設定以下環境變數：

```
FLASK_ENV=production
SECRET_KEY=your-secret-key-here
JWT_SECRET=your-jwt-secret-here
```

## 資料庫

系統使用 SQLite 資料庫，會自動創建並初始化。

## 預設管理員帳號

- 用戶名：admin
- 密碼：admin123

**重要：部署後請立即更改預設密碼！**

## 功能特色

- 會員註冊與管理
- 分會管理
- 引薦系統
- 面談安排
- 管理員後台
- 響應式設計

## 技術支援

如有問題，請檢查：
1. 所有依賴是否正確安裝
2. 環境變數是否正確設定
3. 資料庫是否正常初始化