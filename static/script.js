// 全局登录态
let isLogin = false;
let currentUser = null;
let currentHistoryPage = 1;
const historyPerPage = 10;

// 页面加载时校验登录态
window.onload = function() {
    checkLoginStatus();
};

// 校验登录态
async function checkLoginStatus() {
    const userInfo = localStorage.getItem('userInfo');
    if (userInfo) {
        try {
            currentUser = JSON.parse(userInfo);
            isLogin = true;
            showMainContent();
            // 根据管理员身份显示管理标签
            if (currentUser.is_admin) {
                document.getElementById('btn-admin').classList.remove('hidden');
            }
        } catch (e) {
            localStorage.removeItem('userInfo');
            showAuthModal();
        }
    } else {
        showAuthModal();
    }
}

function showAuthModal() {
    document.getElementById('auth-modal').classList.remove('hidden');
    document.getElementById('main-content').classList.add('hidden');
}

function showMainContent() {
    document.getElementById('auth-modal').classList.add('hidden');
    document.getElementById('main-content').classList.remove('hidden');
    document.getElementById('user-name').textContent = currentUser.username;
}

function switchAuthTab(tabType) {
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const loginBtn = document.getElementById('login-tab-btn');
    const registerBtn = document.getElementById('register-tab-btn');

    if (tabType === 'login') {
        loginForm.classList.remove('hidden');
        loginForm.classList.add('block');
        registerForm.classList.add('hidden');
        registerForm.classList.remove('block');
        loginBtn.classList.remove('text-slate-500', 'border-transparent');
        loginBtn.classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        registerBtn.classList.remove('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        registerBtn.classList.add('text-slate-500', 'border-transparent');
        document.getElementById('login-error').classList.add('hidden');
    } else {
        registerForm.classList.remove('hidden');
        registerForm.classList.add('block');
        loginForm.classList.add('hidden');
        loginForm.classList.remove('block');
        registerBtn.classList.remove('text-slate-500', 'border-transparent');
        registerBtn.classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        loginBtn.classList.remove('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        loginBtn.classList.add('text-slate-500', 'border-transparent');
        document.getElementById('register-error').classList.add('hidden');
    }
}

async function handleLogin() {
    const account = document.getElementById('login-account').value.trim();
    const password = document.getElementById('login-password').value.trim();
    const errorEl = document.getElementById('login-error');
    if (!account || !password) {
        errorEl.textContent = '账号和密码不能为空';
        errorEl.classList.remove('hidden');
        return;
    }
    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ account, password })
        });
        const data = await response.json();
        if (data.error) {
            errorEl.textContent = data.error;
            errorEl.classList.remove('hidden');
        } else if (data.success) {
            currentUser = data.user_info;
            localStorage.setItem('userInfo', JSON.stringify(currentUser));
            isLogin = true;
            showMainContent();
            if (currentUser.is_admin) {
                document.getElementById('btn-admin').classList.remove('hidden');
            }
        }
    } catch (e) {
        errorEl.textContent = '网络异常，请重试';
        errorEl.classList.remove('hidden');
    }
}

async function handleRegister() {
    const username = document.getElementById('register-username').value.trim();
    const email = document.getElementById('register-email').value.trim();
    const password = document.getElementById('register-password').value.trim();
    const errorEl = document.getElementById('register-error');
    if (!username || !email || !password) {
        errorEl.textContent = '用户名、邮箱、密码不能为空';
        errorEl.classList.remove('hidden');
        return;
    }
    if (password.length < 6) {
        errorEl.textContent = '密码长度不能少于6位';
        errorEl.classList.remove('hidden');
        return;
    }
    try {
        const response = await fetch('/api/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });
        const data = await response.json();
        if (data.error) {
            errorEl.textContent = data.error;
            errorEl.classList.remove('hidden');
        } else if (data.success) {
            alert('注册成功，请登录');
            switchAuthTab('login');
            document.getElementById('register-username').value = '';
            document.getElementById('register-email').value = '';
            document.getElementById('register-password').value = '';
        }
    } catch (e) {
        errorEl.textContent = '网络异常，请重试';
        errorEl.classList.remove('hidden');
    }
}

function handleLogout() {
    localStorage.removeItem('userInfo');
    currentUser = null;
    isLogin = false;
    fetch('/api/logout', { method: 'POST' }).finally(() => {
        showAuthModal();
        document.getElementById('login-account').value = '';
        document.getElementById('login-password').value = '';
        document.getElementById('btn-admin').classList.add('hidden');
    });
}

function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => {
        el.classList.add('hidden');
        el.classList.remove('block');
    });
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        btn.classList.add('text-slate-500', 'border-transparent');
    });
    const activePanel = document.getElementById(tabId);
    if (activePanel) {
        activePanel.classList.remove('hidden');
        activePanel.classList.add('block');
    }

    if (tabId === 'text-tab') {
        document.getElementById('btn-text').classList.remove('text-slate-500', 'border-transparent');
        document.getElementById('btn-text').classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
    } else if (tabId === 'api-tab') {
        document.getElementById('btn-api').classList.remove('text-slate-500', 'border-transparent');
        document.getElementById('btn-api').classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
    } else if (tabId === 'history-tab') {
        document.getElementById('btn-history').classList.remove('text-slate-500', 'border-transparent');
        document.getElementById('btn-history').classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        currentHistoryPage = 1;
        loadHistory();
    } else if (tabId === 'keywords-tab') {
        document.getElementById('btn-keywords').classList.remove('text-slate-500', 'border-transparent');
        document.getElementById('btn-keywords').classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        loadKeywords();
    } else if (tabId === 'admin-tab') {
        document.getElementById('btn-admin').classList.remove('text-slate-500', 'border-transparent');
        document.getElementById('btn-admin').classList.add('text-tech-cyan', 'border-tech-cyan', 'bg-tech-cyan/10');
        loadAdminUsers();
    }
}

function toggleLoading(show) {
    const loader = document.getElementById('loading');
    if (show) loader.classList.remove('hidden');
    else loader.classList.add('hidden');
}

function getResultHtml(result, prob) {
    const isSpam = result === '垃圾邮件';
    const themeClass = isSpam
        ? 'from-red-600 to-red-900 border-red-500 shadow-[0_0_15px_rgba(220,38,38,0.5)]'
        : 'from-green-500 to-green-800 border-green-400 shadow-[0_0_15px_rgba(34,197,94,0.5)]';
    const icon = isSpam ? 'fa-ban' : 'fa-check-circle';
    return `
        <div class="p-6 rounded-xl bg-[#07101E] border border-tech-border text-center scan-line">
            <div class="inline-flex items-center gap-2 px-8 py-2 rounded-full bg-gradient-to-r ${themeClass} border text-white font-bold text-xl mb-4">
                <i class="fas ${icon}"></i> ${result}
            </div>
            <p class="text-lg text-slate-300 mb-2">
                系统判定为垃圾邮件的概率：<strong class="text-2xl ${isSpam ? 'text-red-400' : 'text-green-400'}">${(prob * 100).toFixed(2)}%</strong>
            </p>
            <div class="text-tech-cyan/80 text-sm mt-3 bg-tech-blue/10 inline-block px-4 py-1.5 rounded-lg border border-tech-blue/20">
                <i class="fas fa-info-circle"></i> 根据模型设定，当概率 <b>> 70%</b> 时将被系统拦截标注为垃圾邮件
            </div>
        </div>
    `;
}

async function predictText() {
    if (!isLogin) { alert('请先登录！'); showAuthModal(); return; }
    const content = document.getElementById('email-content').value.trim();
    if (!content) { alert("请输入邮件正文后再进行检测！"); return; }
    toggleLoading(true);
    const resultBox = document.getElementById('text-result');
    resultBox.classList.add('hidden');
    try {
        const response = await fetch('/api/predict_text', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ content })
        });
        const data = await response.json();
        if (data.error) {
            if (data.error.includes('未登录')) {
                localStorage.removeItem('userInfo');
                isLogin = false;
                showAuthModal();
                alert('登录态失效，请重新登录');
            } else alert("错误：" + data.error);
        } else {
            resultBox.innerHTML = getResultHtml(data.result, data.probability);
            resultBox.classList.remove('hidden');
        }
    } catch (error) {
        alert("网络请求失败，请确保后台服务已启动。");
    } finally {
        toggleLoading(false);
    }
}

async function fetchAndPredict163() {
    if (!isLogin) { alert('请先登录！'); showAuthModal(); return; }
    const email = document.getElementById('email-user').value.trim();
    const password = document.getElementById('email-pass').value.trim();
    const count = document.getElementById('email-count').value;
    toggleLoading(true);
    const resultContainer = document.getElementById('api-result');
    resultContainer.classList.add('hidden');
    resultContainer.innerHTML = '';
    try {
        const response = await fetch('/api/fetch_163', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password, count })
        });
        const data = await response.json();
        if (data.error) {
            if (data.error.includes('未登录')) {
                localStorage.removeItem('userInfo');
                isLogin = false;
                showAuthModal();
                alert('登录态失效，请重新登录');
            } else alert(data.error);
        } else if (data.success && data.data.length > 0) {
            let htmlContent = `
                <div class="flex items-center justify-between mb-4 border-b border-tech-border/50 pb-3">
                    <h3 class="text-lg font-bold text-tech-cyan"><i class="fas fa-inbox"></i> 最新检测结果</h3>
                    <span class="text-xs text-tech-cyan bg-tech-cyan/10 px-2 py-1 rounded border border-tech-cyan/20">判定规则: > 70% 为垃圾邮件</span>
                </div><div class="space-y-4">
            `;
            data.data.forEach((emailItem, index) => {
                const isSpam = emailItem.result === '垃圾邮件';
                const cardBorder = isSpam ? 'border-red-500/40' : 'border-green-500/40';
                const tagStyle = isSpam ? 'bg-red-500/20 text-red-400 border-red-500/50' : 'bg-green-500/20 text-green-400 border-green-500/50';
                htmlContent += `
                    <div class="bg-[#07101E] border ${cardBorder} rounded-xl p-4 transition-all hover:-translate-y-1 hover:shadow-[0_4px_15px_rgba(0,136,255,0.2)]">
                        <div class="flex justify-between items-start mb-2">
                            <div class="flex-1 pr-4">
                                <div class="font-bold text-slate-200 text-base mb-1 truncate">${index+1}. ${emailItem.subject}</div>
                                <div class="text-xs text-slate-400">发件人：${emailItem.sender}</div>
                            </div>
                            <div class="flex-shrink-0">
                                <span class="inline-block px-2 py-1 rounded border ${tagStyle} text-xs font-bold">
                                    ${emailItem.result} (${(emailItem.probability * 100).toFixed(1)}%)
                                </span>
                            </div>
                        </div>
                        <div class="bg-black/30 rounded p-3 text-sm text-slate-500 border border-tech-border/30 line-clamp-2">
                            ${emailItem.content_preview || '<span class="italic">（此邮件无纯文本正文）</span>'}
                        </div>
                    </div>
                `;
            });
            htmlContent += `</div>`;
            resultContainer.innerHTML = htmlContent;
            resultContainer.classList.remove('hidden');
        }
    } catch (error) {
        alert("抓取失败，请检查网络或后台报错日志。");
    } finally {
        toggleLoading(false);
    }
}

// ========== 历史记录 ==========
async function loadHistory(page = 1) {
    if (!isLogin) { alert('请先登录！'); showAuthModal(); return; }
    const listContainer = document.getElementById('history-list');
    const paginationContainer = document.getElementById('history-pagination');
    listContainer.innerHTML = '<div class="text-center text-slate-500 py-8"><i class="fas fa-spinner fa-spin mr-2"></i>加载中...</div>';
    try {
        const response = await fetch(`/api/history?page=${page}&per_page=${historyPerPage}`);
        const data = await response.json();
        if (data.error) {
            if (data.error.includes('未登录')) {
                localStorage.removeItem('userInfo');
                isLogin = false;
                showAuthModal();
                alert('登录态失效，请重新登录');
            } else {
                listContainer.innerHTML = `<div class="text-center text-red-400 py-8">${data.error}</div>`;
            }
            return;
        }
        if (data.data.length === 0) {
            listContainer.innerHTML = '<div class="text-center text-slate-500 py-8"><i class="fas fa-inbox mr-2"></i>暂无历史记录</div>';
            paginationContainer.innerHTML = '';
            return;
        }
        let html = '';
        data.data.forEach(item => {
            const isSpam = item.result === '垃圾邮件';
            const cardBorder = isSpam ? 'border-red-500/40' : 'border-green-500/40';
            const tagStyle = isSpam ? 'bg-red-500/20 text-red-400 border-red-500/50' : 'bg-green-500/20 text-green-400 border-green-500/50';
            const typeIcon = item.detection_type === '文本直测' ? 'fa-keyboard' : 'fa-envelope';
            html += `
                <div class="bg-[#07101E] border ${cardBorder} rounded-xl p-4 transition-all hover:shadow-[0_4px_15px_rgba(0,136,255,0.2)]">
                    <div class="flex justify-between items-start mb-2">
                        <div class="flex-1">
                            <div class="flex items-center gap-2 mb-1">
                                <i class="fas ${typeIcon} text-tech-cyan text-sm"></i>
                                <span class="text-xs text-slate-400">${item.detection_type}</span>
                                <span class="text-xs text-slate-500">${item.created_at}</span>
                            </div>
                            <div class="text-slate-300 text-sm mb-2 line-clamp-2">${item.content}</div>
                        </div>
                        <div class="flex-shrink-0 ml-3">
                            <span class="inline-block px-2 py-1 rounded border ${tagStyle} text-xs font-bold">
                                ${item.result} (${(item.probability * 100).toFixed(1)}%)
                            </span>
                        </div>
                    </div>
                </div>
            `;
        });
        listContainer.innerHTML = html;
        const totalPages = Math.ceil(data.total / data.per_page);
        currentHistoryPage = data.page;
        let paginationHtml = '';
        if (totalPages > 1) {
            paginationHtml += `
                <button ${currentHistoryPage === 1 ? 'disabled' : ''} onclick="loadHistory(${currentHistoryPage - 1})"
                    class="px-3 py-1 rounded bg-tech-border/50 hover:bg-tech-cyan/20 disabled:opacity-30 disabled:cursor-not-allowed">
                    <i class="fas fa-chevron-left"></i>
                </button>
                <span class="px-3 py-1 text-sm">${currentHistoryPage} / ${totalPages}</span>
                <button ${currentHistoryPage === totalPages ? 'disabled' : ''} onclick="loadHistory(${currentHistoryPage + 1})"
                    class="px-3 py-1 rounded bg-tech-border/50 hover:bg-tech-cyan/20 disabled:opacity-30 disabled:cursor-not-allowed">
                    <i class="fas fa-chevron-right"></i>
                </button>
            `;
        }
        paginationContainer.innerHTML = paginationHtml;
    } catch (error) {
        listContainer.innerHTML = '<div class="text-center text-red-400 py-8">加载失败，请重试</div>';
        paginationContainer.innerHTML = '';
    }
}

// ========== 黑白名单管理 ==========
async function loadKeywords() {
    if (!isLogin) { alert('请先登录！'); showAuthModal(); return; }
    const blackContainer = document.getElementById('blacklist-container');
    const whiteContainer = document.getElementById('whitelist-container');
    blackContainer.innerHTML = '<div class="text-center text-slate-500 py-4">加载中...</div>';
    whiteContainer.innerHTML = '<div class="text-center text-slate-500 py-4">加载中...</div>';

    try {
        const response = await fetch('/api/keywords');
        const data = await response.json();
        if (data.error) {
            alert(data.error);
            return;
        }
        const allKeywords = data.data.all;
        const blacklist = allKeywords.filter(k => k.type === 'black');
        const whitelist = allKeywords.filter(k => k.type === 'white');

        // 渲染黑名单
        if (blacklist.length === 0) {
            blackContainer.innerHTML = '<div class="text-center text-slate-500 py-4">暂无黑名单词语</div>';
        } else {
            let html = '';
            blacklist.forEach(kw => {
                html += `
                    <div class="flex items-center justify-between bg-black/30 rounded px-3 py-2 border border-red-500/20">
                        <span class="text-sm text-slate-300">${kw.keyword}</span>
                        <button onclick="deleteKeyword(${kw.id})" class="text-red-400 hover:text-red-300">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </div>
                `;
            });
            blackContainer.innerHTML = html;
        }

        // 渲染白名单
        if (whitelist.length === 0) {
            whiteContainer.innerHTML = '<div class="text-center text-slate-500 py-4">暂无白名单词语</div>';
        } else {
            let html = '';
            whitelist.forEach(kw => {
                html += `
                    <div class="flex items-center justify-between bg-black/30 rounded px-3 py-2 border border-green-500/20">
                        <span class="text-sm text-slate-300">${kw.keyword}</span>
                        <button onclick="deleteKeyword(${kw.id})" class="text-red-400 hover:text-red-300">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </div>
                `;
            });
            whiteContainer.innerHTML = html;
        }
    } catch (error) {
        blackContainer.innerHTML = '<div class="text-center text-red-400 py-4">加载失败</div>';
        whiteContainer.innerHTML = '<div class="text-center text-red-400 py-4">加载失败</div>';
    }
}

async function addKeyword(type) {
    const inputId = type === 'black' ? 'new-black-keyword' : 'new-white-keyword';
    const inputEl = document.getElementById(inputId);
    const keyword = inputEl.value.trim();
    if (!keyword) {
        alert('请输入词语');
        return;
    }
    try {
        const response = await fetch('/api/keywords', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ keyword, type })
        });
        const data = await response.json();
        if (data.error) {
            alert(data.error);
        } else {
            inputEl.value = '';
            loadKeywords();
        }
    } catch (error) {
        alert('添加失败，请重试');
    }
}

async function deleteKeyword(id) {
    if (!confirm('确定删除该关键词吗？')) return;
    try {
        const response = await fetch(`/api/keywords/${id}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.error) {
            alert(data.error);
        } else {
            loadKeywords();
        }
    } catch (error) {
        alert('删除失败，请重试');
    }
}

// ========== 管理员功能 ==========
async function loadAdminUsers() {
    if (!isLogin || !currentUser.is_admin) {
        alert('权限不足');
        return;
    }
    const container = document.getElementById('admin-users-list');
    container.innerHTML = '<div class="text-center text-slate-500 py-8"><i class="fas fa-spinner fa-spin mr-2"></i>加载中...</div>';
    try {
        const response = await fetch('/api/admin/users');
        const data = await response.json();
        if (data.error) {
            container.innerHTML = `<div class="text-center text-red-400 py-8">${data.error}</div>`;
            return;
        }
        if (data.data.length === 0) {
            container.innerHTML = '<div class="text-center text-slate-500 py-8">暂无用户</div>';
            return;
        }
        let html = '';
        data.data.forEach(user => {
            const isSelf = user.id === currentUser.id;
            const adminBadge = user.is_admin ? '<span class="ml-2 px-2 py-0.5 text-xs bg-tech-cyan/20 text-tech-cyan rounded border border-tech-cyan/50">管理员</span>' : '';
            html += `
                <div class="bg-[#07101E] border border-tech-border rounded-xl p-4 flex items-center justify-between">
                    <div class="flex-1">
                        <div class="flex items-center">
                            <span class="font-bold text-slate-200">${user.username}</span>
                            ${adminBadge}
                        </div>
                        <div class="text-xs text-slate-400 mt-1">${user.email}</div>
                        <div class="text-xs text-slate-500 mt-1">注册时间：${user.created_at}</div>
                    </div>
                    <div class="flex gap-2">
                        <button onclick="resetUserPassword(${user.id}, '${user.username}')" class="px-3 py-1 text-sm bg-tech-blue/20 hover:bg-tech-blue/40 text-tech-cyan rounded border border-tech-blue/50 transition" ${isSelf ? 'disabled' : ''}>
                            <i class="fas fa-key mr-1"></i>重置密码
                        </button>
                        <button onclick="deleteUser(${user.id}, '${user.username}')" class="px-3 py-1 text-sm bg-red-500/20 hover:bg-red-500/40 text-red-400 rounded border border-red-500/50 transition" ${isSelf ? 'disabled' : ''}>
                            <i class="fas fa-trash-alt mr-1"></i>删除
                        </button>
                    </div>
                </div>
            `;
        });
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="text-center text-red-400 py-8">加载失败，请重试</div>';
    }
}

async function resetUserPassword(userId, username) {
    if (!confirm(`确定将用户 ${username} 的密码重置为 123456 吗？`)) return;
    try {
        const response = await fetch(`/api/admin/user/${userId}/reset-password`, { method: 'POST' });
        const data = await response.json();
        if (data.error) {
            alert(data.error);
        } else {
            alert(data.msg);
            loadAdminUsers();
        }
    } catch (error) {
        alert('请求失败');
    }
}

async function deleteUser(userId, username) {
    if (!confirm(`确定要删除用户 ${username} 吗？此操作不可恢复！`)) return;
    try {
        const response = await fetch(`/api/admin/user/${userId}`, { method: 'DELETE' });
        const data = await response.json();
        if (data.error) {
            alert(data.error);
        } else {
            alert(data.msg);
            loadAdminUsers();
        }
    } catch (error) {
        alert('请求失败');
    }
}