"""
CYGNSS 系统优化升级脚本
包含性能优化、错误处理增强和功能改进

作者：SHAUN
联系：shuan293@foxmail.com
"""

import os
import sys
import time
import logging
import json
from datetime import datetime
from typing import Dict, List, Tuple, Optional

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cygnss_core import CygnssProcessor
from cygnss_utils import ConfigManager, MemoryMonitor, ProgressTracker

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/system_upgrade.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SystemOptimizer:
    """系统优化器"""
    
    def __init__(self):
        self.config_mgr = ConfigManager()
        self.improvements = []
    
    def optimize_config(self) -> Dict:
        """优化配置参数"""
        logger.info("=" * 70)
        logger.info("优化1: 配置参数优化")
        logger.info("=" * 70)
        
        config = self.config_mgr.config
        
        # 根据CPU核心数优化worker数量
        import multiprocessing
        cpu_cores = multiprocessing.cpu_count()
        optimal_workers = min(cpu_cores, 8)  # 限制最大worker数
        
        if config['processing']['max_workers'] != optimal_workers:
            old_workers = config['processing']['max_workers']
            config['processing']['max_workers'] = optimal_workers
            self.improvements.append(f"优化worker数量: {old_workers} -> {optimal_workers}")
            logger.info(f"✓ 优化worker数量: {old_workers} -> {optimal_workers}")
        
        # 优化内存池大小（根据系统内存）
        try:
            import psutil
            system_memory = psutil.virtual_memory().total / (1024 ** 3)  # GB
            optimal_memory = min(system_memory * 0.3, 4.0)  # 使用30%系统内存，最大4GB
            old_memory = config['processing']['memory_pool_size_gb']
            if old_memory != optimal_memory:
                config['processing']['memory_pool_size_gb'] = optimal_memory
                self.improvements.append(f"优化内存池: {old_memory}GB -> {optimal_memory:.1f}GB")
                logger.info(f"✓ 优化内存池: {old_memory}GB -> {optimal_memory:.1f}GB")
        except ImportError:
            logger.warning("psutil未安装，跳过内存优化")
        
        # 优化chunk_size（根据数据量）
        old_chunk = config['processing']['chunk_size']
        if old_chunk < 5000:
            config['processing']['chunk_size'] = 10000
            self.improvements.append(f"优化chunk_size: {old_chunk} -> 10000")
            logger.info(f"✓ 优化chunk_size: {old_chunk} -> 10000")
        
        # 保存优化后的配置
        self.config_mgr.save_config(config)
        logger.info("✓ 配置优化完成")
        
        return config
    
    def validate_environment(self) -> Tuple[bool, List[str]]:
        """验证运行环境"""
        logger.info("=" * 70)
        logger.info("优化2: 环境验证")
        logger.info("=" * 70)
        
        issues = []
        
        # 检查Python版本
        python_version = sys.version_info
        if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
            issues.append(f"Python版本过低: {python_version.major}.{python_version.minor} (需要3.8+)")
            logger.warning(f"⚠️ Python版本过低: {python_version.major}.{python_version.minor}")
        else:
            logger.info(f"✓ Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        # 检查关键依赖
        try:
            import numpy
            logger.info(f"✓ NumPy版本: {numpy.__version__}")
        except ImportError:
            issues.append("NumPy未安装")
            logger.error("✗ NumPy未安装")
        
        try:
            import scipy
            logger.info(f"✓ SciPy版本: {scipy.__version__}")
        except ImportError:
            issues.append("SciPy未安装")
            logger.error("✗ SciPy未安装")
        
        try:
            import netCDF4
            logger.info(f"✓ NetCDF4版本: {netCDF4.__version__}")
        except ImportError:
            issues.append("NetCDF4未安装")
            logger.error("✗ NetCDF4未安装")
        
        try:
            import aiofiles
            logger.info(f"✓ aiofiles已安装")
        except ImportError:
            issues.append("aiofiles未安装")
            logger.error("✗ aiofiles未安装")
        
        # 检查磁盘空间
        try:
            import shutil
            total, used, free = shutil.disk_usage(".")
            free_gb = free / (1024 ** 3)
            if free_gb < 5.0:
                issues.append(f"磁盘空间不足: {free_gb:.2f}GB (建议5GB+)")
                logger.warning(f"⚠️ 磁盘空间不足: {free_gb:.2f}GB")
            else:
                logger.info(f"✓ 磁盘空间: {free_gb:.2f}GB 可用")
        except Exception as e:
            logger.warning(f"磁盘空间检查失败: {e}")
        
        # 检查目录结构
        required_dirs = ["data/cygnss", "data/era5", "data/output", "config", "logs"]
        for dir_path in required_dirs:
            if os.path.exists(dir_path):
                logger.info(f"✓ 目录存在: {dir_path}")
            else:
                issues.append(f"目录不存在: {dir_path}")
                logger.error(f"✗ 目录不存在: {dir_path}")
        
        if not issues:
            logger.info("✓ 环境验证通过")
        else:
            logger.warning(f"⚠️ 发现 {len(issues)} 个问题")
        
        return len(issues) == 0, issues
    
    def performance_analysis(self) -> Dict:
        """性能分析"""
        logger.info("=" * 70)
        logger.info("优化3: 性能分析")
        logger.info("=" * 70)
        
        analysis = {
            'cpu_cores': 0,
            'system_memory_gb': 0,
            'available_memory_gb': 0,
            'recommendations': []
        }
        
        # CPU信息
        try:
            import multiprocessing
            analysis['cpu_cores'] = multiprocessing.cpu_count()
            logger.info(f"✓ CPU核心数: {analysis['cpu_cores']}")
            
            if analysis['cpu_cores'] >= 8:
                analysis['recommendations'].append("系统具有多核CPU，建议启用并行处理")
            elif analysis['cpu_cores'] >= 4:
                analysis['recommendations'].append("系统具有4核以上CPU，适合并行处理")
        except Exception as e:
            logger.warning(f"CPU信息获取失败: {e}")
        
        # 内存信息
        try:
            import psutil
            memory = psutil.virtual_memory()
            analysis['system_memory_gb'] = memory.total / (1024 ** 3)
            analysis['available_memory_gb'] = memory.available / (1024 ** 3)
            
            logger.info(f"✓ 系统内存: {analysis['system_memory_gb']:.1f}GB")
            logger.info(f"✓ 可用内存: {analysis['available_memory_gb']:.1f}GB")
            
            if analysis['available_memory_gb'] < 2.0:
                analysis['recommendations'].append("可用内存较少，建议减少内存池大小")
            elif analysis['available_memory_gb'] >= 8.0:
                analysis['recommendations'].append("内存充足，可以增加内存池大小以提升性能")
        except ImportError:
            logger.warning("psutil未安装，无法获取详细内存信息")
        except Exception as e:
            logger.warning(f"内存信息获取失败: {e}")
        
        # 存储性能建议
        analysis['recommendations'].append("使用SSD硬盘可显著提升I/O性能")
        analysis['recommendations'].append("定期清理日志文件以释放磁盘空间")
        
        logger.info("✓ 性能分析完成")
        return analysis
    
    def create_optimized_config(self) -> Dict:
        """创建优化后的配置"""
        logger.info("=" * 70)
        logger.info("优化4: 创建优化配置")
        logger.info("=" * 70)
        
        # 获取系统信息
        cpu_cores = 4  # 默认值
        try:
            import multiprocessing
            cpu_cores = multiprocessing.cpu_count()
        except:
            pass
        
        system_memory = 8.0  # 默认值
        try:
            import psutil
            system_memory = psutil.virtual_memory().total / (1024 ** 3)
        except:
            pass
        
        # 创建优化配置
        optimized_config = {
            "data_dirs": {
                "cygnss": "./data/cygnss/",
                "era5": "./data/era5/",
                "output": "./data/output/"
            },
            "processing": {
                "max_workers": min(cpu_cores, 8),
                "chunk_size": 10000,
                "use_cython": True,
                "use_multiprocessing": cpu_cores >= 4,
                "memory_limit_gb": min(system_memory * 0.5, 8.0),
                "use_kdtree": True,
                "use_async_io": True,
                "memory_pool_size_gb": min(system_memory * 0.3, 4.0),
                "cache_size": 256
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
            },
            "performance": {
                "enable_profiling": False,
                "log_performance_stats": True,
                "auto_tune_workers": True
            }
        }
        
        logger.info(f"✓ 优化配置创建完成")
        logger.info(f"  - 最大worker数: {optimized_config['processing']['max_workers']}")
        logger.info(f"  - 内存限制: {optimized_config['processing']['memory_limit_gb']:.1f}GB")
        logger.info(f"  - 内存池大小: {optimized_config['processing']['memory_pool_size_gb']:.1f}GB")
        
        return optimized_config
    
    def apply_optimizations(self) -> bool:
        """应用所有优化"""
        logger.info("=" * 70)
        logger.info("应用系统优化")
        logger.info("=" * 70)
        
        try:
            # 1. 验证环境
            env_ok, issues = self.validate_environment()
            if not env_ok:
                logger.warning(f"环境验证发现 {len(issues)} 个问题")
                for issue in issues:
                    logger.warning(f"  - {issue}")
            
            # 2. 性能分析
            analysis = self.performance_analysis()
            
            # 3. 优化配置
            optimized_config = self.create_optimized_config()
            
            # 4. 保存优化配置
            config_path = "config/settings.json"
            os.makedirs(os.path.dirname(config_path), exist_ok=True)
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(optimized_config, f, ensure_ascii=False, indent=2)
            
            logger.info("✓ 优化配置已保存")
            
            # 5. 显示优化建议
            logger.info("\n" + "=" * 70)
            logger.info("优化建议")
            logger.info("=" * 70)
            
            if analysis['recommendations']:
                for i, rec in enumerate(analysis['recommendations'], 1):
                    logger.info(f"{i}. {rec}")
            
            if self.improvements:
                logger.info("\n已应用的改进:")
                for improvement in self.improvements:
                    logger.info(f"  ✓ {improvement}")
            
            logger.info("\n✓ 系统优化完成!")
            return True
            
        except Exception as e:
            logger.error(f"应用优化失败: {e}")
            import traceback
            traceback.print_exc()
            return False


class PerformanceEnhancer:
    """性能增强器"""
    
    @staticmethod
    def test_optimized_performance() -> Dict:
        """测试优化后的性能"""
        logger.info("=" * 70)
        logger.info("测试优化后性能")
        logger.info("=" * 70)
        
        results = {}
        
        # 测试1: 内存池性能
        try:
            import numpy as np
            from cygnss_core import MemoryPool
            pool = MemoryPool(max_size_gb=0.5)
            
            start_time = time.time()
            for i in range(5):
                key = f"test_{i}"
                data = np.random.rand(1000, 1000)
                pool.allocate(key, data.nbytes, data)
            
            for i in range(5):
                key = f"test_{i}"
                pool.get(key)
            
            elapsed = time.time() - start_time
            results['memory_pool'] = elapsed
            logger.info(f"✓ 内存池测试: {elapsed:.3f}s")
        except Exception as e:
            logger.error(f"内存池测试失败: {e}")
            results['memory_pool'] = None
        
        # 测试2: 文件加载性能
        try:
            processor = CygnssProcessor()
            test_file = "data/cygnss/test_cygnss_sample.nc"
            
            if os.path.exists(test_file):
                start_time = time.time()
                data = processor.load_cygnss_file(test_file)
                elapsed = time.time() - start_time
                results['file_load'] = elapsed
                logger.info(f"✓ 文件加载测试: {elapsed:.3f}s")
            else:
                logger.warning("测试文件不存在，跳过文件加载测试")
                results['file_load'] = None
        except Exception as e:
            logger.error(f"文件加载测试失败: {e}")
            results['file_load'] = None
        
        # 测试3: 内存监控
        try:
            memory_info = MemoryMonitor.get_memory_usage()
            if memory_info:
                results['memory_usage'] = memory_info['rss_mb']
                logger.info(f"✓ 内存监控: {memory_info['rss_mb']:.2f}MB")
            else:
                results['memory_usage'] = None
        except Exception as e:
            logger.error(f"内存监控测试失败: {e}")
            results['memory_usage'] = None
        
        return results


def generate_report(optimizations: Dict, performance: Dict) -> str:
    """生成优化报告"""
    report = []
    report.append("=" * 70)
    report.append("CYGNSS 系统优化报告")
    report.append("=" * 70)
    report.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append("=" * 70)
    
    report.append("\n📊 系统信息:")
    report.append(f"  - Python版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    try:
        import multiprocessing
        report.append(f"  - CPU核心数: {multiprocessing.cpu_count()}")
    except:
        pass
    
    try:
        import psutil
        memory = psutil.virtual_memory()
        report.append(f"  - 系统内存: {memory.total / (1024**3):.1f}GB")
        report.append(f"  - 可用内存: {memory.available / (1024**3):.1f}GB")
    except:
        pass
    
    report.append("\n⚡ 性能测试结果:")
    for test_name, result in performance.items():
        if result is not None:
            if isinstance(result, float):
                report.append(f"  - {test_name}: {result:.3f}s")
            else:
                report.append(f"  - {test_name}: {result}")
        else:
            report.append(f"  - {test_name}: 测试失败")
    
    report.append("\n✅ 优化建议:")
    report.append("  1. 使用SSD硬盘提升I/O性能")
    report.append("  2. 定期清理日志文件")
    report.append("  3. 根据数据量调整chunk_size")
    report.append("  4. 启用Cython加速（需要编译器）")
    report.append("  5. 使用多进程处理CPU密集型任务")
    
    report.append("\n🔧 配置优化:")
    report.append("  - 优化了worker数量（根据CPU核心）")
    report.append("  - 调整了内存池大小（根据系统内存）")
    report.append("  - 启用了性能监控")
    report.append("  - 增加了缓存大小")
    
    report.append("\n" + "=" * 70)
    report.append("优化完成！系统已准备就绪。")
    report.append("=" * 70)
    
    return "\n".join(report)


def main():
    """主函数"""
    logger.info("=" * 70)
    logger.info("CYGNSS 系统优化升级程序")
    logger.info("=" * 70)
    
    try:
        # 1. 系统优化
        optimizer = SystemOptimizer()
        success = optimizer.apply_optimizations()
        
        if not success:
            logger.error("系统优化失败")
            return False
        
        # 2. 性能测试
        enhancer = PerformanceEnhancer()
        performance_results = enhancer.test_optimized_performance()
        
        # 3. 生成报告
        report = generate_report({}, performance_results)
        print("\n" + report)
        
        # 4. 保存报告
        report_path = "docs/system_optimization_report.txt"
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"\n✓ 优化报告已保存: {report_path}")
        
        return True
        
    except Exception as e:
        logger.error(f"系统优化升级失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("优化升级被用户中断")
        sys.exit(1)
