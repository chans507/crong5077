import json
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
