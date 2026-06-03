@echo off
chcp 65001 >nul
title 智能依赖安装器

:: 检查是否拖拽了文件
if "%~1"=="" (
    echo.
    echo ╔══════════════════════════════════════════════╗
    echo ║     智能依赖安装器 — 拖拽使用               ║
    echo ╚══════════════════════════════════════════════╝
    echo.
    echo 用法: 将 .py 文件或项目文件夹拖拽到此图标上
    echo.
    echo 或者命令行:
    echo   install_for.bat "C:\path\to\script.py"
    echo.
    pause
    exit /b
)

python -W ignore "%~dp0install_for.py" "%~1"
pause
