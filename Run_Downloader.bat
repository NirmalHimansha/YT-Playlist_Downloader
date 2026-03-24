@echo off
title YouTube Music Playlist Downloader
cd /d "%~dp0"
python yt_playlist_downloader.py
if errorlevel 1 (
    echo.
    echo [ERROR] Something went wrong. Make sure Python is installed.
    echo         Download Python from https://www.python.org/downloads/
    echo.
    pause
)
