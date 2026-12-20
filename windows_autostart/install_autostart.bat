@echo off
setlocal
cd /d "%~dp0.."
set "BOTDIR=%CD%"
set "PY="
for /f "delims=" %%i in ('where python.exe 2^>nul') do if not defined PY set "PY=%%i"
if not defined PY (
    echo Python topilmadi. Avval Python o'rnating.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Startup')) 'Legend917Bot.lnk')); $lnk.TargetPath = '%PY%'; $lnk.Arguments = 'main.py'; $lnk.WorkingDirectory = '%BOTDIR%'; $lnk.WindowStyle = 7; $lnk.Description = 'LEGENDA_917 test boti'; $lnk.Save()"
if errorlevel 1 (
    echo Xatolik yuz berdi.
    pause
    exit /b 1
)
echo OK: bot kompyuter yoqilganda avtomatik ishga tushadi (Startup orqali).
echo Diqqat: Render bilan bir vaqtda ishlatmang, aks holda Telegram 409 xato beradi.
pause
