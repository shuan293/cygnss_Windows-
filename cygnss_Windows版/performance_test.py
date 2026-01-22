"""
CYGNSS 性能测试脚本
用于测试和验证优化后的性能提升

作者：SHAUN
联系：shuan293@foxmail.com
"""

import time
import numpy as np
import pandas as pd
from cygnss_core import CygnssProcessor, MemoryPool
from cygnss_utils import ConfigManager
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/performance_test.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def test_memory_pool():
    """测试内存池性能"""
    logger.info("=" * 70)
    logger.info("测试1: 内存池性能")
    logger.info("=" * 70)
    
    # 创建内存池
    pool = MemoryPool(max_size_gb=0.5)
    
    # 测试分配和获取
    start_time = time.time()
    
    # 分配数据
    for i in range(10):
        key = f"test_data_{i}"
        size = 10 * 1024 * 1024  # 10MB
        data = np.random.rand(1000, 1000)
        pool.allocate(key, size, data)
    
    # 获取数据
    for i in range(10):
        key = f"test_data_{i}"
        data = pool.get(key)
    
    elapsed = time.time() - start_time
    
    stats = pool.get_stats()
    logger.info(f"内存池测试完成，耗时: {elapsed:.3f}s")
    logger.info(f"内存池统计:")
    logger.info(f"  - 分配内存: {stats['allocated_mb']:.2f}MB")
    logger.info(f"  - 缓存命中率: {stats['hit_rate']:.2%}")
    logger.info(f"  - 缓存大小: {stats['pool_size']}")
    
    return elapsed


def test_kdtree_performance():
    """测试KD树性能"""
    logger.info("=" * 70)
    logger.info("测试2: KD树性能对比")
    logger.info("=" * 70)
    
    from scipy.spatial import cKDTree
    
    # 生成测试数据
    n_points = 10000
    n_grid = 100
    
    # 网格点
    grid_lat = np.linspace(-60, 60, n_grid)
    grid_lon = np.linspace(-180, 180, n_grid)
    
    # 查询点
    query_lat = np.random.uniform(-60, 60, n_points)
    query_lon = np.random.uniform(-180, 180, n_points)
    
    # 方法1: 循环搜索（原始方法）
    start_time = time.time()
    indices_loop = []
    for i in range(n_points):
        idx_lat = np.argmin(np.abs(grid_lat - query_lat[i]))
        idx_lon = np.argmin(np.abs(grid_lon - query_lon[i]))
        indices_loop.append((idx_lat, idx_lon))
    time_loop = time.time() - start_time
    
    # 方法2: KD树搜索（优化方法）
    start_time = time.time()
    grid_points = np.column_stack([
        np.repeat(grid_lat, len(grid_lon)),
        np.tile(grid_lon, len(grid_lat))
    ])
    kdtree = cKDTree(grid_points)
    query_points = np.column_stack([query_lat, query_lon])
    distances, indices = kdtree.query(query_points, k=1)
    time_kdtree = time.time() - start_time
    
    # 转换索引
    indices_kdtree = []
    for idx in indices:
        lat_idx = idx // len(grid_lon)
        lon_idx = idx % len(grid_lon)
        indices_kdtree.append((lat_idx, lon_idx))
    
    logger.info(f"KD树性能测试完成:")
    logger.info(f"  - 循环搜索耗时: {time_loop:.3f}s")
    logger.info(f"  - KD树搜索耗时: {time_kdtree:.3f}s")
    logger.info(f"  - 性能提升: {time_loop / time_kdtree:.1f}x")
    
    # 验证结果一致性
    matches = sum(1 for i, j in zip(indices_loop, indices_kdtree) if i == j)
    logger.info(f"  - 结果一致性: {matches}/{n_points} ({matches/n_points:.2%})")
    
    return time_loop, time_kdtree


def test_vectorized_operations():
    """测试向量化操作性能"""
    logger.info("=" * 70)
    logger.info("测试3: 向量化操作性能")
    logger.info("=" * 70)
    
    # 生成测试数据
    n = 1000000
    
    data1 = np.random.rand(n)
    data2 = np.random.rand(n)
    data3 = np.random.rand(n)
    
    # 方法1: 循环计算
    start_time = time.time()
    result_loop = np.empty(n)
    for i in range(n):
        result_loop[i] = data1[i] * 1e27 / (data2[i] ** 2) / (data3[i] ** 2)
    time_loop = time.time() - start_time
    
    # 方法2: 向量化计算
    start_time = time.time()
    result_vec = data1 * 1e27 / (data2 ** 2) / (data3 ** 2)
    time_vec = time.time() - start_time
    
    logger.info(f"向量化操作测试完成:")
    logger.info(f"  - 循环计算耗时: {time_loop:.3f}s")
    logger.info(f"  - 向量化计算耗时: {time_vec:.3f}s")
    logger.info(f"  - 性能提升: {time_loop / time_vec:.1f}x")
    
    # 验证结果一致性
    diff = np.abs(result_loop - result_vec).max()
    logger.info(f"  - 最大差异: {diff:.2e}")
    
    return time_loop, time_vec


def test_searchsorted_performance():
    """测试searchsorted性能"""
    logger.info("=" * 70)
    logger.info("测试4: 时间匹配性能")
    logger.info("=" * 70)
    
    # 生成测试数据
    n_times = 10000
    n_queries = 100000
    
    times = np.sort(np.random.rand(n_times) * 86400)  # 一天内的秒数
    queries = np.random.rand(n_queries) * 86400
    
    # 方法1: 循环搜索
    start_time = time.time()
    indices_loop = []
    for q in queries:
        idx = np.argmin(np.abs(times - q))
        indices_loop.append(idx)
    time_loop = time.time() - start_time
    
    # 方法2: searchsorted（优化方法）
    start_time = time.time()
    indices_sorted = np.searchsorted(times, queries, side='left')
    # 处理边界情况
    indices_sorted = np.clip(indices_sorted, 0, len(times) - 1)
    time_sorted = time.time() - start_time
    
    logger.info(f"时间匹配测试完成:")
    logger.info(f"  - 循环搜索耗时: {time_loop:.3f}s")
    logger.info(f"  - searchsorted耗时: {time_sorted:.3f}s")
    logger.info(f"  - 性能提升: {time_loop / time_sorted:.1f}x")
    
    # 验证结果一致性
    matches = sum(1 for i, j in zip(indices_loop, indices_sorted) if i == j)
    logger.info(f"  - 结果一致性: {matches}/{n_queries} ({matches/n_queries:.2%})")
    
    return time_loop, time_sorted


def test_memory_usage():
    """测试内存使用"""
    logger.info("=" * 70)
    logger.info("测试5: 内存使用监控")
    logger.info("=" * 70)
    
    from cygnss_utils import MemoryMonitor
    
    # 获取初始内存
    initial_memory = MemoryMonitor.get_memory_usage()
    logger.info(f"初始内存使用:")
    logger.info(f"  - 常驻内存: {initial_memory['rss_mb']:.2f}MB")
    logger.info(f"  - 虚拟内存: {initial_memory['vms_mb']:.2f}MB")
    
    # 创建处理器
    processor = CygnssProcessor()
    
    # 获取处理后内存
    after_memory = MemoryMonitor.get_memory_usage()
    logger.info(f"处理器创建后内存使用:")
    logger.info(f"  - 常驻内存: {after_memory['rss_mb']:.2f}MB")
    logger.info(f"  - 虚拟内存: {after_memory['vms_mb']:.2f}MB")
    
    # 内存池统计
    pool_stats = processor.memory_pool.get_stats()
    logger.info(f"内存池统计:")
    logger.info(f"  - 分配内存: {pool_stats['allocated_mb']:.2f}MB")
    logger.info(f"  - 最大限制: {pool_stats['max_size_mb']:.2f}MB")
    
    return initial_memory, after_memory


def run_all_tests():
    """运行所有性能测试"""
    logger.info("=" * 70)
    logger.info("CYGNSS 性能测试开始")
    logger.info("=" * 70)
    
    results = {}
    
    # 运行测试
    try:
        results['memory_pool'] = test_memory_pool()
    except Exception as e:
        logger.error(f"内存池测试失败: {e}")
    
    try:
        results['kdtree'] = test_kdtree_performance()
    except Exception as e:
        logger.error(f"KD树测试失败: {e}")
    
    try:
        results['vectorized'] = test_vectorized_operations()
    except Exception as e:
        logger.error(f"向量化测试失败: {e}")
    
    try:
        results['searchsorted'] = test_searchsorted_performance()
    except Exception as e:
        logger.error(f"时间匹配测试失败: {e}")
    
    try:
        results['memory'] = test_memory_usage()
    except Exception as e:
        logger.error(f"内存监控测试失败: {e}")
    
    # 总结
    logger.info("=" * 70)
    logger.info("性能测试总结")
    logger.info("=" * 70)
    
    if 'kdtree' in results:
        time_loop, time_kdtree = results['kdtree']
        logger.info(f"KD树优化: {time_loop / time_kdtree:.1f}x 加速")
    
    if 'vectorized' in results:
        time_loop, time_vec = results['vectorized']
        logger.info(f"向量化优化: {time_loop / time_vec:.1f}x 加速")
    
    if 'searchsorted' in results:
        time_loop, time_sorted = results['searchsorted']
        logger.info(f"时间匹配优化: {time_loop / time_sorted:.1f}x 加速")
    
    logger.info("=" * 70)
    logger.info("性能测试完成！")
    logger.info("=" * 70)


if __name__ == "__main__":
    try:
        run_all_tests()
    except KeyboardInterrupt:
        logger.info("测试被用户中断")
    except Exception as e:
        logger.error(f"测试发生错误: {e}")
        import traceback
        traceback.print_exc()
