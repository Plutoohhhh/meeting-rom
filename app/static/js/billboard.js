// 全局变量
let currentRoomIndex = 0;
let rooms = [];
let lastTabClickTime = 0;
let noticeTimeout = null;
const AUTO_SWITCH_DELAY = 60000; // 60秒

// 在弹窗打开时动态加载特定CSS
$('#loginModal').on('show.bs.modal', function () {
    $('head').append('<link rel="stylesheet" href="/static/css/style-custom.css" id="modal-style">');
});

// 在弹窗关闭时移除特定CSS
$('#loginModal').on('hidden.bs.modal', function () {
    $('#modal-style').remove();
});

// 获取通知
function fetchNotices() {
    fetch('/get_active_notices')
        .then(response => response.json())
        .then(notices => {
            const noticeList = document.getElementById('noticeList');
            const noticeBadge = document.getElementById('noticeBadge');

            // 更新通知徽章
            if (notices.length > 0 && noticeBadge) {
                noticeBadge.textContent = notices.length;
                noticeBadge.style.display = 'flex';
            } else if (noticeBadge) {
                noticeBadge.style.display = 'none';
            }

            // 清空现有内容
            noticeList.innerHTML = '';

            // 添加通知或显示空状态
            if (notices.length === 0) {
                noticeList.innerHTML = '<div class="namespace-notice-empty">暂无通知</div>';
                return;
            }

            notices.forEach(notice => {
                const noticeItem = document.createElement('div');
                noticeItem.className = 'namespace-notice-item';
                noticeItem.innerHTML = `
                    <div class="namespace-notice-item-title">${notice.title}</div>
                    <div class="namespace-notice-item-content">${notice.content}</div>
                    <div class="namespace-notice-item-date">有效期: ${notice.start_date} 至 ${notice.end_date}</div>
                `;
                noticeList.appendChild(noticeItem);
            });

            // 如果有新通知，自动显示面板10秒钟
            if (notices.length > 0) {
                showNoticePanel();

                // 10秒后自动隐藏
                if (noticeTimeout) {
                    clearTimeout(noticeTimeout);
                }
                noticeTimeout = setTimeout(hideNoticePanel, 10000);
            }
        })
        .catch(error => {
            console.error('获取通知失败:', error);
        });
}

// 显示通知面板
function showNoticePanel() {
    document.getElementById('noticePanel').style.display = 'block';
}

// 隐藏通知面板
function hideNoticePanel() {
    document.getElementById('noticePanel').style.display = 'none';
}

// 登录按钮点击事件
document.getElementById('loginButton').addEventListener('click', function () {
    // 发送AJAX请求检查登录状态
    fetch('/login_test', {
        method: 'GET',
        credentials: 'include' // 确保包含cookie
    })
    .then(response => response.json())
    .then(data => {
        if (data.logged_in) {
            // 用户已登录，跳转到home页面
            window.location.href = flaskData.homeUrl;
        } else {
            // 用户未登录，显示登录模态框
            var loginModal = new bootstrap.Modal(document.getElementById('loginModal'));
            loginModal.show();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        // 出错时也显示登录模态框
        var loginModal = new bootstrap.Modal(document.getElementById('loginModal'));
        loginModal.show();
    });
});

// 检查用户举报信息（添加频率控制）
function checkUserReports() {
    // 检查本地存储，判断是否在指定时间内已经显示过通知
    const lastCheck = localStorage.getItem('lastReportCheck');
    const now = new Date().getTime();
    const twelveHours = 12 * 60 * 60 * 1000; // 12小时

    if (lastCheck && (now - lastCheck < twelveHours)) {
        // 如果在12小时内已经显示过，则不再显示
        return;
    }

    fetch('/check_reports', {
        method: 'GET',
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.banned) {
            showBanNotification(data.message);
            // 记录本次通知时间
            localStorage.setItem('lastReportCheck', now);
        } else if (data.has_reports) {
            showReportNotification(data.reports);
            // 记录本次通知时间
            localStorage.setItem('lastReportCheck', now);
        }
    })
    .catch(error => console.error('检查举报信息失败:', error));
}

// 显示封禁通知
function showBanNotification(message) {
    // 创建一个全屏遮罩
    const overlay = document.createElement('div');
    overlay.style.position = 'fixed';
    overlay.style.top = '0';
    overlay.style.left = '0';
    overlay.style.width = '100%';
    overlay.style.height = '100%';
    overlay.style.backgroundColor = 'rgba(0, 0, 0, 0.8)';
    overlay.style.zIndex = '1000';
    overlay.style.display = 'flex';
    overlay.style.justifyContent = 'center';
    overlay.style.alignItems = 'center';

    // 创建通知内容
    const content = document.createElement('div');
    content.style.backgroundColor = 'white';
    content.style.padding = '20px';
    content.style.borderRadius = '10px';
    content.style.textAlign = 'center';
    content.style.maxWidth = '80%';

    const title = document.createElement('h3');
    title.textContent = '账号状态通知';
    title.style.color = '#ff4757';

    const messageEl = document.createElement('p');
    messageEl.textContent = message;
    messageEl.style.margin = '15px 0';

    const closeButton = document.createElement('button');
    closeButton.textContent = '确定';
    closeButton.style.padding = '8px 20px';
    closeButton.style.backgroundColor = '#007bff';
    closeButton.style.color = 'white';
    closeButton.style.border = 'none';
    closeButton.style.borderRadius = '5px';
    closeButton.style.cursor = 'pointer';
    closeButton.onclick = function() {
        document.body.removeChild(overlay);
    };

    content.appendChild(title);
    content.appendChild(messageEl);
    content.appendChild(closeButton);
    overlay.appendChild(content);
    document.body.appendChild(overlay);
}

// 显示举报通知（优化样式）
function showReportNotification(reports) {
    // 创建一个模态框
    const modal = document.createElement('div');
    modal.style.position = 'fixed';
    modal.style.top = '0';
    modal.style.left = '0';
    modal.style.width = '100%';
    modal.style.height = '100%';
    modal.style.backgroundColor = 'rgba(0, 0, 0, 0.7)';
    modal.style.zIndex = '1000';
    modal.style.display = 'flex';
    modal.style.justifyContent = 'center';
    modal.style.alignItems = 'center';
    modal.id = 'reportNotificationModal';

    // 创建通知内容
    const content = document.createElement('div');
    content.style.backgroundColor = 'white';
    content.style.padding = '25px';
    content.style.borderRadius = '12px';
    content.style.maxWidth = '90%';
    content.style.maxHeight = '80%';
    content.style.overflowY = 'auto';
    content.style.boxShadow = '0 5px 15px rgba(0,0,0,0.3)';

    const title = document.createElement('h4');
    title.textContent = '举报通知';
    title.style.color = '#ff7f00';
    title.style.marginBottom = '20px';
    title.style.textAlign = 'center';

    content.appendChild(title);

    // 添加每条举报信息
    if (reports && reports.length > 0) {
        const infoText = document.createElement('p');
        infoText.textContent = '您有以下被举报记录：';
        infoText.style.marginBottom = '15px';
        infoText.style.color = '#666';
        content.appendChild(infoText);

        reports.forEach((report, index) => {
            const reportItem = document.createElement('div');
            reportItem.style.marginBottom = '20px';
            reportItem.style.padding = '15px';
            reportItem.style.backgroundColor = '#f9f9f9';
            reportItem.style.borderRadius = '8px';
            reportItem.style.borderLeft = '4px solid #ff7f00';

            const type = document.createElement('p');
            type.textContent = `举报类型: ${report.report_type}`;
            type.style.margin = '8px 0';
            type.style.fontWeight = 'bold';
            type.style.color = '#d35400';

            const contentText = document.createElement('p');
            contentText.textContent = `举报内容: ${report.content}`;
            contentText.style.margin = '8px 0';
            contentText.style.lineHeight = '1.5';

            const time = document.createElement('p');
            time.textContent = `举报时间: ${report.time}`;
            time.style.margin = '8px 0';
            time.style.color = '#7f8c8d';
            time.style.fontSize = '0.9em';

            reportItem.appendChild(type);
            reportItem.appendChild(contentText);
            reportItem.appendChild(time);
            content.appendChild(reportItem);
        });
    } else {
        const noReports = document.createElement('p');
        noReports.textContent = '暂无举报记录';
        noReports.style.textAlign = 'center';
        noReports.style.color = '#7f8c8d';
        content.appendChild(noReports);
    }

    const closeButton = document.createElement('button');
    closeButton.textContent = '我知道了';
    closeButton.style.padding = '10px 25px';
    closeButton.style.backgroundColor = '#007bff';
    closeButton.style.color = 'white';
    closeButton.style.border = 'none';
    closeButton.style.borderRadius = '5px';
    closeButton.style.cursor = 'pointer';
    closeButton.style.marginTop = '20px';
    closeButton.style.display = 'block';
    closeButton.style.margin = '20px auto 0';
    closeButton.disabled = true; // 初始禁用

    // 3秒后启用关闭按钮
    setTimeout(() => {
        closeButton.disabled = false;
        closeButton.style.opacity = '1';
    }, 3000);

    closeButton.onclick = function() {
        document.body.removeChild(modal);
        // 记录本次查看时间
        localStorage.setItem('lastReportCheck', new Date().getTime());
    };

    content.appendChild(closeButton);
    modal.appendChild(content);
    document.body.appendChild(modal);

    // 添加关闭按钮的样式
    closeButton.style.opacity = '0.6';
    closeButton.style.transition = 'opacity 0.3s';
}

// 登录函数
function login() {
    const username = $('#username').val();
    const password = $('#password').val();

    // Send AJAX request to Flask
    $.ajax({
        url: '/login_submit',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ username: username, password: password }),
        success: function(response) {
            // Login successful, redirect to the home page
            window.location.href = response.redirect_url;
        },
        error: function(xhr) {
            // Display error message
            const response = xhr.responseJSON;
            $('#loginStatus').text(response.message).show();
        }
    });
}

// 更新时钟
function updateClock() {
    const now = new Date();

    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const date = `${year}-${month}-${day}`;

    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    const seconds = String(now.getSeconds()).padStart(2, '0');
    const time = `${hours}:${minutes}:${seconds}`;

    // 使用 <br> 分行顯示日期和時間
    document.getElementById('digitalClock').innerHTML = `${date}<br>${time}`;
}

// 获取会议室数据
async function fetchRoomsData() {
    try {
        const response = await fetch('/api/data');
        if (!response.ok) {
            throw new Error('网络响应失败');
        }
        rooms = await response.json();
        generateRoomTabs();
        switchRoom();
    } catch (error) {
        console.error('获取会议室数据失败:', error);
    }
}

// 获取会议室数据（简化版）
async function fetchRoomsDataT() {
    try {
        const response = await fetch('/api/data');
        if (!response.ok) {
            throw new Error('网络响应失败');
        }
        rooms = await response.json();
    } catch (error) {
        console.error('获取会议室数据失败:', error);
    }
}

// 生成会议室标签
function generateRoomTabs() {
    const roomTabs = document.getElementById('roomTabs');
    roomTabs.innerHTML = '';
    rooms.forEach(room => {
        const li = document.createElement('li');
        li.className = 'nav-item';
        const a = document.createElement('a');
        a.className = 'nav-link';
        a.href = '#';
        a.setAttribute('data-room', room.name);
        a.textContent = room.name;
        li.appendChild(a);
        roomTabs.appendChild(li);
    });

    // 添加事件委托，监听所有动态生成的会议室标签点击事件
    document.getElementById('roomTabs').addEventListener('click', (event) => {
        if (event.target && event.target.matches('.nav-link')) {
            const roomName = event.target.getAttribute('data-room');
            const room = rooms.find(r => r.name === roomName);
            showRoomSchedule(room);

            // 更新点击时间并暂停自动切换60秒
            lastTabClickTime = Date.now();
        }
    });
}

// 显示会议室日程
function showRoomSchedule(room) {
    // 更新后显示
    fetchRoomsDataT();

    console.log("会议室数据:", room);

    const mainContent = document.getElementById('mainContent');
    const overlay2 = document.getElementById('statusOverlay');

    // 获取当前日期和时间
    const now = new Date();
    const currentYear = now.getFullYear();
    const currentMonth = now.getMonth() + 1;
    const currentDate = now.getDate();
    const currentHour = now.getHours();
    const currentMinutes = now.getMinutes();

    // 日期格式化函数
    const formatDate = date => {
        const [year, month, day] = date.split('-').map(Number);
        return { year, month, day };
    };

    // 检查当前时间和日期是否有会议进行
    let currentMeeting = null;

    room.schedule.forEach(s => {
        console.log("日程项:", s);

        const meetingDate = formatDate(s.date);

        // 首先判断日期是否匹配
        if (meetingDate.year === currentYear && meetingDate.month === currentMonth && meetingDate.day === currentDate) {
            // 提取会议时间段的开始和结束时间
            const [startHour, startMinutes] = s.time.split('-')[0].split(':').map(Number);
            const [endHour, endMinutes] = s.time.split('-')[1].split(':').map(Number);

            // 判断当前时间是否在该时间段内
            if ((currentHour > startHour || (currentHour === startHour && currentMinutes >= startMinutes)) &&
                (currentHour < endHour || (currentHour === endHour && currentMinutes <= endMinutes))) {
                currentMeeting = s;
            }
        }
    });

    // 更新页面显示
    if (currentMeeting) {
        mainContent.querySelector('.namespace-room-status').textContent = `当前会议进行中: ${currentMeeting.category} - ${currentMeeting.item} - ${currentMeeting.department}`;
        overlay2.classList.remove('green');
        overlay2.classList.add('red');
    } else {
        mainContent.querySelector('.namespace-room-status').textContent = '当前会议室状态: OPEN';
        overlay2.classList.remove('red');
        overlay2.classList.add('green');
    }

    // 动态填充表格内容
    const tableBody = document.getElementById('scheduleTableBody');
    tableBody.innerHTML = room.schedule.map(s => {
            // 获取当前日期和时间
            const now = new Date();

            // 解析会议日期
            const meetingDate = new Date(s.date);

            // 解析会议开始时间
            const [startHour, startMinute] = s.time.split('-')[0].split(':').map(Number);
            const meetingStartTime = new Date(meetingDate);
            meetingStartTime.setHours(startHour, startMinute, 0, 0);

            // 判断会议是否已经开始（过去或当前会议）
            const hasMeetingStarted = now >= meetingStartTime;

            // 确保用户ID和预约ID有效
            const userId = s.reserve_user_id || '';
            const reserveId = s.reserve_id || '';
            const userName = s.reserve_user_name || '未知用户';

            // 只对已开始的会议显示举报按钮
            const showReportButton = hasMeetingStarted;

            return `
            <tr>
                <td>${s.date}</td>
                <td>${s.time}</td>
                <td>${s.category}</td>
                <td>${s.item}</td>
                <td>${s.number_of_people}</td>
                <td>${s.department}</td>
                <td>${userName}</td>
                <td>${s.reserve_user_phone}</td>
                <td>
                    ${showReportButton ?
                        `<button class="btn btn-warning btn-sm" onclick="checkIfSelfReport('${userId}', '${reserveId}', '${userName}')">
                            举报
                        </button>`
                        : '<span class="text-muted">会议尚未开始</span>'}
                </td>
            </tr>
            `;
        }).join('');

    // 更新标签页的激活状态
    const tabs = document.querySelectorAll('#roomTabs .nav-link');
    tabs.forEach(tab => {
        tab.classList.remove('active');
        if (tab.getAttribute('data-room') === room.name) {
            tab.classList.add('active');
        }
    });
}

// 检查自我举报
function checkIfSelfReport(userId, reservationId, userName) {
    // 获取当前用户ID
    fetch('/login_test', {
        method: 'GET',
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.logged_in) {
            // 获取当前用户ID
            fetch('/api/current_user_id', {
                method: 'GET',
                credentials: 'include'
            })
            .then(response => response.json())
            .then(userData => {
                const currentUserId = userData.user_id;

                // 检查是否尝试自我举报
                if (userId === currentUserId) {
                    alert('不能举报自己');
                    return;
                }

                // 如果不是自我举报，继续举报流程
                reportUser(userId, reservationId, userName);
            })
            .catch(error => {
                console.error('获取当前用户ID失败:', error);
                // 如果获取失败，仍然允许举报（后端会再次验证）
                reportUser(userId, reservationId, userName);
            });
        } else {
            // 用户未登录，显示登录模态框
            var loginModal = new bootstrap.Modal(document.getElementById('loginModal'));
            loginModal.show();
        }
    })
    .catch(error => console.error('检查登录状态失败:', error));
}

// 举报用户
function reportUser(userId, reservationId, userName) {
    console.log("举报用户:", userId, "预约ID:", reservationId, "用户名:", userName);

    // 检查用户ID是否有效
    if (!userId || userId === 'undefined' || userId === 'null' || userId === '') {
        console.error("无效的用户ID:", userId);
        alert("无法获取用户信息，请刷新页面重试");
        return;
    }

    // 检查用户是否登录
    fetch('/login_test')
        .then(response => response.json())
        .then(data => {
            if (data.logged_in) {
                // 用户已登录，填充表单并显示模态框
                $('#reportedUserId').val(userId);
                $('#reservationId').val(reservationId || '');
                // 重置表单中的其他字段，但不重置隐藏字段
                $('#reportType').val('0');
                $('#reportContent').val('');
                $('#reportStatus').hide();

                var reportModal = new bootstrap.Modal(document.getElementById('reportModal'));
                reportModal.show();
            } else {
                // 用户未登录，显示登录模态框
                var loginModal = new bootstrap.Modal(document.getElementById('loginModal'));
                loginModal.show();
            }
        })
        .catch(error => console.error('Error:', error));
}

// 切换会议室
function switchRoom() {
    const now = Date.now();
    // 检查是否需要暂停自动切换
    if (now - lastTabClickTime < AUTO_SWITCH_DELAY) {
        return; // 如果在60秒内点击了标签页，则不切换
    }

    const room = rooms[currentRoomIndex];
    showRoomSchedule(room);
    currentRoomIndex = (currentRoomIndex + 1) % rooms.length;
}

// 判断是否为手机设备
function isMobileDevice() {
    return /Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
}

// 进入全屏
function openFullscreen() {
    const elem = document.documentElement;
    if (elem.requestFullscreen) {
        elem.requestFullscreen();
    } else if (elem.webkitRequestFullscreen) { // Safari
        elem.webkitRequestFullscreen();
    } else if (elem.msRequestFullscreen) { // IE11
        elem.msRequestFullscreen();
    } else {
        console.warn('Full-screen API not supported');
    }
}

// 举报表单提交处理
$('#reportForm').on('submit', function(e) {
    e.preventDefault();

    const reportedUserId = $('#reportedUserId').val();
    const reservationId = $('#reservationId').val();

    // 验证用户ID是否存在
    if (!reportedUserId || reportedUserId === 'undefined' || reportedUserId === 'null') {
        $('#reportStatus').removeClass('alert-success').addClass('alert-danger');
        $('#reportStatus').text('无法获取用户信息，请刷新页面重试');
        $('#reportStatus').show();
        return;
    }

    const formData = {
        reported_user_id: reportedUserId,
        reservation_id: reservationId,
        report_type: $('#reportType').val(),
        content: $('#reportContent').val()
    };

    console.log("提交举报数据:", formData);

    // 发送AJAX请求提交举报
    $.ajax({
        url: '/report',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(formData),
        success: function(response) {
            $('#reportStatus').removeClass('alert-danger').addClass('alert-success');
            $('#reportStatus').text('举报提交成功！');
            $('#reportStatus').show();

            // 3秒后关闭模态框
            setTimeout(function() {
                $('#reportModal').modal('hide');
            }, 3000);
        },
        error: function(xhr) {
            $('#reportStatus').removeClass('alert-success').addClass('alert-danger');
            let errorMsg = '举报提交失败: ';
            if (xhr.responseJSON && xhr.responseJSON.error) {
                errorMsg += xhr.responseJSON.error;
            } else {
                errorMsg += '未知错误 - 状态码: ' + xhr.status;
            }
            $('#reportStatus').text(errorMsg);
            $('#reportStatus').show();
            console.error('举报提交错误:', xhr.status, xhr.responseJSON);
        }
    });
});

// 字符计数
$('#reportContent').on('input', function() {
    const length = $(this).val().length;
    $('#charCount').text(`${length}/200`);
});

// 页面加载完成事件
document.addEventListener('DOMContentLoaded', function() {
    // 初始化时钟
    updateClock();
    setInterval(updateClock, 1000); // 每秒更新一次时钟

    // 获取会议室数据
    fetchRoomsData();

    // 获取通知
    fetchNotices();

    // 检查用户举报信息
    // 首先检查用户是否登录
    fetch('/login_test', {
        method: 'GET',
        credentials: 'include'
    })
    .then(response => response.json())
    .then(data => {
        if (data.logged_in) {
            // 用户已登录，检查举报信息
            checkUserReports();
        }
    })
    .catch(error => console.error('检查登录状态失败:', error));

    // 每5分钟更新一次通知
    setInterval(fetchNotices, 300000);

    // 添加通知图标点击事件
    document.getElementById('noticeIcon').addEventListener('click', function() {
        const panel = document.getElementById('noticePanel');
        if (panel.style.display === 'block') {
            hideNoticePanel();
        } else {
            showNoticePanel();

            // 点击图标显示时，取消自动隐藏
            if (noticeTimeout) {
                clearTimeout(noticeTimeout);
            }
        }
    });

    // 添加关闭按钮点击事件
    document.getElementById('noticeClose').addEventListener('click', hideNoticePanel);

    // 点击面板外部区域关闭面板
    document.addEventListener('click', function(event) {
        const panel = document.getElementById('noticePanel');
        const icon = document.getElementById('noticeIcon');

        if (panel.style.display === 'block' &&
            !panel.contains(event.target) &&
            !icon.contains(event.target)) {
            hideNoticePanel();
        }
    });

    // 每10秒切换一次会议室
    setInterval(switchRoom, 10000);

    // 全屏处理
    if (isMobileDevice()) {
        console.log('Mobile device detected. Attempting fullscreen...');
        // 嘗試在3秒後自動進入全屏
        setTimeout(openFullscreen, 3000);
        // 點擊頁面任意位置進入全屏，適用於任何設備
        document.body.addEventListener('click', openFullscreen);
    } else {
        console.log('Not a mobile device. Fullscreen not triggered.');
    }
});