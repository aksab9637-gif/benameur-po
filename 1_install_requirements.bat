@echo off
chcp 65001 > nul
echo ====================================================
echo   KatibPro - تثبيت المكتبات المطلوبة
echo ====================================================
python --version
if errorlevel 1 (
    echo [خطأ] لم يتم العثور على Python. يرجى تثبيت Python 3.10+ مع تفعيل خيار Add Python to PATH.
    pause
    exit /b 1
)
pip install --upgrade pip
pip install -r requirements.txt
echo.
echo تم تثبيت جميع المتطلبات بنجاح! يمكنك الآن تشغيل 2_run_app.bat أو 3_build_exe.bat
pause
