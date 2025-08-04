#!/usr/bin/env python3
import requests
import json

# 測試登入
login_data = {
    'username': '張小明',
    'password': 'test123'
}

print("測試登入...")
login_response = requests.post('http://localhost:5001/api/login', json=login_data)
print(f"登入回應狀態: {login_response.status_code}")
print(f"登入回應內容: {login_response.text}")

if login_response.status_code == 200:
    login_result = login_response.json()
    if 'token' in login_result:
        token = login_result['token']
        print(f"獲得token: {token[:50]}...")
        
        # 測試會員API
        headers = {'Authorization': f'Bearer {token}'}
        print("\n測試會員API...")
        members_response = requests.get('http://localhost:5001/api/members', headers=headers)
        print(f"會員API回應狀態: {members_response.status_code}")
        print(f"會員API回應內容: {members_response.text}")
    else:
        print("登入失敗，沒有獲得token")
else:
    print("登入請求失敗")