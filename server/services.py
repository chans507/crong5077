import json
import time
from datetime import datetime
from server.database import get_connection

def handle_login(data):
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    
    if not username or not password:
        return 400, {"success": False, "message": "아이디와 비밀번호를 입력해주세요."}
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, name, role FROM users WHERE username = ? AND password = ?", (username, password))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return 200, {
            "success": True,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "name": user["name"],
                "role": user["role"]
            }
        }
    else:
        return 401, {"success": False, "message": "아이디 또는 비밀번호가 올바르지 않습니다."}

def handle_attendance_check(data):
    username = data.get("username", "").strip()
    record_type = data.get("type", "").strip()
    
    if not username or record_type not in ["출근", "퇴근"]:
        return 400, {"success": False, "message": "유효하지 않은 요청입니다."}
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    
    if not user:
        conn.close()
        return 404, {"success": False, "message": "존재하지 않는 사용자입니다."}
        
    now = datetime.now()
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
    date_str = now.strftime("%Y-%m-%d")
    
    cursor.execute("""
        INSERT INTO attendance (user_id, username, name, type, timestamp, date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user["id"], username, user["name"], record_type, timestamp, date_str))
    conn.commit()
    conn.close()
    
    return 200, {
        "success": True,
        "message": f"{user['name']}님 {record_type} 완료되었습니다.",
        "record": {
            "name": user["name"],
            "type": record_type,
            "timestamp": timestamp,
            "date": date_str
        }
    }

def handle_get_today_attendance(username=None):
    today = datetime.now().strftime("%Y-%m-%d")
    conn = get_connection()
    cursor = conn.cursor()
    
    if username:
        cursor.execute("""
            SELECT id, name, type, timestamp, date
            FROM attendance
            WHERE date = ? AND username = ?
            ORDER BY id DESC
        """, (today, username))
    else:
        cursor.execute("""
            SELECT id, name, type, timestamp, date
            FROM attendance
            WHERE date = ?
            ORDER BY id DESC
        """, (today,))
        
    rows = cursor.fetchall()
    conn.close()
    
    records = [
        {"id": r["id"], "name": r["name"], "type": r["type"], "timestamp": r["timestamp"], "date": r["date"]}
        for r in rows
    ]
    return 200, records

def handle_get_monthly_plans(month_str):
    # month_str: 'YYYY-MM'
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, date, plan_text, status
        FROM monthly_plans
        WHERE date LIKE ?
        ORDER BY date ASC, id ASC
    """, (f"{month_str}%",))
    rows = cursor.fetchall()
    conn.close()
    
    plans = [
        {"id": r["id"], "username": r["username"], "date": r["date"], "plan_text": r["plan_text"], "status": r["status"]}
        for r in rows
    ]
    return 200, plans

def handle_add_monthly_plan(data):
    username = data.get("username", "").strip()
    date_str = data.get("date", "").strip()
    plan_text = data.get("plan_text", "").strip()
    
    if not username or not date_str or not plan_text:
        return 400, {"success": False, "message": "날짜와 계획 내용을 입력해주세요."}
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    user_id = user["id"] if user else None
    
    cursor.execute("""
        INSERT INTO monthly_plans (user_id, username, date, plan_text)
        VALUES (?, ?, ?, ?)
    """, (user_id, username, date_str, plan_text))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return 200, {
        "success": True,
        "message": "계획이 등록되었습니다.",
        "plan": {"id": new_id, "username": username, "date": date_str, "plan_text": plan_text, "status": "pending"}
    }

def handle_delete_monthly_plan(plan_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM monthly_plans WHERE id = ?", (plan_id,))
    conn.commit()
    conn.close()
    return 200, {"success": True, "message": "삭제되었습니다."}

def handle_get_admin_overview(target_date=None):
    if not target_date:
        target_date = datetime.now().strftime("%Y-%m-%d")
        
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. 모든 등록된 직원 목록
    cursor.execute("SELECT id, username, name, role FROM users WHERE role != 'admin' ORDER BY id ASC")
    employees = [dict(r) for r in cursor.fetchall()]
    
    # 2. 해당 날짜 출퇴근 기록
    cursor.execute("""
        SELECT id, username, name, type, timestamp
        FROM attendance
        WHERE date = ?
        ORDER BY id ASC
    """, (target_date,))
    attendance_records = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    # 3. 직원별 상태 집계 (출근 시간, 퇴근 시간, 현재 상태)
    status_by_user = {}
    for emp in employees:
        status_by_user[emp["username"]] = {
            "name": emp["name"],
            "role": emp["role"],
            "in_time": "-",
            "out_time": "-",
            "status": "미출근"
        }
        
    for rec in attendance_records:
        uname = rec["username"]
        if uname in status_by_user:
            t = rec["timestamp"].split(" ")[1]
            if rec["type"] == "출근":
                if status_by_user[uname]["in_time"] == "-":
                    status_by_user[uname]["in_time"] = t
                status_by_user[uname]["status"] = "근무중"
            elif rec["type"] == "퇴근":
                status_by_user[uname]["out_time"] = t
                status_by_user[uname]["status"] = "퇴근완료"

    total_count = len(employees)
    working_count = sum(1 for s in status_by_user.values() if s["status"] == "근무중")
    done_count = sum(1 for s in status_by_user.values() if s["status"] == "퇴근완료")
    absent_count = sum(1 for s in status_by_user.values() if s["status"] == "미출근")
    
    employee_status_list = [
        {"username": u, **info} for u, info in status_by_user.items()
    ]
    
    return 200, {
        "date": target_date,
        "summary": {
            "total": total_count,
            "working": working_count,
            "done": done_count,
            "absent": absent_count
        },
        "employees": employee_status_list,
        "all_records": attendance_records
    }

def handle_heartbeat_and_chat(username, name, last_msg_id=0):
    now_ts = int(time.time())
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. 내 접속 상태 갱신 (15초 이상 신호 없으면 퇴장 간주)
    if username and name:
        cursor.execute("""
            INSERT INTO active_sessions (username, name, last_seen)
            VALUES (?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET name=excluded.name, last_seen=excluded.last_seen
        """, (username, name, now_ts))
        
    # 2. 25초 이상 지난 오프라인 세션 삭제
    cursor.execute("DELETE FROM active_sessions WHERE last_seen < ?", (now_ts - 25,))
    conn.commit()
    
    # 3. 현재 접속자 목록 조회
    cursor.execute("SELECT username, name FROM active_sessions ORDER BY name ASC")
    online_users = [dict(r) for r in cursor.fetchall()]
    
    # 4. 최근 메시지 조회 (최근 50개 또는 last_msg_id 이후)
    cursor.execute("""
        SELECT id, username, name, message, created_at
        FROM chat_messages
        WHERE id > ?
        ORDER BY id ASC
        LIMIT 50
    """, (last_msg_id,))
    messages = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    return 200, {
        "online_users": online_users,
        "messages": messages
    }

def handle_send_chat_message(data):
    username = data.get("username", "").strip()
    name = data.get("name", "").strip()
    message = data.get("message", "").strip()
    
    if not username or not message:
        return 400, {"success": False, "message": "메시지 내용을 입력해주세요."}
        
    now = datetime.now()
    created_at = now.strftime("%H:%M")
    now_ts = int(time.time())
    
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_messages (username, name, message, created_at, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (username, name, message, created_at, now_ts))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return 200, {
        "success": True,
        "message_item": {
            "id": new_id,
            "username": username,
            "name": name,
            "message": message,
            "created_at": created_at
        }
    }


