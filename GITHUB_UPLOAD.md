# 📤 如何上傳到GitHub

## 方法一：使用GitHub網頁界面（最簡單）

### 步驟：
1. 前往 [GitHub](https://github.com/)
2. 登入你的帳號（沒有的話先註冊）
3. 點擊右上角的 "+" → "New repository"
4. 填寫：
   - Repository name: `bci-referral-system`
   - Description: `BCI商會引薦系統`
   - 選擇 "Public" 或 "Private"
5. 點擊 "Create repository"
6. 在新頁面中，點擊 "uploading an existing file"
7. 將你的所有文件拖拽到頁面中
8. 填寫 Commit message: `初始提交：BCI商會引薦系統`
9. 點擊 "Commit changes"

## 方法二：使用命令行（如果你熟悉Git）

```bash
# 1. 在GitHub創建新倉庫後，複製倉庫URL
# 2. 在終端中執行：

git remote add origin https://github.com/你的用戶名/bci-referral-system.git
git branch -M main
git push -u origin main
```

## 🎯 上傳完成後的部署

### Railway部署：
1. 前往 [Railway](https://railway.app/)
2. 使用GitHub登入
3. 點擊 "New Project" → "Deploy from GitHub repo"
4. 選擇 `bci-referral-system`
5. 自動部署完成！

### Render部署：
1. 前往 [Render](https://render.com/)
2. 連接GitHub
3. 選擇 `bci-referral-system`
4. 設定啟動命令：`gunicorn server:app`
5. 部署完成！

### Vercel部署：
1. 前往 [Vercel](https://vercel.com/)
2. 使用GitHub登入
3. 選擇 `bci-referral-system`
4. 自動部署完成！

## 📝 注意事項

- 確保所有文件都已上傳
- 檢查 `requirements.txt` 是否包含所有依賴
- 部署後記得更改預設管理員密碼
- 第一次部署可能需要幾分鐘時間

## 🔗 部署後的訪問

部署完成後，你會得到一個網址，例如：
- Railway: `https://your-app.railway.app`
- Render: `https://your-app.onrender.com`
- Vercel: `https://your-app.vercel.app`

使用這個網址就可以訪問你的BCI商會引薦系統了！