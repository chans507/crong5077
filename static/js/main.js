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
  initClock();
  loadAttendanceRecords();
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

// 실행 시 로그인 검증
window.addEventListener('DOMContentLoaded', checkAuth);
