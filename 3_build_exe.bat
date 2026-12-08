@echo off
chcp 65001 > nul
echo ====================================================
echo   KatibPro - بناء النسخة التنفيذية (KatibPro.exe)
echo ====================================================
pyinstaller --noconfirm --clean --windowed --name "KatibPro" main.py
if errorlevel 1 (
    echo [خطأ] فشل بناء الملف التنفيذي. تأكد من تشغيل 1_install_requirements.bat أولاً.
    pause
    exit /b 1
)
echo.
echo تم بناء البرنامج بنجاح داخل المجلد: dist\KatibPro\KatibPro.exe
echo لإنشاء ملف التثبيت النهائي (Setup.exe)، افتح ملف KatibPro_Installer.iss ببرنامج Inno Setup واضغط Compile.
pause
