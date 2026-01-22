"""
CYGNSS 完整功能测试脚本
用于测试程序的完整功能流程

作者：SHAUN
联系：shuan293@foxmail.com
"""

import os
import sys
import time
import logging
from datetime import datetime

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cygnss_core import CygnssProcessor
from cygnss_utils import ConfigManager, DataValidator, FileOperations

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/test_full_functionality.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def test_config_loading():
    """测试配置加载"""
    logger.info("=" * 70)
    logger.info("测试1: 配置加载")
    logger.info("=" * 70)
    
    try:
        config_mgr = ConfigManager()
        logger.info(f"配置文件路径: {config_mgr.config_path}")
        logger.info(f"配置加载成功:")
        logger.info(f"  - CYGNSS目录: {config_mgr.config['data_dirs']['cygnss']}")
        logger.info(f"  - ERA5目录: {config_mgr.config['data_dirs']['era5']}")
        logger.info(f"  - 输出目录: {config_mgr.config['data_dirs']['output']}")
        logger.info(f"  - 最大worker数: {config_mgr.config['processing']['max_workers']}")
        logger.info(f"  - 内存限制: {config_mgr.config['processing']['memory_limit_gb']}GB")
        return True
    except Exception as e:
        logger.error(f"配置加载失败: {e}")
        return False


def test_data_validation():
    """测试数据验证"""
    logger.info("=" * 70)
    logger.info("测试2: 数据验证")
    logger.info("=" * 70)
    
    # 检查CYGNSS测试文件
    cygnss_file = "data/cygnss/test_cygnss_sample.nc"
    if os.path.exists(cygnss_file):
        is_valid = DataValidator.validate_cygnss_file(cygnss_file)
        logger.info(f"CYGNSS测试文件验证: {'通过' if is_valid else '失败'}")
        if is_valid:
            file_info = FileOperations.get_file_info(cygnss_file)
            logger.info(f"  - 文件大小: {file_info.get('size_formatted', 'N/A')}")
    else:
        logger.warning(f"CYGNSS测试文件不存在: {cygnss_file}")
    
    # 检查ERA5测试文件
    era5_file = "data/era5/era5_reanalysis_shts_20240101.nc"
    if os.path.exists(era5_file):
        is_valid = DataValidator.validate_era5_file(era5_file)
        logger.info(f"ERA5测试文件验证: {'通过' if is_valid else '失败'}")
        if is_valid:
            file_info = FileOperations.get_file_info(era5_file)
            logger.info(f"  - 文件大小: {file_info.get('size_formatted', 'N/A')}")
    else:
        logger.warning(f"ERA5测试文件不存在: {era5_file}")
    
    return True


def test_processor_initialization():
    """测试处理器初始化"""
    logger.info("=" * 70)
    logger.info("测试3: 处理器初始化")
    logger.info("=" * 70)
    
    try:
        processor = CygnssProcessor()
        logger.info("处理器初始化成功")
        logger.info(f"  - 内存池大小: {processor.memory_pool.max_size_bytes / 1024**3:.2f}GB")
        logger.info(f"  - 缓存大小: {len(processor.cache)}")
        logger.info(f"  - 配置: {processor.config}")
        return True
    except Exception as e:
        logger.error(f"处理器初始化失败: {e}")
        return False


def test_file_loading():
    """测试文件加载"""
    logger.info("=" * 70)
    logger.info("测试4: 文件加载")
    logger.info("=" * 70)
    
    cygnss_file = "data/cygnss/test_cygnss_sample.nc"
    
    if not os.path.exists(cygnss_file):
        logger.warning(f"CYGNSS测试文件不存在: {cygnss_file}")
        return False
    
    try:
        processor = CygnssProcessor()
        
        start_time = time.time()
        data = processor.load_cygnss_file(cygnss_file)
        load_time = time.time() - start_time
        
        logger.info(f"文件加载成功，耗时: {load_time:.2f}s")
        logger.info(f"  - 数据键数量: {len(data)}")
        logger.info(f"  - 包含的变量: {list(data.keys())}")
        
        if 'spacecraft_num' in data:
            logger.info(f"  - 航天器编号: {data['spacecraft_num']['data']}")
        
        return True
        
    except Exception as e:
        logger.error(f"文件加载失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_memory_monitoring():
    """测试内存监控"""
    logger.info("=" * 70)
    logger.info("测试5: 内存监控")
    logger.info("=" * 70)
    
    from cygnss_utils import MemoryMonitor
    
    try:
        memory_info = MemoryMonitor.get_memory_usage()
        
        if memory_info:
            logger.info("内存监控正常:")
            logger.info(f"  - 常驻内存: {memory_info.get('rss_mb', 0):.2f}MB")
            logger.info(f"  - 虚拟内存: {memory_info.get('vms_mb', 0):.2f}MB")
            logger.info(f"  - 使用率: {memory_info.get('percent', 0):.2f}%")
            logger.info(f"  - 系统可用: {memory_info.get('system_available_gb', 0):.2f}GB")
        else:
            logger.warning("内存监控返回空数据")
        
        # 测试内存限制检查
        is_ok = MemoryMonitor.check_memory_limit(8.0)
        logger.info(f"内存限制检查(8GB): {'通过' if is_ok else '失败'}")
        
        return True
        
    except Exception as e:
        logger.error(f"内存监控测试失败: {e}")
        return False


def test_disk_space():
    """测试磁盘空间检查"""
    logger.info("=" * 70)
    logger.info("测试6: 磁盘空间检查")
    logger.info("=" * 70)
    
    try:
        is_ok = DataValidator.check_disk_space(1.0)
        logger.info(f"磁盘空间检查(1GB): {'通过' if is_ok else '失败'}")
        return True
    except Exception as e:
        logger.error(f"磁盘空间检查失败: {e}")
        return False


def test_directory_structure():
    """测试目录结构"""
    logger.info("=" * 70)
    logger.info("测试7: 目录结构")
    logger.info("=" * 70)
    
    required_dirs = [
        "data/cygnss",
        "data/era5", 
        "data/output",
        "config",
        "logs",
        "docs"
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            logger.info(f"✓ {dir_path} 存在")
        else:
            logger.warning(f"✗ {dir_path} 不存在")
            all_exist = False
    
    return all_exist


def run_all_tests():
    """运行所有测试"""
    logger.info("=" * 70)
    logger.info("CYGNSS 完整功能测试开始")
    logger.info("=" * 70)
    logger.info(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 70)
    
    results = {}
    
    # 运行测试
    tests = [
        ("配置加载", test_config_loading),
        ("数据验证", test_data_validation),
        ("处理器初始化", test_processor_initialization),
        ("文件加载", test_file_loading),
        ("内存监控", test_memory_monitoring),
        ("磁盘空间检查", test_disk_space),
        ("目录结构", test_directory_structure),
    ]
    
    for test_name, test_func in tests:
        try:
            logger.info(f"\n开始测试: {test_name}")
            result = test_func()
            results[test_name] = result
            logger.info(f"测试结果: {'通过' if result else '失败'}")
        except Exception as e:
            logger.error(f"测试 {test_name} 发生异常: {e}")
            results[test_name] = False
    
    # 总结
    logger.info("\n" + "=" * 70)
    logger.info("测试总结")
    logger.info("=" * 70)
    
    passed = sum(1 for r in results.values() if r)
    total = len(results)
    
    logger.info(f"通过测试: {passed}/{total}")
    
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        logger.info(f"  {test_name}: {status}")
    
    logger.info("=" * 70)
    
    if passed == total:
        logger.info("🎉 所有测试通过！")
    else:
        logger.warning(f"⚠️  {total - passed} 个测试失败")
    
    logger.info("=" * 70)
    
    return all(results.values())


if __name__ == "__main__":
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
        sys.exit(1)
    except Exception as e:
        logger.error(f"测试发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
