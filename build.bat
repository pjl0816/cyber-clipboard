@echo off
echo ========================================
echo   Cyber Clipboard - Build Script
echo ========================================
echo.

REM 检查 conda 环境
echo [1/3] 激活 conda base 环境...
call conda activate base
if errorlevel 1 (
    echo [ERROR] conda 激活失败，请检查 conda 是否安装
    pause
    exit /b 1
)

REM 安装依赖
echo [2/3] 安装 Python 依赖...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERROR] 依赖安装失败
    pause
    exit /b 1
)

REM 打包
echo [3/3] 打包为 exe ...
pyinstaller --onefile --windowed ^
    --name "CyberClipboard" ^
    --clean ^
    --icon NONE ^
    --exclude PyQt5 --exclude PyQt5_sip --exclude PyQt5.Qt5 ^
    --add-data "requirements.txt;." ^
    main.py
if errorlevel 1 (
    echo [ERROR] 打包失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo   打包完成！
echo   可执行文件: dist\CyberClipboard.exe
echo ========================================
pause
