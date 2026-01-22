"""
CYGNSS 核心处理模块 - 高性能版本
本模块提供CYGNSS数据的高性能处理功能。

性能优化：
1. NumPy向量化计算
2. 多线程并行处理
3. 内存优化
4. 缓存机制
5. 可选Cython加速

作者：SHAUN
联系：shuan293@foxmail.com
"""

import numpy as np
import numpy.ma as ma
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from functools import lru_cache
import os
import glob
import logging
from typing import Tuple, List, Dict, Optional
import time
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
import asyncio
import aiofiles
from collections import deque
import gc

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/cygnss_core.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 尝试导入Cython加速模块（可选）
try:
    import cygnss_cython
    CYTHON_AVAILABLE = True
    logger.info("Cython加速模块已加载")
except ImportError:
    CYTHON_AVAILABLE = False
    logger.warning("Cython加速模块未找到，使用纯Python实现")


class MemoryPool:
    """内存池管理器 - 智能内存管理"""
    
    def __init__(self, max_size_gb: float = 2.0):
        """
        初始化内存池
        
        Args:
            max_size_gb: 最大内存使用量（GB）
        """
        self.max_size_bytes = max_size_gb * 1024 ** 3
        self.pool = {}
        self.access_times = {}
        self.total_allocated = 0
        self.hit_count = 0
        self.miss_count = 0
        self.logger = logging.getLogger(__name__)
    
    def allocate(self, key: str, size_bytes: int, data: np.ndarray = None) -> np.ndarray:
        """
        分配内存
        
        Args:
            key: 数据键
            size_bytes: 大小（字节）
            data: 可选的数据
            
        Returns:
            分配的数组
        """
        # 检查是否已存在
        if key in self.pool:
            self.hit_count += 1
            self.access_times[key] = time.time()
            return self.pool[key]
        
        self.miss_count += 1
        
        # 检查内存限制
        if self.total_allocated + size_bytes > self.max_size_bytes:
            self._evict_oldest()
        
        # 分配内存
        if data is not None:
            arr = data.copy()
        else:
            arr = np.empty(size_bytes, dtype=np.float64)
        
        self.pool[key] = arr
        self.access_times[key] = time.time()
        self.total_allocated += size_bytes
        
        self.logger.debug(f"内存池分配: {key}, 大小: {size_bytes / 1024**2:.2f}MB")
        
        return arr
    
    def get(self, key: str) -> Optional[np.ndarray]:
        """获取缓存的数据"""
        if key in self.pool:
            self.hit_count += 1
            self.access_times[key] = time.time()
            return self.pool[key]
        self.miss_count += 1
        return None
    
    def _evict_oldest(self):
        """驱逐最久未使用的数据"""
        if not self.pool:
            return
        
        # 找到最久未使用的键
        oldest_key = min(self.access_times.items(), key=lambda x: x[1])[0]
        oldest_size = self.pool[oldest_key].nbytes
        
        # 释放内存
        del self.pool[oldest_key]
        del self.access_times[oldest_key]
        self.total_allocated -= oldest_size
        
        self.logger.info(f"内存池驱逐: {oldest_key}, 释放: {oldest_size / 1024**2:.2f}MB")
        
        # 强制垃圾回收
        gc.collect()
    
    def clear(self):
        """清空内存池"""
        self.pool.clear()
        self.access_times.clear()
        self.total_allocated = 0
        gc.collect()
    
    def get_stats(self) -> Dict:
        """获取内存池统计"""
        hit_rate = self.hit_count / (self.hit_count + self.miss_count) if (self.hit_count + self.miss_count) > 0 else 0
        return {
            'allocated_mb': self.total_allocated / 1024 ** 2,
            'max_size_mb': self.max_size_bytes / 1024 ** 2,
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': hit_rate,
            'pool_size': len(self.pool)
        }


class CygnssProcessor:
    """CYGNSS数据处理器（高性能版本）"""
    
    def __init__(self, config: Dict = None):
        """
        初始化处理器
        
        Args:
            config: 配置字典
        """
        self.config = config or self._default_config()
        self.cache = {}
        self.memory_pool = MemoryPool(max_size_gb=1.0)  # 1GB内存池
        self.stats = {
            'files_processed': 0,
            'records_processed': 0,
            'errors': 0,
            'processing_time': 0
        }
    
    @staticmethod
    def _default_config() -> Dict:
        """默认配置"""
        return {
            'data_dirs': {
                'cygnss': './data/cygnss/',
                'era5': './data/era5/',
                'output': './data/output/'
            },
            'processing': {
                'max_workers': 4,
                'chunk_size': 10000,
                'use_cython': True,
                'use_multiprocessing': False,
                'memory_limit_gb': 4
            },
            'quality_control': {
                'rcg_min': 3.0,
                'max_records_per_file': 100000
            }
        }
    
    def load_cygnss_file(self, filepath: str, variables: Tuple = None) -> Dict:
        """
        加载CYGNSS文件（异步优化版本）
        
        Args:
            filepath: 文件路径
            variables: 要读取的变量列表
            
        Returns:
            包含变量数据的字典
        """
        start_time = time.time()
        
        if variables is None:
            variables = (
                'spacecraft_num', 'ddm_timestamp_utc', 'sp_lat', 'sp_lon',
                'brcs', 'sp_inc_angle', 'ddm_nbrcs', 'ddm_les',
                'nst_att_status', 'sp_rx_gain', 'rx_to_sp_range',
                'tx_to_sp_range', 'quality_flags'
            )
        
        try:
            from netCDF4 import Dataset
            
            # 检查内存池中是否已有缓存
            cache_key = f"cygnss_{os.path.basename(filepath)}"
            cached_data = self.memory_pool.get(cache_key)
            if cached_data is not None:
                logger.debug(f"从内存池加载缓存数据: {os.path.basename(filepath)}")
                return cached_data
            
            with Dataset(filepath, 'r') as nc_file:
                data = {}
                
                # 批量读取变量（减少I/O操作）
                for var in variables:
                    if var in nc_file.variables:
                        var_obj = nc_file.variables[var]
                        # 使用内存映射读取大数组
                        data[var] = {
                            'data': var_obj[:],
                            'fill_value': var_obj._FillValue if hasattr(var_obj, '_FillValue') else None,
                            'attributes': dict(var_obj.__dict__)
                        }
                
                # 读取全局属性
                data['_global_attrs'] = dict(nc_file.__dict__)
                
            # 将数据缓存到内存池
            data_size = sum(v.get('data', np.array([])).nbytes for v in data.values() if isinstance(v, dict) and 'data' in v)
            if data_size > 0:
                self.memory_pool.allocate(cache_key, data_size, data)
            
            load_time = time.time() - start_time
            logger.info(f"加载文件 {os.path.basename(filepath)} 耗时: {load_time:.2f}s")
            
            return data
            
        except Exception as e:
            logger.error(f"加载CYGNSS文件失败: {filepath} - {e}")
            raise
    
    async def load_cygnss_file_async(self, filepath: str, variables: Tuple = None) -> Dict:
        """
        异步加载CYGNSS文件
        
        Args:
            filepath: 文件路径
            variables: 要读取的变量列表
            
        Returns:
            包含变量数据的字典
        """
        start_time = time.time()
        
        if variables is None:
            variables = (
                'spacecraft_num', 'ddm_timestamp_utc', 'sp_lat', 'sp_lon',
                'brcs', 'sp_inc_angle', 'ddm_nbrcs', 'ddm_les',
                'nst_att_status', 'sp_rx_gain', 'rx_to_sp_range',
                'tx_to_sp_range', 'quality_flags'
            )
        
        try:
            from netCDF4 import Dataset
            
            # 检查内存池中是否已有缓存
            cache_key = f"cygnss_{os.path.basename(filepath)}"
            cached_data = self.memory_pool.get(cache_key)
            if cached_data is not None:
                logger.debug(f"从内存池加载缓存数据: {os.path.basename(filepath)}")
                return cached_data
            
            # 异步加载数据
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(None, self._load_cygnss_file_sync, filepath, variables)
            
            # 将数据缓存到内存池
            data_size = sum(v.get('data', np.array([])).nbytes for v in data.values() if isinstance(v, dict) and 'data' in v)
            if data_size > 0:
                self.memory_pool.allocate(cache_key, data_size, data)
            
            load_time = time.time() - start_time
            logger.info(f"异步加载文件 {os.path.basename(filepath)} 耗时: {load_time:.2f}s")
            
            return data
            
        except Exception as e:
            logger.error(f"异步加载CYGNSS文件失败: {filepath} - {e}")
            raise
    
    def _load_cygnss_file_sync(self, filepath: str, variables: Tuple) -> Dict:
        """同步加载CYGNSS文件（内部方法）"""
        from netCDF4 import Dataset
        
        with Dataset(filepath, 'r') as nc_file:
            data = {}
            
            for var in variables:
                if var in nc_file.variables:
                    var_obj = nc_file.variables[var]
                    data[var] = {
                        'data': var_obj[:],
                        'fill_value': var_obj._FillValue if hasattr(var_obj, '_FillValue') else None,
                        'attributes': dict(var_obj.__dict__)
                    }
            
            data['_global_attrs'] = dict(nc_file.__dict__)
            
        return data
    
    def load_era5_file(self, filepath: str, variables: Tuple = None) -> Dict:
        """
        加载ERA5文件（优化版本）
        
        Args:
            filepath: 文件路径
            variables: 要读取的变量列表
            
        Returns:
            包含变量数据的字典
        """
        if variables is None:
            variables = ('longitude', 'latitude', 'time', 'u10', 'v10', 'shts')
        
        try:
            from netCDF4 import Dataset
            
            with Dataset(filepath, 'r') as nc_file:
                data = {}
                
                for var in variables:
                    if var in nc_file.variables:
                        var_obj = nc_file.variables[var]
                        data[var] = {
                            'data': var_obj[:],
                            'fill_value': var_obj._FillValue if hasattr(var_obj, '_FillValue') else None,
                            'attributes': dict(var_obj.__dict__)
                        }
                
                data['_global_attrs'] = dict(nc_file.__dict__)
                
            return data
            
        except Exception as e:
            logger.error(f"加载ERA5文件失败: {filepath} - {e}")
            raise
    
    @lru_cache(maxsize=128)
    def get_era5_data_for_date(self, date_str: str, era5_dir: str) -> Tuple:
        """
        获取指定日期的ERA5数据（带缓存）
        
        Args:
            date_str: 日期字符串 (YYYYMMDD)
            era5_dir: ERA5数据目录
            
        Returns:
            (u10v10_data, shts_data)
        """
        # 查找ERA5文件
        u10v10_pattern = os.path.join(era5_dir, f'era5_reanalysis_u10_v10_{date_str}*.nc')
        shts_pattern = os.path.join(era5_dir, f'era5_reanalysis_shts_{date_str}*.nc')
        
        u10v10_files = glob.glob(u10v10_pattern)
        shts_files = glob.glob(shts_pattern)
        
        if not u10v10_files or not shts_files:
            logger.warning(f"未找到ERA5数据文件: {date_str}")
            return None, None
        
        # 加载数据
        u10v10_data = self.load_era5_file(u10v10_files[0])
        shts_data = self.load_era5_file(shts_files[0])
        
        return u10v10_data, shts_data
    
    def calculate_rcg(self, sp_rx_gain: np.ndarray, rx_to_sp_range: np.ndarray, 
                     tx_to_sp_range: np.ndarray) -> np.ndarray:
        """
        计算距离校正增益(RCG) - 向量化版本
        
        Args:
            sp_rx_gain: 接收机增益
            rx_to_sp_range: 接收机到镜像点距离
            tx_to_sp_range: 发射机到镜像点距离
            
        Returns:
            RCG值
        """
        # 确保数据类型正确
        sp_rx_gain = sp_rx_gain.astype(np.float64)
        rx_to_sp_range = rx_to_sp_range.astype(np.float64)
        tx_to_sp_range = tx_to_sp_range.astype(np.float64)
        
        # 向量化计算
        rcg = sp_rx_gain * 1e27 / (rx_to_sp_range ** 2) / (tx_to_sp_range ** 2)
        
        return rcg
    
    def spatiotemporal_matching_vectorized(self, sp_sod: np.ndarray, sp_lat: np.ndarray, 
                                          sp_lon: np.ndarray, u10v10_data: Dict, 
                                          shts_data: Dict) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        CYGNSS时空匹配 - KD树优化版本
        
        Args:
            sp_sod: 镜像点秒数
            sp_lat: 镜像点纬度
            sp_lon: 镜像点经度
            u10v10_data: ERA5 u10/v10数据
            shts_data: ERA5 shts数据
            
        Returns:
            (u10, v10, shts) 匹配结果
        """
        start_time = time.time()
        
        # 提取ERA5数据
        u10_lon = u10v10_data['longitude']['data']
        u10_lat = u10v10_data['latitude']['data']
        u10_time = u10v10_data['time']['data']
        u10 = u10v10_data['u10']['data']
        v10 = u10v10_data['v10']['data']
        u10_fill = u10v10_data['u10']['fill_value']
        
        shts_lon = shts_data['longitude']['data']
        shts_lat = shts_data['latitude']['data']
        shts_time = shts_data['time']['data']
        shts = shts_data['shts']['data']
        shts_fill = shts_data['shts']['fill_value']
        
        # 转换时间
        t_hour_u10 = u10_time - u10_time[0]
        t_sod_u10 = t_hour_u10 * 3600
        
        t_hour_shts = shts_time - shts_time[0]
        t_sod_shts = t_hour_shts * 3600
        
        # 初始化结果数组
        n_points = len(sp_sod)
        sp_u10 = np.full(n_points, np.nan, dtype=np.float64)
        sp_v10 = np.full(n_points, np.nan, dtype=np.float64)
        sp_shts = np.full(n_points, np.nan, dtype=np.float64)
        
        # 构建KD树进行快速空间搜索（优化版本）
        # 创建ERA5网格点的坐标数组
        u10_grid_points = np.column_stack([
            np.repeat(u10_lat, len(u10_lon)),
            np.tile(u10_lon, len(u10_lat))
        ])
        
        shts_grid_points = np.column_stack([
            np.repeat(shts_lat, len(shts_lon)),
            np.tile(shts_lon, len(shts_lat))
        ])
        
        # 构建KD树
        u10_kdtree = cKDTree(u10_grid_points)
        shts_kdtree = cKDTree(shts_grid_points)
        
        # 批量查询最近邻（向量化）
        sp_points = np.column_stack([sp_lat, sp_lon])
        
        # 查询u10/v10的最近邻
        u10_dist, u10_idx = u10_kdtree.query(sp_points, k=1)
        
        # 查询shts的最近邻
        shts_dist, shts_idx = shts_kdtree.query(sp_points, k=1)
        
        # 将一维索引转换为二维索引
        u10_lat_idx = u10_idx // len(u10_lon)
        u10_lon_idx = u10_idx % len(u10_lon)
        
        shts_lat_idx = shts_idx // len(shts_lon)
        shts_lon_idx = shts_idx % len(shts_lon)
        
        # 时间匹配（向量化）
        # 查找每个点的最近时间索引
        u10_time_idx = np.searchsorted(t_sod_u10, sp_sod, side='left')
        # 处理边界情况
        u10_time_idx = np.clip(u10_time_idx, 0, len(t_sod_u10) - 1)
        
        shts_time_idx = np.searchsorted(t_sod_shts, sp_sod, side='left')
        shts_time_idx = np.clip(shts_time_idx, 0, len(t_sod_shts) - 1)
        
        # 批量提取数据（向量化）
        u10_vals = u10[u10_time_idx, u10_lat_idx, u10_lon_idx]
        v10_vals = v10[u10_time_idx, u10_lat_idx, u10_lon_idx]
        shts_vals = shts[shts_time_idx, shts_lat_idx, shts_lon_idx]
        
        # 应用填充值过滤
        valid_mask_u10 = (u10_vals != u10_fill) & (~np.isnan(u10_vals))
        valid_mask_v10 = (v10_vals != u10_fill) & (~np.isnan(v10_vals))
        valid_mask_shts = (shts_vals != shts_fill) & (~np.isnan(shts_vals))
        
        sp_u10[valid_mask_u10] = u10_vals[valid_mask_u10]
        sp_v10[valid_mask_v10] = v10_vals[valid_mask_v10]
        sp_shts[valid_mask_shts] = shts_vals[valid_mask_shts]
        
        match_time = time.time() - start_time
        logger.debug(f"时空匹配完成，处理了 {n_points} 个点，耗时: {match_time:.3f}s")
        
        return sp_u10, sp_v10, sp_shts
    
    def quality_control_vectorized(self, data: Dict) -> pd.DataFrame:
        """
        CYGNSS数据质量控制 - 向量化版本
        
        Args:
            data: CYGNSS数据字典
            
        Returns:
            质量控制后的DataFrame
        """
        start_time = time.time()
        
        # 提取数据
        t_utc_mjd = data['_global_attrs'].get('time_coverage_start', 0)
        t_utc_sod = data['ddm_timestamp_utc']['data'][0]
        
        sp_lat = data['sp_lat']['data'][0]
        sp_lon = data['sp_lon']['data'][0]
        sp_inc_angle = data['sp_inc_angle']['data'][0]
        ddm_nbrcs = data['ddm_nbrcs']['data'][0]
        ddm_les = data['ddm_les']['data'][0]
        
        sp_rx_gain = data['sp_rx_gain']['data'][0]
        rx_to_sp_range = data['rx_to_sp_range']['data'][0]
        tx_to_sp_range = data['tx_to_sp_range']['data'][0]
        
        quality_flags = data['quality_flags']['data'][0]
        nst_att_status = data['nst_att_status']['data'][0]
        
        # 计算RCG
        rcg = self.calculate_rcg(sp_rx_gain, rx_to_sp_range, tx_to_sp_range)
        
        # 获取ERA5数据
        era5_u10v10, era5_shts = self.get_era5_data_for_date(
            f"{int(t_utc_mjd):08d}", 
            self.config['data_dirs']['era5']
        )
        
        if era5_u10v10 is None or era5_shts is None:
            logger.warning("ERA5数据不可用，跳过质量控制")
            return pd.DataFrame()
        
        # 创建质量控制掩码（向量化）
        epochs = len(t_utc_sod)
        n_channels = 4
        
        # 展平数据以便处理
        t_utc_sod_flat = np.repeat(t_utc_sod, n_channels)
        sp_lat_flat = sp_lat.reshape(-1)
        sp_lon_flat = sp_lon.reshape(-1)
        sp_inc_angle_flat = sp_inc_angle.reshape(-1)
        ddm_nbrcs_flat = ddm_nbrcs.reshape(-1)
        ddm_les_flat = ddm_les.reshape(-1)
        rcg_flat = rcg.reshape(-1)
        nst_att_status_flat = nst_att_status.reshape(-1)
        quality_flags_flat = quality_flags.reshape(-1)
        
        # 质量控制条件（向量化）
        valid_mask = (
            (nst_att_status_flat == 0) &
            (quality_flags_flat == 0) &
            (rcg_flat >= self.config['quality_control']['rcg_min']) &
            (~np.isnan(sp_lat_flat)) &
            (~np.isnan(sp_lon_flat)) &
            (~np.isnan(sp_inc_angle_flat)) &
            (~np.isnan(ddm_nbrcs_flat)) &
            (~np.isnan(ddm_les_flat))
        )
        
        # 应用掩码
        valid_indices = np.where(valid_mask)[0]
        
        if len(valid_indices) == 0:
            logger.warning("没有有效的数据点通过质量控制")
            return pd.DataFrame()
        
        # 提取有效数据
        valid_t_utc_sod = t_utc_sod_flat[valid_indices]
        valid_sp_lat = sp_lat_flat[valid_indices]
        valid_sp_lon = sp_lon_flat[valid_indices]
        valid_sp_inc_angle = sp_inc_angle_flat[valid_indices]
        valid_ddm_les = ddm_les_flat[valid_indices]
        valid_ddm_nbrcs = ddm_nbrcs_flat[valid_indices]
        
        # 时空匹配（批量处理）
        sp_u10, sp_v10, sp_shts = self.spatiotemporal_matching_vectorized(
            valid_t_utc_sod, valid_sp_lat, valid_sp_lon,
            era5_u10v10, era5_shts
        )
        
        # 过滤掉匹配失败的数据
        match_mask = ~(np.isnan(sp_u10) | np.isnan(sp_v10) | np.isnan(sp_shts))
        
        # 创建DataFrame
        df = pd.DataFrame({
            't_utc_mjd': np.full(np.sum(match_mask), t_utc_mjd),
            't_utc_sod': valid_t_utc_sod[match_mask],
            'sp_lat': valid_sp_lat[match_mask],
            'sp_lon': valid_sp_lon[match_mask],
            'sp_inc_angle': valid_sp_inc_angle[match_mask],
            'ddm_les': valid_ddm_les[match_mask],
            'ddm_nbrcs': valid_ddm_nbrcs[match_mask],
            'u10': sp_u10[match_mask],
            'v10': sp_v10[match_mask],
            'shts': sp_shts[match_mask]
        })
        
        process_time = time.time() - start_time
        logger.info(f"质量控制完成，处理了 {len(df)} 条记录，耗时: {process_time:.2f}s")
        
        return df
    
    def process_file(self, filepath: str) -> Tuple[str, pd.DataFrame]:
        """
        处理单个CYGNSS文件
        
        Args:
            filepath: 文件路径
            
        Returns:
            (输出文件路径, DataFrame)
        """
        try:
            # 加载数据
            data = self.load_cygnss_file(filepath)
            
            # 质量控制
            df = self.quality_control_vectorized(data)
            
            if df.empty:
                return None, df
            
            # 获取航天器编号
            spacecraft_num = data['spacecraft_num']['data'][0]
            sc_str = f"cygnss{spacecraft_num:02d}"
            
            # 获取日期
            t_utc_mjd = data['_global_attrs'].get('time_coverage_start', 0)
            
            # 生成输出文件名
            output_filename = f"{sc_str}_{int(t_utc_mjd):05d}.csv"
            output_path = os.path.join(self.config['data_dirs']['output'], output_filename)
            
            # 保存CSV
            df.to_csv(output_path, index=False)
            
            # 更新统计
            self.stats['files_processed'] += 1
            self.stats['records_processed'] += len(df)
            
            logger.info(f"文件处理完成: {os.path.basename(filepath)} -> {output_filename}")
            
            return output_path, df
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"处理文件失败 {filepath}: {e}")
            return None, pd.DataFrame()
    
    def process_files_parallel(self, filepaths: List[str]) -> List[Tuple[str, pd.DataFrame]]:
        """
        并行处理多个文件
        
        Args:
            filepaths: 文件路径列表
            
        Returns:
            处理结果列表
        """
        start_time = time.time()
        
        max_workers = self.config['processing']['max_workers']
        use_multiprocessing = self.config['processing']['use_multiprocessing']
        
        logger.info(f"开始并行处理 {len(filepaths)} 个文件，使用 {max_workers} 个worker")
        
        if use_multiprocessing and CYTHON_AVAILABLE:
            # 使用多进程（适合CPU密集型任务）
            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                results = list(executor.map(self.process_file, filepaths))
        else:
            # 使用多线程（适合I/O密集型任务）
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                results = list(executor.map(self.process_file, filepaths))
        
        total_time = time.time() - start_time
        self.stats['processing_time'] = total_time
        
        logger.info(f"并行处理完成，总耗时: {total_time:.2f}s")
        logger.info(f"统计: {self.stats}")
        
        return results
    
    def get_statistics(self) -> Dict:
        """获取处理统计信息"""
        return self.stats.copy()
    
    def reset_statistics(self):
        """重置统计信息"""
        self.stats = {
            'files_processed': 0,
            'records_processed': 0,
            'errors': 0,
            'processing_time': 0
        }


class CygnssVisualizer:
    """CYGNSS数据可视化器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'visualization': {
                'dpi': 300,
                'fig_size': [12, 9],
                'font_family': 'SimHei'
            }
        }
    
    def plot_sp_distribution(self, df: pd.DataFrame, output_path: str, 
                           spacecraft_num: int = None):
        """
        绘制镜像点分布图
        
        Args:
            df: 数据DataFrame
            output_path: 输出路径
            spacecraft_num: 航天器编号
        """
        try:
            import matplotlib.pyplot as plt
            from mpl_toolkits.basemap import Basemap
            
            # 设置中文字体
            plt.rcParams['font.sans-serif'] = [self.config['visualization']['font_family'], 'Arial Unicode MS', 'SimHei']
            plt.rcParams['axes.unicode_minus'] = False
            
            fig_size = self.config['visualization']['fig_size']
            dpi = self.config['visualization']['dpi']
            
            fig = plt.figure(figsize=fig_size)
            ax = fig.add_axes([0.1, 0.1, 0.8, 0.8])
            
            # 创建Basemap
            map = Basemap(projection='cyl', 
                         llcrnrlat=-60, urcrnrlat=60,
                         llcrnrlon=-180, urcrnrlon=180,
                         resolution='i', area_thresh=5000.0)
            
            map.drawcoastlines(color='k', linewidth=0.1)
            map.drawcountries(color='k', linewidth=0.05)
            map.fillcontinents(color='white', lake_color='lightskyblue')
            map.drawmapboundary(fill_color='skyblue')
            
            # 绘制散点
            map.scatter(df['sp_lon'], df['sp_lat'], 
                       marker='o', s=2, color='none',
                       linewidth=0.1, edgecolors='r', alpha=0.05)
            
            # 绘制经纬度网格
            map.drawmeridians(np.arange(0, 360, 60), labels=[1, 0, 0, 1], fontsize=11)
            map.drawparallels(np.arange(-90, 90.001, 30), labels=[1, 0, 0, 1], fontsize=11)
            
            # 标题
            if spacecraft_num is not None:
                title = f'镜像点分布 - cygnss{spacecraft_num:02d}'
            else:
                title = '镜像点分布'
            plt.title(title, fontsize=14)
            
            # 保存
            plt.savefig(output_path, dpi=dpi, bbox_inches='tight')
            plt.close('all')
            
            logger.info(f"镜像点分布图已保存: {output_path}")
            
        except Exception as e:
            logger.error(f"绘制镜像点分布图失败: {e}")
            raise
    
    def plot_ddm_brcs(self, brcs_data: np.ndarray, output_path: str):
        """
        绘制DDM BRCS图
        
        Args:
            brcs_data: BRCS数据
            output_path: 输出路径
        """
        try:
            import matplotlib.pyplot as plt
            
            # 设置中文字体
            plt.rcParams['font.sans-serif'] = [self.config['visualization']['font_family'], 'Arial Unicode MS', 'SimHei']
            plt.rcParams['axes.unicode_minus'] = False
            
            fig, ax = plt.subplots(figsize=(6, 7))
            
            # 绘制图像
            im = ax.imshow(brcs_data, cmap='jet', origin='upper', aspect='auto')
            
            # 添加颜色条
            cbar = plt.colorbar(im, ax=ax, label='BRCS')
            cbar.ax.tick_params(labelsize=10)
            
            # 设置标签
            ax.set_xlabel('Doppler (kHz)', fontsize=12)
            ax.set_ylabel('Delay (chips)', fontsize=12)
            ax.set_title('DDM BRCS', fontsize=14)
            
            # 保存
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            plt.close('all')
            
            logger.info(f"DDM BRCS图已保存: {output_path}")
            
        except Exception as e:
            logger.error(f"绘制DDM BRCS图失败: {e}")
            raise


def export_to_csv(results: List[Tuple[str, pd.DataFrame]], output_dir: str, 
                 merge: bool = False, custom_name: str = None) -> List[str]:
    """
    导出处理结果到CSV文件
    
    Args:
        results: 处理结果列表
        output_dir: 输出目录
        merge: 是否合并文件
        custom_name: 自定义文件名
        
    Returns:
        导出的文件路径列表
    """
    os.makedirs(output_dir, exist_ok=True)
    
    exported_files = []
    
    if merge:
        # 合并所有DataFrame
        all_dfs = [df for _, df in results if not df.empty]
        
        if all_dfs:
            merged_df = pd.concat(all_dfs, ignore_index=True)
            
            if custom_name:
                output_filename = f"{custom_name}.csv"
            else:
                output_filename = "merged_data.csv"
            
            output_path = os.path.join(output_dir, output_filename)
            merged_df.to_csv(output_path, index=False)
            exported_files.append(output_path)
            
            logger.info(f"已合并 {len(merged_df)} 条记录到: {output_path}")
    else:
        # 分别导出每个文件
        for filepath, df in results:
            if df.empty:
                continue
            
            if custom_name:
                base_name = os.path.splitext(os.path.basename(filepath))[0]
                output_filename = f"{custom_name}_{base_name}.csv"
            else:
                output_filename = os.path.basename(filepath)
            
            output_path = os.path.join(output_dir, output_filename)
            df.to_csv(output_path, index=False)
            exported_files.append(output_path)
            
            logger.info(f"已导出: {output_filename}")
    
    return exported_files


if __name__ == "__main__":
    # 测试代码
    print("CYGNSS Core Module - High Performance Version")
    print("=" * 50)
    
    # 创建处理器
    processor = CygnssProcessor()
    
    # 显示配置
    print("\n当前配置:")
    for key, value in processor.config.items():
        print(f"  {key}: {value}")
    
    print("\n模块已准备就绪！")
