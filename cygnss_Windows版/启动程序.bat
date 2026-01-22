@echo off
chcp 65001 >nul
echo ========================================
echo    CYGNSS 数据处理 - Windows 高性能版本
echo ========================================
echo 作者：SHAUN
echo 联系：shuan293@foxmail.com
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到Python，请先安装Python 3.8+
    echo.
    echo 安装步骤：
    echo 1. 访问 https://docs.conda.io/en/latest/miniconda.html
    echo 2. 下载并安装Miniconda
    echo 3. 重新运行此脚本
    echo.
    pause
    exit /b 1
)

REM 检查依赖包
echo 检查依赖包...
python -c "import numpy, pandas, netCDF4" >nul 2>&1
if errorlevel 1 (
    echo 错误：缺少必要的依赖包
    echo.
    echo 请在命令提示符中运行以下命令安装依赖包：
    echo.
    echo conda install numpy pandas scipy matplotlib netcdf4
    echo.
    echo 或者使用pip：
    echo pip install numpy pandas scipy matplotlib netcdf4
    echo.
    pause
    exit /b 1
)

echo 依赖包检查通过！
echo.

REM 检查是否在正确的目录
if not exist "cygnss_windows.py" (
    echo 错误：请在Windows版目录中运行此脚本
    echo.
    echo 当前目录：%cd%
    echo.
    echo 请切换到包含cygnss_windows.py的目录
    echo.
    pause
    exit /b 1
)

REM 创建必要的目录
echo 创建目录结构...
python -c "from cygnss_utils import FileOperations; FileOperations.create_directory_structure('.')" >nul 2>&1
if errorlevel 1 (
    echo 警告：目录创建可能失败，但程序仍会尝试运行
)

echo 目录结构创建完成！
echo.

REM 启动程序
echo 启动CYGNSS数据处理程序...
echo.
python cygnss_windows.py

REM 检查程序退出状态
if errorlevel 1 (
    echo.
    echo 程序运行结束，可能存在错误
    echo 请查看日志文件：logs/app.log
)

echo.
echo 感谢使用CYGNSS数据处理程序！
echo.
pause
