@echo off
chcp 65001 > nul
python main.py
if errorlevel 1 (
    echo.
    echo حدث خطأ أثناء التشغيل. تأكد من تشغيل 1_install_requirements.bat أولاً.
    pause
)
