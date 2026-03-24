@echo off
title Setup - YouTube Playlist Downloader
echo.
echo ============================================================
echo   YouTube Music Playlist Downloader - Setup
echo ============================================================
echo.

REM ── Check Python ─────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download it from: https://www.python.org/downloads/
    echo         Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)
echo [OK] Python found.

REM ── Install / upgrade yt-dlp ──────────────────────────────────
echo.
echo [→] Installing / upgrading yt-dlp ...
pip install -U yt-dlp
if errorlevel 1 (
    echo [ERROR] Failed to install yt-dlp via pip.
    pause
    exit /b 1
)
echo [OK] yt-dlp installed.

REM ── Install Pillow (needed for MP3 thumbnail embedding) ────────
echo.
echo [→] Installing Pillow (album art support) ...
pip install -U Pillow
echo [OK] Pillow installed.

REM ── Check FFmpeg ──────────────────────────────────────────────
echo.
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo [!] FFmpeg not found in PATH.
    echo.
    echo     Option A: Install via winget (Windows 10/11):
    echo       winget install --id=Gyan.FFmpeg -e
    echo.
    echo     Option B: Download manually:
    echo       https://www.gyan.dev/ffmpeg/builds/
    echo       Extract and add the "bin" folder to your System PATH.
    echo.
    echo     After installing FFmpeg, run this setup script again
    echo     or just launch Run_Downloader.bat directly.
    echo.
) else (
    echo [OK] FFmpeg found.
)

echo.
echo ============================================================
echo   Setup complete! Run  Run_Downloader.bat  to start.
echo ============================================================
echo.
pause
