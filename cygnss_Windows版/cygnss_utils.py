"""
CYGNSS 工具函数模块
本模块提供各种辅助工具函数。

作者：SHAUN
联系：shuan293@foxmail.com
"""

import os
import glob
import json
import shutil
import logging
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import numpy as np

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/cygnss_utils.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_path: str = "config/settings.json"):
        self.config_path = config_path
        self.config = self.load_config()
    
    def load_config(self) -> Dict:
        """加载配置文件"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                logger.info(f"配置文件已加载: {self.config_path}")
                return config
            except Exception as e:
                logger.error(f"加载配置文件失败: {e}")
                return self.get_default_config()
        else:
            logger.warning(f"配置文件不存在，使用默认配置: {self.config_path}")
            return self.get_default_config()
    
    def save_config(self, config: Dict = None):
        """保存配置文件"""
        if config is None:
            config = self.config
        
        # 确保目录存在
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            logger.info(f"配置文件已保存: {self.config_path}")
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
    
    @staticmethod
    def get_default_config() -> Dict:
        """获取默认配置"""
        return {
            "data_dirs": {
                "cygnss": "./data/cygnss/",
                "era5": "./data/era5/",
                "output": "./data/output/"
            },
            "processing": {
                "max_workers": 4,
                "chunk_size": 10000,
                "use_cython": True,
                "use_multiprocessing": False,
                "memory_limit_gb": 4,
                "use_kdtree": True,
                "use_async_io": True,
                "memory_pool_size_gb": 1.0,
                "cache_size": 128
            },
            "quality_control": {
                "rcg_min": 3.0,
                "max_records_per_file": 100000
            },
            "visualization": {
                "dpi": 300,
                "fig_size": [12, 9],
                "font_family": "SimHei"
            },
            "logging": {
                "level": "INFO",
                "max_file_size_mb": 10,
                "backup_count": 5
            }
        }
    
    def update_config(self, key_path: str, value):
        """
        更新配置
        
        Args:
            key_path: 配置路径，如 "data_dirs.cygnss"
            value: 新值
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
        self.save_config()
        logger.info(f"配置已更新: {key_path} = {value}")


class FileOperations:
    """文件操作工具"""
    
    @staticmethod
    def copy_files(source_dir: str, target_dir: str, pattern: str = "*.nc") -> Tuple[int, int]:
        """
        复制文件
        
        Args:
            source_dir: 源目录
            target_dir: 目标目录
            pattern: 文件匹配模式
            
        Returns:
            (成功复制数量, 总文件数量)
        """
        if not os.path.exists(source_dir):
            logger.error(f"源目录不存在: {source_dir}")
            return 0, 0
        
        # 查找文件
        files = glob.glob(os.path.join(source_dir, pattern))
        
        if not files:
            logger.warning(f"在 {source_dir} 中未找到匹配 {pattern} 的文件")
            return 0, 0
        
        # 创建目标目录
        os.makedirs(target_dir, exist_ok=True)
        
        # 复制文件
        copied = 0
        for file in files:
            try:
                dest_file = os.path.join(target_dir, os.path.basename(file))
                shutil.copy2(file, dest_file)
                copied += 1
                logger.info(f"已复制: {os.path.basename(file)}")
            except Exception as e:
                logger.error(f"复制文件失败 {os.path.basename(file)}: {e}")
        
        logger.info(f"文件复制完成: {copied}/{len(files)} 个文件")
        return copied, len(files)
    
    @staticmethod
    def list_directory(dir_path: str, pattern: str = "*") -> List[str]:
        """
        列出目录内容
        
        Args:
            dir_path: 目录路径
            pattern: 文件匹配模式
            
        Returns:
            文件列表
        """
        if not os.path.exists(dir_path):
            return []
        
        files = glob.glob(os.path.join(dir_path, pattern))
        return [os.path.basename(f) for f in files if os.path.isfile(f)]
    
    @staticmethod
    def create_directory_structure(base_dir: str):
        """
        创建目录结构
        
        Args:
            base_dir: 基础目录
        """
        directories = [
            "data/cygnss",
            "data/era5",
            "data/output",
            "config",
            "logs",
            "docs"
        ]
        
        for dir_name in directories:
            full_path = os.path.join(base_dir, dir_name)
            os.makedirs(full_path, exist_ok=True)
            logger.info(f"创建目录: {full_path}")
    
    @staticmethod
    def get_file_info(filepath: str) -> Dict:
        """
        获取文件信息
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件信息字典
        """
        if not os.path.exists(filepath):
            return {}
        
        stat = os.stat(filepath)
        
        return {
            'size': stat.st_size,
            'size_formatted': format_file_size(stat.st_size),
            'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
            'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
        }


class TimeConverter:
    """时间转换工具"""
    
    @staticmethod
    def ymd2mjd(year: int, month: int, day: int) -> int:
        """将年月日转换为儒略日"""
        doy_of_month = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
        yr = year
        if month <= 2:
            yr = yr - 1
        mjd = 365 * year - 678941 + int(yr / 4) - int(yr / 100) + int(yr / 400) + day
        if month != 0:
            mjd = mjd + doy_of_month[month - 1]
        return mjd
    
    @staticmethod
    def mjd2ymd(mjd: int) -> Tuple[int, int, int]:
        """将儒略日转换为年月日"""
        a = int(mjd + 2400000.5 + 0.5)
        b = a + 1537
        c = int((b - 122.1) / 365.25)
        d = int(365.25 * c)
        e = int((b - d) / 30.6001)
        day = int(b - d - int(30.6001 * e) + (mjd + 2400000.5 + 0.5 - a))
        month = e - 1 - 12 * int(e / 14)
        year = c - 4715 - int((7 + month) / 10)
        return year, month, day
    
    @staticmethod
    def hms2sod(hour: int, minute: int, second: float) -> float:
        """将时分秒转换为秒"""
        return hour * 3600 + minute * 60 + second
    
    @staticmethod
    def sod2hms(sod: float) -> Tuple[int, int, float]:
        """将秒转换为时分秒"""
        hour = int(sod / 3600)
        minute = int((sod - hour * 3600) / 60)
        second = sod - hour * 3600 - minute * 60
        return hour, minute, second
    
    @staticmethod
    def date_str_to_mjd(date_str: str) -> int:
        """
        将日期字符串转换为儒略日
        
        Args:
            date_str: 日期字符串，格式 YYYYMMDD
            
        Returns:
            儒略日
        """
        year = int(date_str[:4])
        month = int(date_str[4:6])
        day = int(date_str[6:8])
        return TimeConverter.ymd2mjd(year, month, day)


class DataValidator:
    """数据验证工具"""
    
    @staticmethod
    def validate_cygnss_file(filepath: str) -> bool:
        """
        验证CYGNSS文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            是否有效
        """
        try:
            from netCDF4 import Dataset
            
            with Dataset(filepath, 'r') as nc_file:
                # 检查必需的变量
                required_vars = ['spacecraft_num', 'ddm_timestamp_utc', 'sp_lat', 'sp_lon']
                for var in required_vars:
                    if var not in nc_file.variables:
                        logger.warning(f"文件 {filepath} 缺少必需变量: {var}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"验证CYGNSS文件失败 {filepath}: {e}")
            return False
    
    @staticmethod
    def validate_era5_file(filepath: str) -> bool:
        """
        验证ERA5文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            是否有效
        """
        try:
            from netCDF4 import Dataset
            
            with Dataset(filepath, 'r') as nc_file:
                # 检查必需的变量
                required_vars = ['longitude', 'latitude', 'time']
                for var in required_vars:
                    if var not in nc_file.variables:
                        logger.warning(f"文件 {filepath} 缺少必需变量: {var}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"验证ERA5文件失败 {filepath}: {e}")
            return False
    
    @staticmethod
    def check_disk_space(required_gb: float = 10) -> bool:
        """
        检查磁盘空间
        
        Args:
            required_gb: 需要的GB数
            
        Returns:
            是否足够
        """
        import shutil
        
        total, used, free = shutil.disk_usage(".")
        free_gb = free / (1024 ** 3)
        
        if free_gb < required_gb:
            logger.warning(f"磁盘空间不足: 需要 {required_gb}GB, 只有 {free_gb:.2f}GB")
            return False
        
        logger.info(f"磁盘空间检查通过: 可用 {free_gb:.2f}GB")
        return True


class ProgressTracker:
    """进度跟踪器"""
    
    def __init__(self, total: int, description: str = ""):
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = datetime.now()
    
    def update(self, n: int = 1):
        """更新进度"""
        self.current += n
        self._print_progress()
    
    def _print_progress(self):
        """打印进度"""
        percent = (self.current / self.total) * 100
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        if self.current > 0:
            avg_time = elapsed / self.current
            remaining = (self.total - self.current) * avg_time
            remaining_str = f"{remaining:.1f}s"
        else:
            remaining_str = "未知"
        
        print(f"\r{self.description}: {self.current}/{self.total} ({percent:.1f}%) - 剩余时间: {remaining_str}", end="")
        
        if self.current >= self.total:
            print()  # 换行
    
    def finish(self):
        """完成"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        print(f"\n{self.description} 完成! 总耗时: {elapsed:.2f}s")


class LoggerManager:
    """日志管理器"""
    
    @staticmethod
    def setup_logging(log_dir: str = "logs", log_level: str = "INFO"):
        """
        设置日志
        
        Args:
            log_dir: 日志目录
            log_level: 日志级别
        """
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, "app.log")
        
        # 配置日志级别
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR
        }
        
        level = level_map.get(log_level.upper(), logging.INFO)
        
        # 配置日志格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        
        # 配置根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        
        logger.info(f"日志已配置: {log_file}, 级别: {log_level}")


class MemoryMonitor:
    """内存监控器"""
    
    @staticmethod
    def get_memory_usage() -> Dict:
        """
        获取内存使用情况
        
        Returns:
            内存使用信息
        """
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            
            return {
                'rss_mb': memory_info.rss / (1024 ** 2),  # 常驻内存
                'vms_mb': memory_info.vms / (1024 ** 2),  # 虚拟内存
                'percent': process.memory_percent(),
                'system_available_gb': psutil.virtual_memory().available / (1024 ** 3)
            }
        except ImportError:
            logger.warning("psutil未安装，无法监控内存，返回模拟数据")
            # 返回模拟数据以保持程序运行
            return {
                'rss_mb': 0.0,
                'vms_mb': 0.0,
                'percent': 0.0,
                'system_available_gb': 0.0
            }
        except Exception as e:
            logger.warning(f"获取内存信息失败: {e}")
            return {
                'rss_mb': 0.0,
                'vms_mb': 0.0,
                'percent': 0.0,
                'system_available_gb': 0.0
            }
    
    @staticmethod
    def check_memory_limit(limit_gb: float) -> bool:
        """
        检查内存是否超过限制
        
        Args:
            limit_gb: 内存限制（GB）
            
        Returns:
            是否在限制内
        """
        memory_info = MemoryMonitor.get_memory_usage()
        
        if not memory_info:
            return True
        
        if memory_info['rss_mb'] > limit_gb * 1024:
            logger.warning(f"内存使用超过限制: {memory_info['rss_mb']:.2f}MB > {limit_gb * 1024:.2f}MB")
            return False
        
        return True


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 文件大小（字节）
        
    Returns:
        格式化后的字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def get_file_info(filepath: str) -> Dict:
    """
    获取文件信息
    
    Args:
        filepath: 文件路径
        
    Returns:
        文件信息字典
    """
    if not os.path.exists(filepath):
        return {}
    
    stat = os.stat(filepath)
    
    return {
        'size': stat.st_size,
        'size_formatted': format_file_size(stat.st_size),
        'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S'),
        'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
    }


if __name__ == "__main__":
    # 测试代码
    print("CYGNSS Utils Module")
    print("=" * 50)
    
    # 测试配置管理器
    config_mgr = ConfigManager()
    print("\n默认配置:")
    print(json.dumps(config_mgr.config, ensure_ascii=False, indent=2))
    
    # 测试目录创建
    print("\n测试目录创建...")
    FileOperations.create_directory_structure(".")
    
    print("\n工具模块已准备就绪！")
