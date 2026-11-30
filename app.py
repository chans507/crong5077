"""
직원 포털 웹 애플리케이션 진입점 (Server Router)
- / 또는 /login  -> templates/login.html
- /main          -> templates/main.html
- 정적 파일(CSS, JS) 서빙
- REST API (로그인, 출퇴근, 월간 계획)
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
import urllib.parse
from datetime import datetime

from server.database import init_db
from server.services import (
    handle_login,
    handle_attendance_check,
    handle_get_today_attendance,
    handle_get_monthly_plans,
    handle_add_monthly_plan,
    handle_delete_monthly_plan,
    handle_get_admin_overview,
    handle_heartbeat_and_chat,
    handle_send_chat_message,
)

PORT = int(os.environ.get("PORT", 8080))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class PortalHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, data):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _serve_file(self, file_path, content_type):
        if not os.path.exists(file_path):
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.end_headers()
        with open(file_path, "rb") as f:
            self.wfile.write(f.read())

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        query = urllib.parse.parse_qs(url.query)

        # 1. 템플릿 페이지 라우팅
        if path in ["/", "/login", "/login.html"]:
            self._serve_file(os.path.join(BASE_DIR, "templates", "login.html"), "text/html")
        elif path in ["/main", "/main.html"]:
            self._serve_file(os.path.join(BASE_DIR, "templates", "main.html"), "text/html")
            
        # 2. 정적 파일 라우팅
        elif path.startswith("/static/css/"):
            rel_path = path.replace("/static/css/", "")
            self._serve_file(os.path.join(BASE_DIR, "static", "css", rel_path), "text/css")
        elif path.startswith("/static/js/"):
            rel_path = path.replace("/static/js/", "")
            self._serve_file(os.path.join(BASE_DIR, "static", "js", rel_path), "application/javascript")

        # 3. API: 오늘 출퇴근 목록
        elif path == "/api/attendance/today":
            username = query.get("username", [None])[0]
            status, data = handle_get_today_attendance(username)
            self._send_json(status, data)

        # 4. API: 월간 계획 목록
        elif path == "/api/plans":
            today_month = datetime.now().strftime("%Y-%m")
            month = query.get("month", [today_month])[0]
            status, data = handle_get_monthly_plans(month)
            self._send_json(status, data)

        # 5. API: 관리자 종합 현황
        elif path == "/api/admin/overview":
            target_date = query.get("date", [None])[0]
            status, data = handle_get_admin_overview(target_date)
            self._send_json(status, data)

        # 6. API: 실시간 접속자 & 채팅 폴링 (하트비트)
        elif path == "/api/chat/sync":
            username = query.get("username", [None])[0]
            name = query.get("name", [None])[0]
            last_id = int(query.get("last_id", [0])[0])
            status, data = handle_heartbeat_and_chat(username, name, last_id)
            self._send_json(status, data)

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            data = json.loads(body.decode("utf-8")) if body else {}
        except Exception:
            self._send_json(400, {"success": False, "message": "잘못된 JSON 형식입니다."})
            return

        # 1. API: 로그인
        if path == "/api/login":
            status, res = handle_login(data)
            self._send_json(status, res)

        # 2. API: 출퇴근 체크
        elif path == "/api/attendance/check":
            status, res = handle_attendance_check(data)
            self._send_json(status, res)

        # 3. API: 월간 계획 등록
        elif path == "/api/plans":
            status, res = handle_add_monthly_plan(data)
            self._send_json(status, res)

        # 4. API: 채팅 메시지 전송
        elif path == "/api/chat/send":
            status, res = handle_send_chat_message(data)
            self._send_json(status, res)

        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        query = urllib.parse.parse_qs(url.query)

        # API: 월간 계획 삭제
        if path == "/api/plans":
            plan_id = query.get("id", [None])[0]
            if not plan_id:
                self._send_json(400, {"success": False, "message": "삭제할 계획 ID가 필요합니다."})
                return
            status, res = handle_delete_monthly_plan(int(plan_id))
            self._send_json(status, res)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    init_db()
    server_address = ("", PORT)
    httpd = HTTPServer(server_address, PortalHandler)
    print("=" * 60)
    print(f"🚀 직원 포털 웹 서버 실행 중...")
    print(f"👉 로그인 페이지: http://localhost:{PORT}/login")
    print("=" * 60)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
