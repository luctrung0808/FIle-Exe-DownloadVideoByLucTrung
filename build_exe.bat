@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

echo ========================================================
echo   Build EXE: Download video by LucTrung (luctrung0808)
echo ========================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Khong tim thay Python trong PATH. Vui long cai dat Python 3.10+ truoc.
    pause
    exit /b 1
)

echo [1/4] Kiem tra va cai dat cac thu vien trong requirements.txt...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Cai dat thu vien that bai!
    pause
    exit /b 1
)

echo.
echo [2/4] Tao icon ung dung (assets\app_icon.png, assets\app_icon.ico)...
python generate_icon.py
if errorlevel 1 (
    echo [ERROR] Khong the tao icon!
    pause
    exit /b 1
)

echo.
echo [3/4] Chuan bi FFmpeg tu imageio-ffmpeg...
if not exist "build\ffmpeg_stage" mkdir "build\ffmpeg_stage"
for /f "delims=" %%I in ('python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"') do set "FFMPEG_SRC=%%I"
if not exist "%FFMPEG_SRC%" (
    echo [ERROR] Khong tim thay file FFmpeg tu imageio-ffmpeg!
    pause
    exit /b 1
)
copy /Y "%FFMPEG_SRC%" "build\ffmpeg_stage\ffmpeg.exe" >nul
if errorlevel 1 (
    echo [ERROR] Khong the sao chep ffmpeg.exe!
    pause
    exit /b 1
)
echo Da chuan bi FFmpeg: %FFMPEG_SRC%

echo.
echo [4/4] Dong goi file .exe doc lap bang PyInstaller...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --noconsole ^
    --name "Download video by LucTrung" ^
    --icon "assets\app_icon.ico" ^
    --version-file=version_info.txt ^
    --add-data "assets;assets" ^
    --add-binary "build\ffmpeg_stage\ffmpeg.exe;bin" ^
    --collect-submodules yt_dlp ^
    --hidden-import PySide6.QtNetwork ^
    --exclude-module tkinter ^
    --exclude-module matplotlib ^
    main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Dong goi PyInstaller that bai!
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   HOAN TAT!
echo   File EXE: dist\Download video by LucTrung.exe
echo ========================================================
pause
