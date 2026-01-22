"""
CYGNSS 数据处理 - Windows 高性能版本（命令行界面）
本程序提供CYGNSS数据的高性能处理功能，支持中文交互界面。

作者：SHAUN
联系：shuan293@foxmail.com
"""

import os
import sys
import glob
import time
from typing import List, Tuple

# 导入自定义模块
from cygnss_core import CygnssProcessor, CygnssVisualizer, export_to_csv
from cygnss_utils import (
    ConfigManager, FileOperations, DataValidator, 
    ProgressTracker, LoggerManager, MemoryMonitor, get_file_info
)


def clear_screen():
    """清除屏幕"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header():
    """打印程序标题"""
    print("=" * 70)
    print(" " * 15 + "CYGNSS 数据处理 - Windows 高性能版本")
    print("=" * 70)
    print("作者：SHAUN")
    print("联系：shuan293@foxmail.com")
    print("=" * 70)


def print_menu():
    """打印主菜单"""
    print("\n" + "=" * 70)
    print(" " * 25 + "主菜单")
    print("=" * 70)
    print("1. 添加CYGNSS NetCDF文件到处理目录")
    print("2. 添加ERA5 NetCDF文件到处理目录")
    print("3. 处理CYGNSS数据（匹配ERA5数据）")
    print("4. 导出处理后的数据到自定义位置")
    print("5. 查看当前目录内容")
    print("6. 查看可用变量")
    print("7. 查看系统信息")
    print("8. 运行示例程序")
    print("9. 查看帮助文档")
    print("10. 退出程序")
    print("=" * 70)


def add_cygnss_files(config_mgr: ConfigManager):
    """添加CYGNSS NetCDF文件到处理目录"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "添加CYGNSS文件")
    print("=" * 70)
    
    # 询问源目录
    source_dir = input("\n请输入CYGNSS文件的源目录路径: ").strip()
    
    if not os.path.exists(source_dir):
        print(f"\n错误: 目录 '{source_dir}' 不存在!")
        input("\n按Enter继续...")
        return
    
    # 检查NetCDF文件
    nc_files = glob.glob(os.path.join(source_dir, '*.nc'))
    
    if not nc_files:
        print(f"\n在 '{source_dir}' 中未找到NetCDF文件")
        input("\n按Enter继续...")
        return
    
    print(f"\n在源目录中找到 {len(nc_files)} 个NetCDF文件")
    
    # 验证文件
    print("\n正在验证文件...")
    valid_files = []
    for nc_file in nc_files:
        if DataValidator.validate_cygnss_file(nc_file):
            valid_files.append(nc_file)
            print(f"  有效: {os.path.basename(nc_file)}")
        else:
            print(f"  无效: {os.path.basename(nc_file)}")
    
    if not valid_files:
        print("\n没有有效的CYGNSS文件")
        input("\n按Enter继续...")
        return
    
    print(f"\n找到 {len(valid_files)} 个有效文件")
    
    # 询问目标目录
    target_dir = input("\n请输入目标目录路径 (默认: ./data/cygnss/): ").strip()
    if not target_dir:
        target_dir = config_mgr.config['data_dirs']['cygnss']
    
    # 复制文件
    print(f"\n正在复制文件到 '{target_dir}'...")
    copied, total = FileOperations.copy_files(source_dir, target_dir, "*.nc")
    
    print(f"\n成功复制 {copied}/{total} 个文件")
    input("\n按Enter继续...")


def add_era5_files(config_mgr: ConfigManager):
    """添加ERA5 NetCDF文件到处理目录"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "添加ERA5文件")
    print("=" * 70)
    
    # 询问源目录
    source_dir = input("\n请输入ERA5文件的源目录路径: ").strip()
    
    if not os.path.exists(source_dir):
        print(f"\n错误: 目录 '{source_dir}' 不存在!")
        input("\n按Enter继续...")
        return
    
    # 检查NetCDF文件
    nc_files = glob.glob(os.path.join(source_dir, '*.nc'))
    
    if not nc_files:
        print(f"\n在 '{source_dir}' 中未找到NetCDF文件")
        input("\n按Enter继续...")
        return
    
    print(f"\n在源目录中找到 {len(nc_files)} 个NetCDF文件")
    
    # 验证文件
    print("\n正在验证文件...")
    valid_files = []
    for nc_file in nc_files:
        if DataValidator.validate_era5_file(nc_file):
            valid_files.append(nc_file)
            print(f"  有效: {os.path.basename(nc_file)}")
        else:
            print(f"  无效: {os.path.basename(nc_file)}")
    
    if not valid_files:
        print("\n没有有效的ERA5文件")
        input("\n按Enter继续...")
        return
    
    print(f"\n找到 {len(valid_files)} 个有效文件")
    
    # 询问目标目录
    target_dir = input("\n请输入目标目录路径 (默认: ./data/era5/): ").strip()
    if not target_dir:
        target_dir = config_mgr.config['data_dirs']['era5']
    
    # 复制文件
    print(f"\n正在复制文件到 '{target_dir}'...")
    copied, total = FileOperations.copy_files(source_dir, target_dir, "*.nc")
    
    print(f"\n成功复制 {copied}/{total} 个文件")
    input("\n按Enter继续...")


def process_cygnss_data(config_mgr: ConfigManager):
    """处理CYGNSS数据（匹配ERA5数据）"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "处理CYGNSS数据")
    print("=" * 70)
    
    # 检查目录
    cygnss_dir = config_mgr.config['data_dirs']['cygnss']
    era5_dir = config_mgr.config['data_dirs']['era5']
    output_dir = config_mgr.config['data_dirs']['output']
    
    if not os.path.exists(cygnss_dir):
        print(f"\n错误: 目录 '{cygnss_dir}' 不存在!")
        print("   请先添加CYGNSS文件（选项1）")
        input("\n按Enter继续...")
        return
    
    if not os.path.exists(era5_dir):
        print(f"\n错误: 目录 '{era5_dir}' 不存在!")
        print("   请先添加ERA5文件（选项2）")
        input("\n按Enter继续...")
        return
    
    # 获取CYGNSS文件
    cygnss_ncfiles = glob.glob(os.path.join(cygnss_dir, '*.nc'))
    
    if not cygnss_ncfiles:
        print(f"\n在 '{cygnss_dir}' 中未找到CYGNSS NetCDF文件")
        print("   请先添加CYGNSS文件（选项1）")
        input("\n按Enter继续...")
        return
    
    print(f"\n找到 {len(cygnss_ncfiles)} 个CYGNSS NetCDF文件")
    
    # 获取ERA5文件
    era5_ncfiles = glob.glob(os.path.join(era5_dir, 'era5_reanalysis_shts_????????.nc'))
    
    if not era5_ncfiles:
        print(f"\n在 '{era5_dir}' 中未找到ERA5 NetCDF文件")
        print("   请先添加ERA5文件（选项2）")
        input("\n按Enter继续...")
        return
    
    print(f"找到 {len(era5_ncfiles)} 个ERA5 NetCDF文件")
    
    # 检查磁盘空间
    if not DataValidator.check_disk_space(required_gb=5):
        print("\n警告: 磁盘空间可能不足")
        confirm = input("是否继续？(y/n): ").strip().lower()
        if confirm != 'y':
            return
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 询问要处理的变量
    print("\n" + "=" * 70)
    print("可用的CYGNSS变量:")
    print("spacecraft_num, ddm_timestamp_utc, sp_lat, sp_lon,")
    print("brcs, sp_inc_angle, ddm_nbrcs, ddm_les, nst_att_status,")
    print("sp_rx_gain, rx_to_sp_range, tx_to_sp_range, quality_flags")
    
    default_vars = (
        'spacecraft_num', 'ddm_timestamp_utc', 'sp_lat', 'sp_lon',
        'brcs', 'sp_inc_angle', 'ddm_nbrcs', 'ddm_les',
        'nst_att_status', 'sp_rx_gain', 'rx_to_sp_range',
        'tx_to_sp_range', 'quality_flags'
    )
    
    vars_input = input(f"\n请输入要处理的变量（用逗号分隔，按Enter使用默认值）:\n默认值: {', '.join(default_vars)}\n> ").strip()
    
    if vars_input:
        try:
            cygnss_vars = tuple([v.strip() for v in vars_input.split(',')])
        except:
            print("\n输入无效，使用默认变量")
            cygnss_vars = default_vars
    else:
        cygnss_vars = default_vars
    
    # 询问处理方式
    print("\n" + "=" * 70)
    print("处理方式:")
    print("1. 单线程处理（适合调试）")
    print("2. 多线程并行处理（推荐，性能更高）")
    
    process_mode = input("\n请选择处理方式 (1-2, 默认: 2): ").strip()
    if not process_mode:
        process_mode = '2'
    
    # 配置处理器
    config = config_mgr.config.copy()
    if process_mode == '1':
        config['processing']['max_workers'] = 1
        config['processing']['use_multiprocessing'] = False
    
    processor = CygnssProcessor(config)
    
    # 开始处理
    print(f"\n{'=' * 70}")
    print(f"开始处理 {len(cygnss_ncfiles)} 个文件...")
    print("=" * 70)
    
    # 显示配置
    print(f"\n处理配置:")
    print(f"  - 最大工作线程: {config['processing']['max_workers']}")
    print(f"  - 使用多进程: {config['processing']['use_multiprocessing']}")
    print(f"  - RCG最小值: {config['quality_control']['rcg_min']}")
    
    input("\n按Enter开始处理...")
    
    # 创建进度跟踪器
    progress = ProgressTracker(len(cygnss_ncfiles), "处理文件")
    
    # 处理文件
    start_time = time.time()
    
    if config['processing']['max_workers'] > 1:
        # 并行处理
        results = processor.process_files_parallel(cygnss_ncfiles)
    else:
        # 单线程处理
        results = []
        for filepath in cygnss_ncfiles:
            result = processor.process_file(filepath)
            results.append(result)
            progress.update()
    
    total_time = time.time() - start_time
    
    # 显示统计信息
    stats = processor.get_statistics()
    
    print(f"\n{'=' * 70}")
    print(f"处理完成!")
    print(f"{'=' * 70}")
    print(f"统计信息:")
    print(f"  - 处理文件数: {stats['files_processed']}/{len(cygnss_ncfiles)}")
    print(f"  - 处理记录数: {stats['records_processed']}")
    print(f"  - 错误数: {stats['errors']}")
    print(f"  - 总耗时: {total_time:.2f}s")
    print(f"  - 平均速度: {stats['records_processed']/total_time:.2f} 条/秒")
    print(f"  - 输出目录: {output_dir}")
    print("=" * 70)
    
    input("\n按Enter继续...")


def export_processed_data(config_mgr: ConfigManager):
    """导出处理后的数据到自定义位置"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "导出处理后的数据")
    print("=" * 70)
    
    # 检查是否存在处理后的数据
    output_dir = config_mgr.config['data_dirs']['output']
    
    if not os.path.exists(output_dir):
        print(f"\n错误: 目录 '{output_dir}' 不存在!")
        print("   请先处理CYGNSS数据（选项3）")
        input("\n按Enter继续...")
        return
    
    # 获取CSV文件
    csv_files = glob.glob(os.path.join(output_dir, '*.csv'))
    
    if not csv_files:
        print(f"\n在 '{output_dir}' 中未找到CSV文件")
        print("   请先处理CYGNSS数据（选项3）")
        input("\n按Enter继续...")
        return
    
    print(f"\n找到 {len(csv_files)} 个CSV文件在 '{output_dir}'")
    
    # 显示文件列表
    print("\n文件列表:")
    for csv_file in csv_files:
        file_info = get_file_info(csv_file)
        size_str = file_info.get('size_formatted', '未知')
        print(f"  - {os.path.basename(csv_file)} ({size_str})")
    
    # 询问导出目录
    export_dir = input("\n请输入导出目录路径: ").strip()
    
    if not export_dir:
        print("\n错误: 导出目录不能为空!")
        input("\n按Enter继续...")
        return
    
    # 如果导出目录不存在则创建
    os.makedirs(export_dir, exist_ok=True)
    
    # 询问自定义文件名
    custom_name = input("\n请输入自定义文件名（不带扩展名，按Enter使用原始名称）: ").strip()
    
    # 询问是否合并文件
    merge_option = input("\n是否将所有文件合并为一个？(y/n, 默认: n): ").strip().lower()
    merge = merge_option == 'y'
    
    # 导出文件
    print(f"\n{'=' * 70}")
    print(f"正在导出 {len(csv_files)} 个文件...")
    print("=" * 70)
    
    # 读取所有CSV文件
    import pandas as pd
    
    results = []
    for csv_file in csv_files:
        try:
            df = pd.read_csv(csv_file)
            results.append((csv_file, df))
            print(f"  已加载: {os.path.basename(csv_file)}")
        except Exception as e:
            print(f"  加载 {os.path.basename(csv_file)} 失败: {e}")
    
    # 导出
    exported_files = export_to_csv(results, export_dir, merge, custom_name)
    
    print(f"\n{'=' * 70}")
    print(f"导出完成!")
    print(f"  成功导出: {len(exported_files)} 个文件")
    print(f"  导出目录: {export_dir}")
    print("=" * 70)
    input("\n按Enter继续...")


def view_directory_contents(config_mgr: ConfigManager):
    """查看当前目录内容"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "目录内容")
    print("=" * 70)
    
    directories = [
        (config_mgr.config['data_dirs']['cygnss'], 'CYGNSS NetCDF文件'),
        (config_mgr.config['data_dirs']['era5'], 'ERA5 NetCDF文件'),
        (config_mgr.config['data_dirs']['output'], '处理后的CSV文件'),
        ('.', '当前目录')
    ]
    
    for dir_path, description in directories:
        print(f"\n{description} ({dir_path}):")
        if os.path.exists(dir_path):
            files = [f for f in os.listdir(dir_path) if os.path.isfile(os.path.join(dir_path, f))]
            if files:
                for f in files:
                    file_info = get_file_info(os.path.join(dir_path, f))
                    size_str = file_info.get('size_formatted', '未知')
                    print(f"  - {f} ({size_str})")
            else:
                print("  (空)")
        else:
            print("  (目录不存在)")
    
    print(f"\n{'=' * 70}")
    input("\n按Enter继续...")


def view_available_variables():
    """查看可用变量"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "可用变量")
    print("=" * 70)
    
    print("\nCYGNSS L1 变量:")
    print("spacecraft_num, ddm_timestamp_utc, ddm_timestamp_gps_week, ddm_timestamp_gps_sec,")
    print("nst_att_status, prn_code, track_id, ddm_ant, sp_lat, sp_lon, sp_alt,")
    print("sp_inc_angle, sp_rx_gain, gps_eirp, ddm_snr, rx_to_sp_range, tx_to_sp_range,")
    print("ddm_nbrcs, ddm_les, ddm_brcs_uncert, quality_flags, raw_counts,")
    print("power_analog, brcs, eff_scatter, fresnel_coeff, brcs_ddm_sp_bin_delay_row,")
    print("brcs_ddm_sp_bin_dopp_col, delay_resolution, dopp_resolution")
    
    print("\nERA5 变量:")
    print("longitude, latitude, time, u10, v10, shts")
    
    print(f"\n{'=' * 70}")
    input("\n按Enter继续...")


def view_system_info():
    """查看系统信息"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "系统信息")
    print("=" * 70)
    
    # Python版本
    print(f"\nPython版本: {sys.version}")
    
    # 操作系统
    print(f"操作系统: {os.name}")
    
    # 内存使用
    memory_info = MemoryMonitor.get_memory_usage()
    if memory_info:
        print(f"\n内存使用:")
        print(f"  - 常驻内存: {memory_info['rss_mb']:.2f} MB")
        print(f"  - 虚拟内存: {memory_info['vms_mb']:.2f} MB")
        print(f"  - 使用百分比: {memory_info['percent']:.2f}%")
        print(f"  - 系统可用: {memory_info['system_available_gb']:.2f} GB")
    
    # 磁盘空间
    import shutil
    total, used, free = shutil.disk_usage(".")
    print(f"\n磁盘空间:")
    print(f"  - 总空间: {total / (1024**3):.2f} GB")
    print(f"  - 已用空间: {used / (1024**3):.2f} GB")
    print(f"  - 可用空间: {free / (1024**3):.2f} GB")
    
    # 检查依赖
    print(f"\n依赖检查:")
    try:
        import numpy
        print(f"  NumPy: {numpy.__version__}")
    except ImportError:
        print(f"  NumPy: 未安装")
    
    try:
        import pandas
        print(f"  Pandas: {pandas.__version__}")
    except ImportError:
        print(f"  Pandas: 未安装")
    
    try:
        import netCDF4
        print(f"  NetCDF4: {netCDF4.__version__}")
    except ImportError:
        print(f"  NetCDF4: 未安装")
    
    try:
        import matplotlib
        print(f"  Matplotlib: {matplotlib.__version__}")
    except ImportError:
        print(f"  Matplotlib: 未安装")
    
    print(f"\n{'=' * 70}")
    input("\n按Enter继续...")


def run_example_usage():
    """运行示例程序"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "运行示例程序")
    print("=" * 70)
    
    print("\n示例程序将演示:")
    print("1. 配置管理")
    print("2. 文件操作")
    print("3. 数据验证")
    print("4. 进度跟踪")
    
    input("\n按Enter开始...")
    
    # 示例：配置管理
    print("\n" + "=" * 70)
    print("示例1: 配置管理")
    print("=" * 70)
    
    config_mgr = ConfigManager()
    print("\n当前配置:")
    for key, value in config_mgr.config.items():
        print(f"  {key}: {value}")
    
    # 示例：文件操作
    print("\n" + "=" * 70)
    print("示例2: 文件操作")
    print("=" * 70)
    
    print("\n创建目录结构...")
    FileOperations.create_directory_structure(".")
    
    # 示例：数据验证
    print("\n" + "=" * 70)
    print("示例3: 数据验证")
    print("=" * 70)
    
    print("\n检查磁盘空间...")
    if DataValidator.check_disk_space(required_gb=1):
        print("磁盘空间检查通过")
    else:
        print("警告: 磁盘空间不足")
    
    # 示例：进度跟踪
    print("\n" + "=" * 70)
    print("示例4: 进度跟踪")
    print("=" * 70)
    
    print("\n模拟进度跟踪...")
    progress = ProgressTracker(10, "示例任务")
    for i in range(10):
        time.sleep(0.1)
        progress.update()
    progress.finish()
    
    print(f"\n{'=' * 70}")
    print("示例程序完成!")
    print("=" * 70)
    input("\n按Enter继续...")


def view_help():
    """查看帮助文档"""
    clear_screen()
    print_header()
    print("\n" + "=" * 70)
    print(" " * 20 + "帮助文档")
    print("=" * 70)
    
    print("""
使用流程:

1. 准备数据
   - 下载CYGNSS L1数据 (.nc格式)
   - 下载ERA5再分析数据 (.nc格式)

2. 添加文件
   - 选择菜单项 1: 添加CYGNSS文件
   - 选择菜单项 2: 添加ERA5文件

3. 处理数据
   - 选择菜单项 3: 处理CYGNSS数据
   - 程序会自动:
     * 读取CYGNSS文件
     * 匹配ERA5数据
     * 进行质量控制
     * 保存结果到CSV

4. 导出结果
   - 选择菜单项 4: 导出处理结果
   - 可选择合并文件或单独导出

性能优化:
   - 使用NumPy向量化计算
   - 多线程并行处理
   - 内存优化
   - 缓存机制

常见问题:
   Q: 程序运行缓慢?
   A: 增加max_workers参数，使用SSD硬盘

   Q: 中文显示乱码?
   A: 确保系统安装了中文字体

   Q: 内存不足?
   A: 减少chunk_size参数，或分批处理数据

技术支持:
   - 邮箱: shuan293@foxmail.com
   - GitHub: https://github.com/yourusername
    """)
    
    print(f"\n{'=' * 70}")
    input("\n按Enter继续...")


def main():
    """主函数"""
    # 初始化日志
    LoggerManager.setup_logging(log_dir="logs", log_level="INFO")
    
    # 初始化配置管理器
    config_mgr = ConfigManager()
    
    # 创建目录结构
    FileOperations.create_directory_structure(".")
    
    while True:
        clear_screen()
        print_header()
        print_menu()
        
        choice = input("\n请选择操作 (1-10): ").strip()
        
        if choice == '1':
            add_cygnss_files(config_mgr)
        elif choice == '2':
            add_era5_files(config_mgr)
        elif choice == '3':
            process_cygnss_data(config_mgr)
        elif choice == '4':
            export_processed_data(config_mgr)
        elif choice == '5':
            view_directory_contents(config_mgr)
        elif choice == '6':
            view_available_variables()
        elif choice == '7':
            view_system_info()
        elif choice == '8':
            run_example_usage()
        elif choice == '9':
            view_help()
        elif choice == '10':
            print("\n" + "=" * 70)
            print(" " * 25 + "再见!")
            print("=" * 70)
            print("感谢使用CYGNSS数据处理 - Windows高性能版本")
            print("=" * 70)
            break
        else:
            print("\n无效选项! 请输入1-10之间的数字。")
            input("\n按Enter继续...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n程序发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按Enter退出...")
        sys.exit(1)
