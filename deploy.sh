#!/bin/bash

echo "🚀 BCI商會引薦系統 - 自動部署腳本"
echo "=================================="

# 檢查是否已安裝 git
if ! command -v git &> /dev/null; then
    echo "❌ Git 未安裝，請先安裝 Git"
    exit 1
fi

# 檢查是否已安裝 heroku CLI
if ! command -v heroku &> /dev/null; then
    echo "❌ Heroku CLI 未安裝"
    echo "請前往 https://devcenter.heroku.com/articles/heroku-cli 安裝"
    exit 1
fi

# 初始化 Git 倉庫（如果尚未初始化）
if [ ! -d ".git" ]; then
    echo "📦 初始化 Git 倉庫..."
    git init
    git add .
    git commit -m "Initial commit for BCI referral system"
fi

# 登入 Heroku
echo "🔐 登入 Heroku..."
heroku login

# 詢問應用程式名稱
read -p "請輸入 Heroku 應用程式名稱（留空使用隨機名稱）: " app_name

# 創建 Heroku 應用程式
if [ -z "$app_name" ]; then
    echo "🏗️  創建 Heroku 應用程式（隨機名稱）..."
    heroku create
else
    echo "🏗️  創建 Heroku 應用程式: $app_name"
    heroku create $app_name
fi

# 設定環境變數
echo "⚙️  設定環境變數..."
heroku config:set FLASK_ENV=production
heroku config:set SECRET_KEY=$(openssl rand -base64 32)
heroku config:set JWT_SECRET=$(openssl rand -base64 32)

# 部署到 Heroku
echo "🚀 部署到 Heroku..."
git add .
git commit -m "Deploy to Heroku" --allow-empty
git push heroku main

# 開啟應用程式
echo "🎉 部署完成！正在開啟應用程式..."
heroku open

echo ""
echo "✅ 部署成功！"
echo "📝 管理員帳號：admin"
echo "🔑 管理員密碼：admin123"
echo "⚠️  請立即登入並更改預設密碼！"