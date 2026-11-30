import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "attendance.db")

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. 사용자 계정 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT DEFAULT 'employee'
        )
    """)
    
    # 2. 출퇴근 기록 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            date TEXT NOT NULL
        )
    """)
    
    # 3. 월간 계획 / 일정 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monthly_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            date TEXT NOT NULL,
            plan_text TEXT NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    """)
    
    # 기본 테스트 계정 생성 (없는 경우)
    default_users = [
        ("admin", "1234", "관리자", "admin"),
        ("chulsoo", "1234", "김철수", "employee"),
        ("younghee", "1234", "이영희", "employee"),
        ("minsu", "1234", "박민수", "employee"),
    ]
    
    for username, password, name, role in default_users:
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO users (username, password, name, role) VALUES (?, ?, ?, ?)",
                (username, password, name, role)
            )
            
    conn.commit()
    conn.close()
