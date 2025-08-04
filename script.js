// 全域變數
let currentUser = null;
let members = [];
let referrals = [];
let meetings = [];

// 頁面載入完成後初始化
document.addEventListener('DOMContentLoaded', function() {
    checkAuthentication();
});

// 檢查用戶認證狀態
function checkAuthentication() {
    const token = localStorage.getItem('token');
    const userInfo = localStorage.getItem('userInfo');
    
    console.log('檢查認證狀態 - token:', token ? '存在' : '不存在');
    console.log('檢查認證狀態 - userInfo:', userInfo ? '存在' : '不存在');
    console.log('實際token值:', token);
    console.log('實際userInfo值:', userInfo);
    
    if (!token || !userInfo) {
        // 未登入，重定向到登入頁面
        console.log('未登入，重定向到登入頁面');
        window.location.href = '/login.html';
        return;
    }
    
    try {
        currentUser = JSON.parse(userInfo);
        console.log('當前用戶:', currentUser);
        initializeApp();
    } catch (error) {
        console.error('解析用戶資訊失敗:', error);
        localStorage.removeItem('token');
        localStorage.removeItem('userInfo');
        window.location.href = '/login.html';
    }
}

// 初始化應用程式
function initializeApp() {
    setupNavigation();
    setupUserMenu();
    loadData();
}

// 設置導航功能
function setupNavigation() {
    const navLinks = document.querySelectorAll('.nav-link');
    
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            // 移除所有活動狀態
            navLinks.forEach(l => l.classList.remove('active'));
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
            
            // 添加活動狀態
            this.classList.add('active');
            const targetSection = this.getAttribute('href').substring(1);
            document.getElementById(targetSection).classList.add('active');
        });
    });
}

// 設置用戶菜單
function setupUserMenu() {
    const userMenu = document.getElementById('userMenu');
    if (currentUser) {
        userMenu.innerHTML = `
            <span class="user-info">歡迎，${currentUser.name}</span>
            <button class="logout-btn" onclick="logout()">
                <i class="fas fa-sign-out-alt"></i> 登出
            </button>
        `;
    }
}

// 登出功能
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('userInfo');
    window.location.href = '/login.html';
}

// 載入所有數據
async function loadData() {
    try {
        console.log('開始載入所有數據...');
        window.loadDataCalled = new Date().toLocaleTimeString();
        
        // 分別載入數據，不使用Promise.all以避免一個失敗影響全部
        const results = await Promise.allSettled([
            loadMembers(),
            loadReferrals(),
            loadMeetings()
        ]);
        
        // 檢查是否有失敗的請求
        const failures = results.filter(result => result.status === 'rejected');
        if (failures.length > 0) {
            console.warn('部分數據載入失敗:', failures);
            // 只有當所有請求都失敗時才顯示錯誤
            if (failures.length === results.length) {
                showAlert('載入數據失敗，請重新整理頁面', 'error');
                return;
            }
        }
        
        console.log('數據載入完成');
        updateDashboard();
        loadRecentActivities();
        populateFormSelects();
    } catch (error) {
        console.error('載入數據失敗:', error);
        showAlert('載入數據失敗，請重新整理頁面', 'error');
    }
}

// 載入會員列表
async function loadMembers() {
    try {
        console.log('開始載入會員列表...');
        window.loadMembersCalled = new Date().toLocaleTimeString();
        
        const token = localStorage.getItem('token');
        console.log('Token 存在:', !!token);
        console.log('Token 長度:', token ? token.length : 0);
        
        console.log('準備發送 API 請求到 /api/members');
        const response = await fetch('/api/members', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        console.log('API回應狀態:', response.status);
        console.log('API回應 OK:', response.ok);
        
        if (response.ok) {
            const responseText = await response.text();
            console.log('API 原始回應:', responseText);
            
            try {
                members = JSON.parse(responseText);
                console.log('解析後的會員數據:', members);
                console.log('會員數據類型:', typeof members);
                console.log('會員數據是否為陣列:', Array.isArray(members));
                
                window.membersLoadedAt = new Date().toLocaleTimeString();
                window.membersCount = members.length;
                displayMembers();
                populateFormSelects(); // 更新表單選項
            } catch (parseError) {
                console.error('JSON 解析錯誤:', parseError);
                window.loadMembersError = `JSON 解析錯誤: ${parseError.message}`;
                throw parseError;
            }
        } else {
            const errorText = await response.text();
            console.error('API 錯誤回應:', errorText);
            throw new Error(`載入會員列表失敗，狀態碼: ${response.status}, 錯誤: ${errorText}`);
        }
    } catch (error) {
        console.error('載入會員失敗:', error);
        window.loadMembersError = error.message;
        showAlert('載入會員列表失敗', 'error');
    }
}

// 載入引薦列表
async function loadReferrals() {
    try {
        const response = await fetch('/api/referrals', {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });
        
        if (response.ok) {
            referrals = await response.json();
            displayReferrals();
        } else {
            throw new Error('載入引薦列表失敗');
        }
    } catch (error) {
        console.error('載入引薦失敗:', error);
        showAlert('載入引薦列表失敗', 'error');
    }
}

// 載入會議列表
async function loadMeetings() {
    try {
        const response = await fetch('/api/meetings', {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('token')}`
            }
        });
        
        if (response.ok) {
            meetings = await response.json();
            displayMeetings();
        } else {
            throw new Error('載入會議列表失敗');
        }
    } catch (error) {
        console.error('載入會議失敗:', error);
        showAlert('載入會議列表失敗', 'error');
    }
}

// 更新儀表板統計
function updateDashboard() {
    // 計算總引薦金額
    const totalAmount = referrals
        .filter(r => r.status === 'completed')
        .reduce((sum, r) => sum + r.amount, 0);
    
    // 計算本月數據
    const currentMonth = new Date().getMonth();
    const currentYear = new Date().getFullYear();
    
    const monthlyReferralsCount = referrals.filter(r => {
        const referralDate = new Date(r.date);
        return referralDate.getMonth() === currentMonth && referralDate.getFullYear() === currentYear;
    }).length;
    
    const monthlyMeetingsCount = meetings.filter(m => {
        const meetingDate = new Date(m.date);
        return meetingDate.getMonth() === currentMonth && meetingDate.getFullYear() === currentYear;
    }).length;
    
    // 計算統計數據
    const stats = {
        totalReferrals: referrals.length,
        completedReferrals: referrals.filter(r => r.status === 'completed').length,
        totalAmount: totalAmount,
        totalMeetings: meetings.length,
        upcomingMeetings: meetings.filter(m => m.status === 'upcoming' || m.status === 'scheduled').length,
        totalMembers: members.length,
        monthlyReferrals: monthlyReferralsCount,
        monthlyMeetings: monthlyMeetingsCount
    };
    
    // 更新DOM - 使用正確的元素ID
    const totalReferralAmountEl = document.getElementById('totalReferralAmount');
    const activeMembersEl = document.getElementById('activeMembers');
    const monthlyReferralsEl = document.getElementById('monthlyReferrals');
    const monthlyMeetingsEl = document.getElementById('monthlyMeetings');
    
    if (totalReferralAmountEl) {
        totalReferralAmountEl.textContent = `NT$ ${stats.totalAmount.toLocaleString()}`;
    }
    if (activeMembersEl) {
        activeMembersEl.textContent = stats.totalMembers;
    }
    if (monthlyReferralsEl) {
        monthlyReferralsEl.textContent = stats.monthlyReferrals;
    }
    if (monthlyMeetingsEl) {
        monthlyMeetingsEl.textContent = stats.monthlyMeetings;
    }
}

// 載入最近活動
function loadRecentActivities() {
    const activitiesContainer = document.getElementById('recentActivities');
    
    // 合併引薦和面談活動
    const activities = [];
    
    referrals.forEach(r => {
        const referrer = members.find(m => m.id === r.referrer_id) || 
                         { name: r.referrer_name || '未知引薦人' };
        const referee = members.find(m => m.id === r.referee_id) || 
                        { name: r.referee_name || '未知被引薦人' };
        activities.push({
            type: 'referral',
            title: '新增引薦',
            description: `${referrer.name} 引薦 ${referee.name}`,
            amount: r.amount,
            date: r.date,
            status: r.status
        });
    });
    
    meetings.forEach(m => {
        // 修復字段名稱：使用下劃線格式
        const participant1 = members.find(mem => mem.id === m.participant1_id) || 
                             { name: m.participant1_name || '未知參與者' };
        const participant2 = members.find(mem => mem.id === m.participant2_id) || 
                             { name: m.participant2_name || '未知參與者' };
        activities.push({
            type: 'meeting',
            title: '商務面談',
            description: `${participant1.name} 與 ${participant2.name} 的面談`,
            date: m.date,
            status: m.status
        });
    });
    
    // 按日期排序
    activities.sort((a, b) => new Date(b.date) - new Date(a.date));
    
    // 只顯示最近5個活動
    const recentActivities = activities.slice(0, 5);
    
    if (recentActivities.length === 0) {
        activitiesContainer.innerHTML = '<div class="empty-state"><p>暫無最近活動</p></div>';
        return;
    }
    
    activitiesContainer.innerHTML = recentActivities.map(activity => `
        <div class="activity-item">
            <h4>${activity.title}</h4>
            <p>${activity.description}</p>
            ${activity.amount ? `<p><strong>金額：NT$ ${activity.amount.toLocaleString()}</strong></p>` : ''}
            <div class="activity-time">${formatDate(activity.date)}</div>
        </div>
    `).join('');
}

// 顯示引薦列表
function displayReferrals() {
    const referralList = document.getElementById('referralList');
    
    // 只顯示當前用戶相關的引薦記錄（作為引薦人或被引薦人）
    const userReferrals = referrals.filter(referral => {
        return currentUser && (
            referral.referrer_id === currentUser.id || 
            referral.referee_id === currentUser.id
        );
    });
    
    if (userReferrals.length === 0) {
        referralList.innerHTML = '<div class="empty-state"><i class="fas fa-handshake"></i><h3>暫無引薦記錄</h3><p>開始新增引薦來建立商業網絡</p></div>';
        return;
    }
    
    referralList.innerHTML = userReferrals.map(referral => {
        // 修復字段名稱：使用下劃線格式
        const referrer = members.find(m => m.id === referral.referrer_id) || 
                         { name: referral.referrer_name || '未知引薦人' };
        const referee = members.find(m => m.id === referral.referee_id) || 
                        { name: referral.referee_name || '未知被引薦人' };
        
        // 檢查當前用戶是否為被引薦人
        const isReferee = currentUser && referral.referee_id === currentUser.id;
        
        return `
            <div class="referral-item">
                <div class="referral-info">
                    <h4>${referrer.name} → ${referee.name}</h4>
                    <p>${referral.description}</p>
                </div>
                <div class="referral-amount">NT$ ${referral.amount.toLocaleString()}</div>
                <div class="referral-date">${formatDate(referral.date)}</div>
                <div class="status-badge status-${referral.status}">
                    ${getStatusText(referral.status)}
                </div>
                <div class="referral-actions">
                    ${referral.status === 'pending' ? 
                        (isReferee ? 
                            `<button class="btn btn-success btn-small" onclick="completeReferral(${referral.id})">完成</button>` :
                            `<button class="btn btn-secondary btn-small" disabled>等待被引薦人確認</button>`
                        ) : 
                        `<button class="btn btn-secondary btn-small" disabled>已完成</button>`
                    }
                </div>
            </div>
        `;
    }).join('');
    
    // 更新引薦摘要（基於用戶相關的引薦）
    updateReferralSummary(userReferrals);
}

// 更新引薦摘要
function updateReferralSummary(referralList = null) {
    // 如果沒有提供引薦列表，使用當前用戶相關的引薦
    const userReferrals = referralList || referrals.filter(referral => {
        return currentUser && (
            referral.referrer_id === currentUser.id || 
            referral.referee_id === currentUser.id
        );
    });
    
    const totalAmount = userReferrals
        .filter(r => r.status === 'completed')
        .reduce((sum, r) => sum + r.amount, 0);
    
    const successfulCount = userReferrals.filter(r => r.status === 'completed').length;
    const pendingCount = userReferrals.filter(r => r.status === 'pending').length;
    
    document.getElementById('totalAmount').textContent = `NT$ ${totalAmount.toLocaleString()}`;
    document.getElementById('successfulReferrals').textContent = successfulCount;
    document.getElementById('pendingReferrals').textContent = pendingCount;
}

// 顯示面談列表
function displayMeetings(filter = 'all') {
    const meetingList = document.getElementById('meetingList');
    
    // 只顯示當前用戶相關的面談記錄（作為參與者1或參與者2）
    const userMeetings = meetings.filter(meeting => {
        return currentUser && (
            meeting.participant1_id === currentUser.id || 
            meeting.participant2_id === currentUser.id
        );
    });
    
    let filteredMeetings = userMeetings;
    
    if (filter === 'upcoming') {
        filteredMeetings = userMeetings.filter(m => m.status === 'upcoming');
    } else if (filter === 'completed') {
        filteredMeetings = userMeetings.filter(m => m.status === 'completed');
    }
    
    if (filteredMeetings.length === 0) {
        meetingList.innerHTML = '<div class="empty-state"><i class="fas fa-calendar"></i><h3>暫無面談記錄</h3><p>安排新的商務面談來促進交流</p></div>';
        return;
    }
    
    meetingList.innerHTML = filteredMeetings.map(meeting => {
        // 修復字段名稱：使用下劃線格式
        const participant1 = members.find(m => m.id === meeting.participant1_id) || 
                             { name: meeting.participant1_name || '未知參與者' };
        const participant2 = members.find(m => m.id === meeting.participant2_id) || 
                             { name: meeting.participant2_name || '未知參與者' };
        
        return `
            <div class="meeting-item">
                <div class="meeting-info">
                    <h4>${meeting.purpose || '商務面談'}</h4>
                    <p><i class="fas fa-map-marker-alt"></i> ${meeting.location}</p>
                    ${meeting.notes ? `<p><i class="fas fa-sticky-note"></i> ${meeting.notes}</p>` : ''}
                </div>
                <div class="meeting-participants">
                    <div class="participant">${participant1.name}</div>
                    <div class="participant">${participant2.name}</div>
                </div>
                <div class="meeting-date">${formatDateTime(meeting.date)}</div>
                <div class="status-badge status-${meeting.status}">
                    ${getStatusText(meeting.status)}
                </div>
            </div>
        `;
    }).join('');
}

// 顯示會員列表
function displayMembers(searchTerm = '') {
    const memberGrid = document.getElementById('memberGrid');
    
    let filteredMembers = members;
    
    if (searchTerm) {
        filteredMembers = members.filter(member => 
            member.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            member.company.toLowerCase().includes(searchTerm.toLowerCase())
        );
    }
    
    if (filteredMembers.length === 0) {
        memberGrid.innerHTML = '<div class="empty-state"><i class="fas fa-users"></i><h3>找不到符合條件的會員</h3></div>';
        return;
    }
    
    memberGrid.innerHTML = filteredMembers.map(member => `
        <div class="member-card">
            <div class="member-header">
                <div class="member-avatar">
                    ${member.name.charAt(0)}
                </div>
                <div class="member-info">
                    <h4>${member.name}</h4>
                    <p>${member.position}</p>
                </div>
            </div>
            <div class="member-details">
                <p><i class="fas fa-building"></i> ${member.company}</p>
                <p><i class="fas fa-industry"></i> ${member.industry}</p>
                <p><i class="fas fa-phone"></i> ${member.phone}</p>
                <p><i class="fas fa-envelope"></i> ${member.email}</p>
                <p><i class="fas fa-star"></i> ${member.expertise}</p>
            </div>
            <div class="member-actions">
                <button class="btn btn-primary btn-small" onclick="initiateMeeting(${member.id})">
                    <i class="fas fa-calendar-plus"></i> 安排面談
                </button>
                <button class="btn btn-secondary btn-small" onclick="initiateReferral(${member.id})">
                    <i class="fas fa-handshake"></i> 引薦
                </button>
            </div>
        </div>
    `).join('');
}

// 填充表單選項
function populateFormSelects() {
    window.populateFormSelectsCalled = new Date().toLocaleTimeString();
    console.log('populateFormSelects 被調用，會員數量:', members.length);
    
    // 填充被引薦人選項
    const refereeSelect = document.getElementById('refereeName');
    if (refereeSelect) {
        refereeSelect.innerHTML = '<option value="">選擇被引薦人</option>';
        
        let addedCount = 0;
        members.forEach(member => {
            // 排除當前用戶
            if (currentUser && member.id !== currentUser.id) {
                const option = document.createElement('option');
                option.value = member.id;
                option.textContent = member.name;
                refereeSelect.appendChild(option);
                addedCount++;
                console.log(`添加選項: ${member.name} (ID: ${member.id})`);
            }
        });
        
        window.refereeOptionsAdded = addedCount;
        console.log(`總共添加了 ${addedCount} 個被引薦人選項`);
    } else {
        console.error('找不到 refereeName 元素');
        window.refereeSelectNotFound = true;
    }
    
    // 填充面談參與者2選項
    const participant2Select = document.getElementById('participant2');
    
    if (participant2Select) {
        participant2Select.innerHTML = '<option value="">選擇參與者</option>';
        
        members.forEach(member => {
            // 排除當前用戶，避免自己與自己面談
            if (!currentUser || member.id !== currentUser.id) {
                const option = document.createElement('option');
                option.value = member.id;
                option.textContent = member.name;
                participant2Select.appendChild(option);
            }
        });
    }
}

// 顯示引薦表單
function showReferralForm() {
    // 確保表單選項是最新的
    populateFormSelects();
    
    document.getElementById('referralModal').style.display = 'block';
    
    // 更新調試信息
    updateDebugInfo();
    
    // 自動設定當前用戶為引薦人
    if (currentUser) {
        document.getElementById('referrerName').value = currentUser.name;
        document.getElementById('referrerId').value = currentUser.id;
    }
}

// 更新調試信息
function updateDebugInfo() {
    const debugContent = document.getElementById('debugContent');
    if (!debugContent) return;
    
    let debugInfo = '';
    
    // 檢查認證狀態
    const token = localStorage.getItem('token');
    const userInfo = localStorage.getItem('userInfo');
    
    debugInfo += `🔐 認證狀態:\n`;
    debugInfo += `  - Token: ${token ? '✅ 存在' : '❌ 不存在'}\n`;
    debugInfo += `  - UserInfo: ${userInfo ? '✅ 存在' : '❌ 不存在'}\n`;
    
    if (token) {
        debugInfo += `  - Token長度: ${token.length}\n`;
    }
    
    // 檢查當前用戶
    debugInfo += `\n👤 當前用戶:\n`;
    if (currentUser) {
        debugInfo += `  - ID: ${currentUser.id}\n`;
        debugInfo += `  - 姓名: ${currentUser.name}\n`;
        debugInfo += `  - 信箱: ${currentUser.email}\n`;
    } else {
        debugInfo += `  - ❌ 沒有當前用戶資訊\n`;
    }
    
    // 檢查會員數據
    debugInfo += `\n👥 會員數據:\n`;
    debugInfo += `  - 會員陣列長度: ${members.length}\n`;
    if (members.length > 0) {
        debugInfo += `  - 會員列表:\n`;
        members.forEach((member, index) => {
            debugInfo += `    ${index + 1}. ${member.name} (ID: ${member.id})\n`;
        });
    } else {
        debugInfo += `  - ❌ 沒有會員數據\n`;
    }
    
    // 檢查下拉選單
    const refereeName = document.getElementById('refereeName');
    debugInfo += `\n📋 下拉選單狀態:\n`;
    if (refereeName) {
        debugInfo += `  - 選項數量: ${refereeName.options.length}\n`;
        for (let i = 0; i < refereeName.options.length; i++) {
            debugInfo += `    ${i}. "${refereeName.options[i].text}" (value: ${refereeName.options[i].value})\n`;
        }
    } else {
        debugInfo += `  - ❌ 找不到下拉選單元素\n`;
    }
    
    // 檢查API調用狀態
    debugInfo += `\n🔄 最近的API調用:\n`;
    debugInfo += `  - loadData 調用時間: ${window.loadDataCalled || '未調用'}\n`;
    debugInfo += `  - loadMembers 調用時間: ${window.loadMembersCalled || '未調用'}\n`;
    debugInfo += `  - loadMembers 錯誤: ${window.loadMembersError || '無'}\n`;
    debugInfo += `  - 會員載入時間: ${window.membersLoadedAt || '未載入'}\n`;
    debugInfo += `  - 會員數量: ${window.membersCount || 0}\n`;
    debugInfo += `  - populateFormSelects 調用時間: ${window.populateFormSelectsCalled || '未調用'}\n`;
    debugInfo += `  - 添加的選項數量: ${window.refereeOptionsAdded || 0}\n`;
    debugInfo += `  - refereeName 元素未找到: ${window.refereeSelectNotFound ? '是' : '否'}\n`;
    
    debugContent.innerHTML = debugInfo.replace(/\n/g, '<br>');
}

// 顯示面談表單
function showMeetingForm() {
    // 確保表單選項是最新的
    populateFormSelects();
    
    document.getElementById('meetingModal').style.display = 'block';
    
    // 自動設定當前用戶為參與者1
    if (currentUser) {
        document.getElementById('participant1Name').value = currentUser.name;
        document.getElementById('participant1').value = currentUser.id;
    }
}

// 關閉模態框
function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
    
    // 重置表單
    if (modalId === 'referralModal') {
        document.getElementById('referralForm').reset();
    } else if (modalId === 'meetingModal') {
        document.getElementById('meetingForm').reset();
    }
}

// 搜尋會員
function searchMembers() {
    const searchTerm = document.getElementById('memberSearch').value;
    loadMembers(searchTerm);
}

// 顯示面談標籤
function showMeetingTab(filter) {
    // 更新標籤狀態
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    
    // 載入對應的面談列表
    loadMeetings(filter);
}

// 完成引薦
async function completeReferral(referralId) {
    const referral = referrals.find(r => r.id === referralId);
    if (!referral) {
        showAlert('找不到指定的引薦記錄', 'error');
        return;
    }
    
    // 檢查當前用戶是否為被引薦人
    if (!currentUser || referral.referee_id !== currentUser.id) {
        showAlert('只有被引薦人才能標記引薦為完成', 'error');
        return;
    }
    
    try {
        const token = localStorage.getItem('token');
        const response = await fetch(`/api/referrals/${referralId}/complete`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            // 重新載入數據以確保同步
            await loadData();
            showAlert('引薦已標記為完成！', 'success');
        } else {
            showAlert(result.message || '標記引薦完成失敗', 'error');
        }
    } catch (error) {
        console.error('完成引薦錯誤:', error);
        showAlert('標記引薦完成時發生錯誤', 'error');
    }
}

// 從會員卡片發起面談
function initiateMeeting(memberId) {
    showMeetingForm();
    document.getElementById('participant2').value = memberId;
}

// 從會員卡片發起引薦
function initiateReferral(memberId) {
    showReferralForm();
    document.getElementById('referrerName').value = memberId;
}

// 表單提交處理
document.getElementById('referralForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const referralData = {
        referee_id: parseInt(formData.get('refereeName') || document.getElementById('refereeName').value),
        amount: parseInt(formData.get('referralAmount') || document.getElementById('referralAmount').value),
        description: formData.get('referralDescription') || document.getElementById('referralDescription').value
    };
    
    // 驗證
    if (!referralData.referee_id || !referralData.amount) {
        showAlert('請填寫所有必填欄位', 'error');
        return;
    }
    
    try {
        const token = localStorage.getItem('token');
        const response = await fetch('/api/referrals', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(referralData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            closeModal('referralModal');
            // 重新載入數據以確保同步
            await loadData();
            showAlert(result.message, 'success');
        } else {
            showAlert(result.message || '新增引薦失敗', 'error');
        }
    } catch (error) {
        console.error('新增引薦錯誤:', error);
        showAlert('新增引薦時發生錯誤', 'error');
    }
});

document.getElementById('meetingForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    const meetingData = {
        participant1_id: parseInt(formData.get('participant1') || document.getElementById('participant1').value),
        participant2_id: parseInt(formData.get('participant2') || document.getElementById('participant2').value),
        date: formData.get('meetingDate') || document.getElementById('meetingDate').value,
        location: formData.get('meetingLocation') || document.getElementById('meetingLocation').value,
        purpose: formData.get('meetingPurpose') || document.getElementById('meetingPurpose').value
    };
    
    // 驗證
    if (!meetingData.participant1_id || !meetingData.participant2_id || !meetingData.date || !meetingData.location) {
        showAlert('請填寫所有必填欄位', 'error');
        return;
    }
    
    if (meetingData.participant1_id === meetingData.participant2_id) {
        showAlert('面談參與者不能是同一人', 'error');
        return;
    }
    
    try {
        const token = localStorage.getItem('token');
        const response = await fetch('/api/meetings', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(meetingData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            closeModal('meetingModal');
            // 重新載入數據以確保同步
            await loadData();
            showAlert('面談已成功安排！', 'success');
        } else {
            showAlert(result.message || '安排面談失敗', 'error');
        }
    } catch (error) {
        console.error('安排面談錯誤:', error);
        showAlert('安排面談時發生錯誤', 'error');
    }
});

// 工具函數
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-TW');
}

function formatDateTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('zh-TW');
}

function getStatusText(status) {
    const statusMap = {
        'pending': '進行中',
        'completed': '已完成',
        'cancelled': '已取消',
        'upcoming': '即將到來'
    };
    return statusMap[status] || status;
}

function showAlert(message, type) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    
    // 插入到頁面頂部
    const main = document.querySelector('.main');
    main.insertBefore(alertDiv, main.firstChild);
    
    // 3秒後自動移除
    setTimeout(() => {
        alertDiv.remove();
    }, 3000);
}

// 點擊模態框外部關閉
window.addEventListener('click', function(event) {
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
});

// 搜尋框回車事件
document.getElementById('memberSearch').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        searchMembers();
    }
});