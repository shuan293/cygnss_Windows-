@echo off
chcp 65001 >nul
echo ========================================
echo    CYGNSS 数据处理 - 依赖包安装脚本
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

echo 检测到Python版本：
python --version
echo.

REM 询问使用conda还是pip
echo 请选择安装方式：
echo.
echo 1. 使用conda安装（推荐，更稳定）
echo 2. 使用pip安装
echo 3. 退出
echo.
set /p choice="请输入选项 (1-3): "

if "%choice%"=="1" goto install_conda
if "%choice%"=="2" goto install_pip
if "%choice%"=="3" goto exit_script

echo 无效选项！
pause
exit /b 1

:install_conda
echo.
echo 检查conda是否安装...
conda --version >nul 2>&1
if errorlevel 1 (
    echo 警告：未找到conda，将尝试使用pip安装
    echo.
    pause
    goto install_pip
)

echo 使用conda安装依赖包...
echo.

REM 配置清华镜像源（可选）
echo 配置清华镜像源（加速下载）...
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/ >nul 2>&1
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/ >nul 2>&1
conda config --set show_channel_urls yes >nul 2>&1

echo 安装基础科学计算库...
conda install -y numpy pandas scipy matplotlib
if errorlevel 1 (
    echo 错误：安装基础库失败
    pause
    exit /b 1
)

echo 安装NetCDF支持...
conda install -y netcdf4
if errorlevel 1 (
    echo 错误：安装NetCDF4失败
    pause
    exit /b 1
)

echo 安装内存监控工具...
pip install psutil
if errorlevel 1 (
    echo 警告：安装psutil失败（可选组件）
)

echo.
echo 安装完成！
echo.
echo 可选组件：
echo 1. Cython加速（需要C编译器）
echo    pip install cython
echo.
echo 2. GUI界面支持
echo    pip install PyQt5
echo.
goto verify_install

:install_pip
echo.
echo 使用pip安装依赖包...
echo.

REM 配置pip清华镜像源
echo 配置清华镜像源（加速下载）...
python -m pip install --upgrade pip -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 警告：pip升级失败，继续安装...
)

echo 安装基础科学计算库...
pip install numpy pandas scipy matplotlib -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 错误：安装基础库失败
    pause
    exit /b 1
)

echo 安装NetCDF支持...
pip install netcdf4 -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 错误：安装NetCDF4失败
    pause
    exit /b 1
)

echo 安装内存监控工具...
pip install psutil -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo 警告：安装psutil失败（可选组件）
)

echo.
echo 安装完成！
echo.
echo 可选组件：
echo 1. Cython加速（需要C编译器）
echo    pip install cython -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.
echo 2. GUI界面支持
echo    pip install PyQt5 -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.
goto verify_install

:verify_install
echo 验证安装...
python -c "import numpy, pandas, scipy, matplotlib, netCDF4; print('所有依赖包安装成功！')"
if errorlevel 1 (
    echo 错误：依赖包验证失败
    echo 请检查安装过程
    pause
    exit /b 1
)

echo.
echo 验证通过！
echo.
echo 现在可以运行程序了：
echo 1. 双击 启动程序.bat
echo 2. 或者在命令行中运行：python cygnss_windows.py
echo.
goto exit_script

:exit_script
pause
