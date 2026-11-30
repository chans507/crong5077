@echo off
chcp 65001 > nul
echo ==================================================
echo   직원 출퇴근 관리 서버 시작 중...
echo   브라우저 주소: http://localhost:8080
echo ==================================================
start chrome "http://localhost:8080/login"
python app.py
pause
