let currentUser = null;
let currentMonth = new Date().toISOString().slice(0, 7); // 'YYYY-MM'

// 로그인 체크 (로그인 안 되어 있으면 /login 으로 이동)
function checkAuth() {
  const saved = localStorage.getItem('attendance_user');
  if (!saved) {
    window.location.replace('/login');
    return;
  }
  currentUser = JSON.parse(saved);
  const nameEl = document.getElementById('navUserName');
  if (nameEl) {
    nameEl.textContent = `👤 ${currentUser.name} (${currentUser.role === 'admin' ? '관리자' : '직원'})`;
  }
  
  // 관리자일 경우 관리자 전용 대시보드 탭 활성화
  const adminTabBtn = document.getElementById('tabBtn_admin');
  if (adminTabBtn && currentUser.role === 'admin') {
    adminTabBtn.style.display = 'inline-block';
  }

  initClock();
  loadAttendanceRecords();
  initLiveChat();
}

// 로그아웃
function doLogout() {
  localStorage.removeItem('attendance_user');
  window.location.replace('/login');
}

// 시계 업데이트
function initClock() {
  const timeEl = document.getElementById('clockTime');
  const dateEl = document.getElementById('clockDate');
  if (!timeEl || !dateEl) return;
  
  function update() {
    const now = new Date();
    timeEl.textContent = now.toTimeString().split(' ')[0];
    dateEl.textContent = now.toLocaleDateString('ko-KR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      weekday: 'short'
    });
  }
  setInterval(update, 1000);
  update();
}

// 탭 전환
function switchTab(tabId) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));

  const btn = document.getElementById(`tabBtn_${tabId}`);
  const pane = document.getElementById(`tabPane_${tabId}`);
  if (btn) btn.classList.add('active');
  if (pane) pane.classList.add('active');

  if (tabId === 'attendance') {
    loadAttendanceRecords();
  } else if (tabId === 'plans') {
    loadMonthlyPlans();
  } else if (tabId === 'admin') {
    loadAdminOverview();
  }
}

// 출퇴근 처리
async function checkAttendance(type) {
  if (!currentUser) return;

  const msgBox = document.getElementById('attendanceMsg');

  try {
    const res = await fetch('/api/attendance/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: currentUser.username,
        type: type
      })
    });
    const result = await res.json();

    if (result.success) {
      msgBox.textContent = result.message;
      msgBox.className = 'alert-box alert-success';
      msgBox.style.display = 'block';
      setTimeout(() => { msgBox.style.display = 'none'; }, 3000);
      loadAttendanceRecords();
    } else {
      msgBox.textContent = result.message;
      msgBox.className = 'alert-box alert-danger';
      msgBox.style.display = 'block';
    }
  } catch (err) {
    alert('출퇴근 처리 중 오류가 발생했습니다.');
  }
}

// 출퇴근 기록 조회
async function loadAttendanceRecords() {
  try {
    const res = await fetch('/api/attendance/today');
    const records = await res.json();
    const tbody = document.getElementById('attendanceTableBody');
    const countEl = document.getElementById('attendanceCount');

    if (countEl) countEl.textContent = `총 ${records.length}건`;

    if (!tbody) return;
    if (!records || records.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; color: #94a3b8; padding: 24px;">오늘 출퇴근 기록이 없습니다.</td></tr>';
      return;
    }

    tbody.innerHTML = records.map(r => `
      <tr>
        <td style="color: #64748b;">${r.timestamp.split(' ')[1]}</td>
        <td style="font-weight: 600;">${r.name}</td>
        <td>
          <span class="badge ${r.type === '출근' ? 'badge-in' : 'badge-out'}">
            ${r.type}
          </span>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    console.error(err);
  }
}

// 월간 계획 조회
async function loadMonthlyPlans() {
  const monthDisplay = document.getElementById('currentMonthDisplay');
  if (monthDisplay) {
    monthDisplay.textContent = `${currentMonth.split('-')[0]}년 ${currentMonth.split('-')[1]}월`;
  }
  
  const dateInput = document.getElementById('planDateInput');
  if (dateInput && !dateInput.value.startsWith(currentMonth)) {
    const today = new Date().toISOString().slice(0, 10);
    dateInput.value = today.startsWith(currentMonth) ? today : `${currentMonth}-01`;
  }

  try {
    const res = await fetch(`/api/plans?month=${currentMonth}`);
    const plans = await res.json();
    const container = document.getElementById('planListContainer');

    if (!container) return;
    if (!plans || plans.length === 0) {
      container.innerHTML = '<div style="text-align: center; color: #94a3b8; padding: 30px;">등록된 월간 계획이 없습니다. 위에서 새 일정을 등록해 보세요!</div>';
      return;
    }

    container.innerHTML = plans.map(p => `
      <div class="plan-item">
        <div style="display: flex; align-items: center;">
          <span class="plan-date-badge">${p.date}</span>
          <span style="font-weight: 500; font-size: 15px;">${p.plan_text}</span>
          <span style="font-size: 12px; color: #94a3b8; margin-left: 10px;">(작성자: ${p.username})</span>
        </div>
        <div>
          ${(currentUser.role === 'admin' || currentUser.username === p.username) ? `
            <button class="btn-delete-plan" onclick="deletePlan(${p.id})">삭제</button>
          ` : ''}
        </div>
      </div>
    `).join('');
  } catch (err) {
    console.error(err);
  }
}

// 월 변경
function changeMonth(delta) {
  const [year, month] = currentMonth.split('-').map(Number);
  const date = new Date(year, month - 1 + delta, 1);
  const nextYear = date.getFullYear();
  const nextMonth = String(date.getMonth() + 1).padStart(2, '0');
  currentMonth = `${nextYear}-${nextMonth}`;
  loadMonthlyPlans();
}

// 계획 추가
async function addPlan() {
  const date = document.getElementById('planDateInput').value;
  const textInput = document.getElementById('planTextInput');
  const planText = textInput.value.trim();

  if (!date || !planText) {
    alert('날짜와 계획 내용을 입력해주세요.');
    return;
  }

  try {
    const res = await fetch('/api/plans', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: currentUser.username,
        date: date,
        plan_text: planText
      })
    });
    const result = await res.json();

    if (result.success) {
      textInput.value = '';
      loadMonthlyPlans();
    } else {
      alert(result.message || '등록 실패');
    }
  } catch (err) {
    alert('계획 등록 중 오류 발생');
  }
}

// 계획 삭제
async function deletePlan(planId) {
  if (!confirm('정말 삭제하시겠습니까?')) return;

  try {
    const res = await fetch(`/api/plans?id=${planId}`, {
      method: 'DELETE'
    });
    const result = await res.json();
    if (result.success) {
      loadMonthlyPlans();
    }
  } catch (err) {
    alert('삭제 처리 중 오류 발생');
  }
}

// 관리자 대시보드 로드
let currentAdminData = null;

async function loadAdminOverview() {
  const dateInput = document.getElementById('adminDateInput');
  if (!dateInput.value) {
    dateInput.value = new Date().toISOString().slice(0, 10);
  }
  const targetDate = dateInput.value;

  try {
    const res = await fetch(`/api/admin/overview?date=${targetDate}`);
    const data = await res.json();
    currentAdminData = data;

    // 통계 수치 반영
    document.getElementById('statTotal').textContent = `${data.summary.total}명`;
    document.getElementById('statWorking').textContent = `${data.summary.working}명`;
    document.getElementById('statDone').textContent = `${data.summary.done}명`;
    document.getElementById('statAbsent').textContent = `${data.summary.absent}명`;

    // 직원별 테이블 채우기
    const tbody = document.getElementById('adminEmployeeTableBody');
    if (!data.employees || data.employees.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; color: #94a3b8; padding: 20px;">등록된 직원이 없습니다.</td></tr>';
      return;
    }

    tbody.innerHTML = data.employees.map(e => {
      let badgeClass = 'badge-out';
      let badgeStyle = 'background: #f1f5f9; color: #64748b;';
      if (e.status === '근무중') {
        badgeStyle = 'background: #dcfce7; color: #15803d; font-weight: 700;';
      } else if (e.status === '퇴근완료') {
        badgeStyle = 'background: #e0e7ff; color: #4338ca; font-weight: 700;';
      } else if (e.status === '미출근') {
        badgeStyle = 'background: #fef3c7; color: #b45309; font-weight: 700;';
      }

      return `
        <tr>
          <td style="font-weight: 600;">${e.name}</td>
          <td style="color: #64748b;">${e.username}</td>
          <td style="color: #0f172a; font-weight: 500;">${e.in_time}</td>
          <td style="color: #0f172a; font-weight: 500;">${e.out_time}</td>
          <td>
            <span class="badge" style="${badgeStyle}">
              ${e.status}
            </span>
          </td>
        </tr>
      `;
    }).join('');
  } catch (err) {
    console.error(err);
  }
}

// 출퇴근 기록 CSV 다운로드
function downloadAttendanceCSV() {
  if (!currentAdminData || !currentAdminData.all_records || currentAdminData.all_records.length === 0) {
    alert('다운로드할 출퇴근 기록이 없습니다.');
    return;
  }

  let csvContent = '\uFEFF'; // Excel 한글 깨짐 방지 UTF-8 BOM
  csvContent += '시간,직원명,사번/아이디,구분\n';

  currentAdminData.all_records.forEach(r => {
    csvContent += `"${r.timestamp}","${r.name}","${r.username}","${r.type}"\n`;
  });

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.setAttribute('href', url);
  link.setAttribute('download', `출퇴근기록_${currentAdminData.date}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

// 실시간 채팅 및 접속자 동기화
let lastChatMsgId = 0;
let isChatOpen = true;

function toggleChatWidget() {
  const body = document.getElementById('chatWidgetBody');
  const btn = document.getElementById('chatToggleBtn');
  isChatOpen = !isChatOpen;
  if (isChatOpen) {
    body.style.display = 'flex';
    btn.textContent = '−';
  } else {
    body.style.display = 'none';
    btn.textContent = '+';
  }
}

function initLiveChat() {
  // 3초마다 접속자 하트비트 및 새 메시지 동기화
  syncChat();
  setInterval(syncChat, 3000);
}

async function syncChat() {
  if (!currentUser) return;

  try {
    const res = await fetch(`/api/chat/sync?username=${encodeURIComponent(currentUser.username)}&name=${encodeURIComponent(currentUser.name)}&last_id=${lastChatMsgId}`);
    const data = await res.json();

    // 1. 현재 접속자 명단 렌더링
    const onlineBadge = document.getElementById('chatOnlineBadge');
    const onlineCountText = document.getElementById('onlineCountText');
    const onlineList = document.getElementById('onlineUsersList');

    if (onlineBadge) onlineBadge.textContent = data.online_users.length;
    if (onlineCountText) onlineCountText.textContent = `${data.online_users.length}명`;

    if (onlineList) {
      onlineList.innerHTML = data.online_users.map(u => `
        <span class="user-chip">${u.name}${u.username === currentUser.username ? ' (나)' : ''}</span>
      `).join('');
    }

    // 2. 새 채팅 메시지 렌더링
    if (data.messages && data.messages.length > 0) {
      const msgBox = document.getElementById('chatMessagesBox');
      
      // 첫 로드 시 환영 문구 제거
      if (lastChatMsgId === 0 && data.messages.length > 0) {
        msgBox.innerHTML = '';
      }

      data.messages.forEach(m => {
        const isMe = m.username === currentUser.username;
        const msgDiv = document.createElement('div');
        msgDiv.className = `chat-bubble ${isMe ? 'chat-bubble-me' : 'chat-bubble-other'}`;
        
        let innerHTML = '';
        if (!isMe) {
          innerHTML += `<div class="chat-sender-name">${m.name}</div>`;
        }
        innerHTML += `<div>${escapeHtml(m.message)}</div>`;
        innerHTML += `<div class="chat-time-text">${m.created_at}</div>`;

        msgDiv.innerHTML = innerHTML;
        msgBox.appendChild(msgDiv);
        lastChatMsgId = Math.max(lastChatMsgId, m.id);
      });

      // 스크롤 맨 아래로 이동
      msgBox.scrollTop = msgBox.scrollHeight;
    }
  } catch (err) {
    console.error('Chat sync error:', err);
  }
}

async function sendChatMessage() {
  const input = document.getElementById('chatMessageInput');
  const message = input.value.trim();
  if (!message || !currentUser) return;

  input.value = '';
  try {
    const res = await fetch('/api/chat/send', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: currentUser.username,
        name: currentUser.name,
        message: message
      })
    });
    const result = await res.json();
    if (result.success) {
      // 즉시 동기화 실행
      syncChat();
    }
  } catch (err) {
    console.error('Send message error:', err);
  }
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// 실행 시 로그인 검증
window.addEventListener('DOMContentLoaded', checkAuth);
