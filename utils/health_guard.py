#!/usr/bin/env python3
"""
健康守护模块 - 大文件/长时间运行/定时服务保障

提供:
1. 大文件处理保护 (分块读取、内存限制)
2. 长时间运行保护 (超时控制、断点续传)
3. 定时服务守护 (看门狗、健康检查、自动恢复)
4. 故障恢复 (重试、降级、备份)
5. 健康监控 (指标、告警、自检)
"""

import os
import sys
import time
import json
import signal
import hashlib
import threading
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Callable
from functools import wraps
from contextlib import contextmanager

from .robust_utils import logger, safe_load_json, safe_save_json, KeyMemoryError


# ========== 配置常量 ==========

# 大文件阈值
LARGE_FILE_THRESHOLD_MB = 50  # 50MB
MAX_FILE_SIZE_MB = 500  # 最大 500MB
CHUNK_SIZE_KB = 1024  # 分块大小 1MB

# 超时控制
DEFAULT_TIMEOUT_SECONDS = 300  # 5 分钟
MAX_TIMEOUT_SECONDS = 3600  # 最长 1 小时

# 重试配置
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5
RETRY_BACKOFF = 2  # 指数退避

# 健康检查
HEALTH_CHECK_INTERVAL_SECONDS = 60  # 60 秒
HEALTH_CHECK_TIMEOUT_SECONDS = 10  # 10 秒
MAX_CONSECUTIVE_FAILURES = 3  # 连续失败 3 次触发恢复

# 资源限制
MAX_MEMORY_MB = 512  # 最大内存 512MB
MAX_CPU_PERCENT = 80  # 最大 CPU 80%
MAX_DISK_USAGE_PERCENT = 90  # 最大磁盘使用 90%


# ========== 大文件处理保护 ==========

class LargeFileHandler:
    """大文件处理器"""
    
    def __init__(self, file_path: str, chunk_size_kb: int = CHUNK_SIZE_KB):
        self.file_path = Path(file_path)
        self.chunk_size = chunk_size_kb * 1024
        self.file_size = self.file_path.stat().st_size if self.file_path.exists() else 0
        
        # 检查文件大小
        if self.file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
            raise KeyMemoryError(
                f"文件过大：{self.file_size / 1024 / 1024:.1f}MB > {MAX_FILE_SIZE_MB}MB",
                'FILE_TOO_LARGE'
            )
    
    def is_large_file(self) -> bool:
        """是否为大文件"""
        return self.file_size > LARGE_FILE_THRESHOLD_MB * 1024 * 1024
    
    def read_chunks(self, encoding: str = 'utf-8'):
        """分块读取文件 (生成器)"""
        if not self.file_path.exists():
            logger.warning(f"文件不存在：{self.file_path}")
            return
        
        logger.info(f"分块读取文件：{self.file_path} ({self.file_size / 1024 / 1024:.1f}MB)")
        
        try:
            with open(self.file_path, 'r', encoding=encoding) as f:
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    yield chunk
        except Exception as e:
            logger.error(f"读取文件失败：{self.file_path} - {str(e)}")
            raise
    
    def read_lines_chunked(self, encoding: str = 'utf-8'):
        """分块读取行 (适合大文件逐行处理)"""
        if not self.file_path.exists():
            return
        
        buffer = ""
        for chunk in self.read_chunks(encoding):
            buffer += chunk
            lines = buffer.split('\n')
            buffer = lines[-1]  # 最后一行可能不完整
            
            for line in lines[:-1]:
                yield line
        
        # 处理最后一行
        if buffer:
            yield buffer
    
    def get_file_hash(self) -> str:
        """计算文件哈希 (用于校验)"""
        hasher = hashlib.md5()
        for chunk in self.read_chunks():
            hasher.update(chunk.encode('utf-8'))
        return hasher.hexdigest()


# ========== 长时间运行保护 ==========

class TimeoutError(KeyMemoryError):
    """超时错误"""
    def __init__(self, operation: str, timeout: int):
        super().__init__(f"操作超时：{operation} ({timeout}s)", 'TIMEOUT')
        self.operation = operation
        self.timeout = timeout


class CheckpointManager:
    """断点续传管理器"""
    
    def __init__(self, checkpoint_file: str):
        self.checkpoint_file = Path(checkpoint_file)
        self.state = self._load_checkpoint()
    
    def _load_checkpoint(self) -> Dict:
        """加载断点"""
        if self.checkpoint_file.exists():
            try:
                data = safe_load_json(str(self.checkpoint_file))
                logger.info(f"加载断点：{self.checkpoint_file}")
                return data
            except:
                logger.warning(f"断点文件损坏：{self.checkpoint_file}")
                return {'completed': [], 'progress': 0}
        return {'completed': [], 'progress': 0}
    
    def save_checkpoint(self, item_id: str, progress: float):
        """保存断点"""
        if item_id not in self.state['completed']:
            self.state['completed'].append(item_id)
            self.state['progress'] = progress
            
            # 原子写入
            temp_file = self.checkpoint_file.with_suffix('.tmp')
            safe_save_json(str(temp_file), self.state)
            temp_file.rename(self.checkpoint_file)
            
            logger.debug(f"保存断点：{item_id} (进度：{progress:.1f}%)")
    
    def is_completed(self, item_id: str) -> bool:
        """检查是否已完成"""
        return item_id in self.state['completed']
    
    def get_progress(self) -> float:
        """获取进度"""
        return self.state.get('progress', 0)
    
    def clear_checkpoint(self):
        """清除断点"""
        if self.checkpoint_file.exists():
            self.checkpoint_file.unlink()
            logger.info(f"清除断点：{self.checkpoint_file}")


@contextmanager
def timeout_guard(operation: str, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS):
    """
    超时保护上下文管理器
    
    Usage:
        with timeout_guard("处理记忆文件", timeout_seconds=60):
            process_memory_file()
    """
    if timeout_seconds > MAX_TIMEOUT_SECONDS:
        logger.warning(f"超时时间过长：{timeout_seconds}s，限制为{MAX_TIMEOUT_SECONDS}s")
        timeout_seconds = MAX_TIMEOUT_SECONDS
    
    def timeout_handler(signum, frame):
        raise TimeoutError(operation, timeout_seconds)
    
    # 设置信号处理器
    old_handler = signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout_seconds)
    
    try:
        logger.debug(f"开始操作：{operation} (超时：{timeout_seconds}s)")
        yield
    finally:
        signal.alarm(0)  # 取消闹钟
        signal.signal(signal.SIGALRM, old_handler)


def with_retry(max_retries: int = MAX_RETRIES, 
               delay: float = RETRY_DELAY_SECONDS,
               backoff: float = RETRY_BACKOFF):
    """
    重试装饰器
    
    Usage:
        @with_retry(max_retries=3, delay=5)
        def process_file():
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    logger.debug(f"执行 {func.__name__} (尝试 {attempt+1}/{max_retries+1})")
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logger.warning(f"{func.__name__} 失败 (尝试 {attempt+1}/{max_retries+1}): {str(e)}")
                    
                    if attempt < max_retries:
                        logger.info(f"{current_delay}秒后重试...")
                        time.sleep(current_delay)
                        current_delay *= backoff  # 指数退避
            
            logger.error(f"{func.__name__} 最终失败：{str(last_exception)}")
            raise last_exception
        return wrapper
    return decorator


# ========== 定时服务守护 ==========

class HealthStatus:
    """健康状态"""
    HEALTHY = 'healthy'
    WARNING = 'warning'
    UNHEALTHY = 'unhealthy'
    CRITICAL = 'critical'


class ServiceGuard:
    """服务守护者 - 看门狗"""
    
    def __init__(self, service_name: str, 
                 check_interval: int = HEALTH_CHECK_INTERVAL_SECONDS):
        self.service_name = service_name
        self.check_interval = check_interval
        self.consecutive_failures = 0
        self.last_check_time = None
        self.last_check_status = HealthStatus.HEALTHY
        self.is_running = False
        self.check_thread = None
    
    def start(self, check_func: Callable):
        """启动健康检查"""
        self.is_running = True
        self.check_thread = threading.Thread(
            target=self._check_loop,
            args=(check_func,),
            daemon=True
        )
        self.check_thread.start()
        logger.info(f"启动服务守护：{self.service_name}")
    
    def stop(self):
        """停止健康检查"""
        self.is_running = False
        if self.check_thread:
            self.check_thread.join(timeout=5)
        logger.info(f"停止服务守护：{self.service_name}")
    
    def _check_loop(self, check_func: Callable):
        """健康检查循环"""
        while self.is_running:
            try:
                status = check_func()
                self._update_status(status)
            except Exception as e:
                logger.error(f"健康检查失败：{self.service_name} - {str(e)}")
                self._update_status(HealthStatus.UNHEALTHY)
            
            time.sleep(self.check_interval)
    
    def _update_status(self, status: HealthStatus):
        """更新状态"""
        self.last_check_time = datetime.now()
        
        if status == HealthStatus.HEALTHY:
            self.consecutive_failures = 0
            if self.last_check_status != HealthStatus.HEALTHY:
                logger.info(f"服务恢复：{self.service_name}")
        else:
            self.consecutive_failures += 1
            logger.warning(f"服务异常：{self.service_name} ({self.consecutive_failures}次)")
            
            # 连续失败触发恢复
            if self.consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logger.error(f"服务故障：{self.service_name}，触发自动恢复")
                self._auto_recovery()
        
        self.last_check_status = status
    
    def _auto_recovery(self):
        """自动恢复"""
        try:
            # 这里可以实现具体的恢复逻辑
            logger.info(f"执行自动恢复：{self.service_name}")
            # 示例：重启进程、清理缓存等
        except Exception as e:
            logger.error(f"自动恢复失败：{self.service_name} - {str(e)}")
    
    def get_status(self) -> Dict:
        """获取状态"""
        return {
            'service': self.service_name,
            'status': self.last_check_status,
            'consecutive_failures': self.consecutive_failures,
            'last_check': self.last_check_time.isoformat() if self.last_check_time else None,
            'is_running': self.is_running
        }


# ========== 资源监控 ==========

class ResourceMonitor:
    """资源监控器"""
    
    @staticmethod
    def get_memory_usage() -> Dict:
        """获取内存使用情况"""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            memory_info = process.memory_info()
            
            return {
                'rss_mb': memory_info.rss / 1024 / 1024,
                'vms_mb': memory_info.vms / 1024 / 1024,
                'percent': process.memory_percent(),
                'exceeded': memory_info.rss / 1024 / 1024 > MAX_MEMORY_MB
            }
        except ImportError:
            logger.warning("psutil 未安装，使用简化监控")
            return {'rss_mb': 0, 'vms_mb': 0, 'percent': 0, 'exceeded': False}
    
    @staticmethod
    def get_cpu_usage() -> Dict:
        """获取 CPU 使用情况"""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            cpu_percent = process.cpu_percent(interval=0.1)
            
            return {
                'percent': cpu_percent,
                'exceeded': cpu_percent > MAX_CPU_PERCENT
            }
        except ImportError:
            return {'percent': 0, 'exceeded': False}
    
    @staticmethod
    def get_disk_usage(path: str = '/') -> Dict:
        """获取磁盘使用情况"""
        try:
            import psutil
            disk = psutil.disk_usage(path)
            
            return {
                'total_gb': disk.total / 1024 / 1024 / 1024,
                'used_gb': disk.used / 1024 / 1024 / 1024,
                'free_gb': disk.free / 1024 / 1024 / 1024,
                'percent': disk.percent,
                'exceeded': disk.percent > MAX_DISK_USAGE_PERCENT
            }
        except Exception as e:
            logger.error(f"获取磁盘使用失败：{str(e)}")
            return {'total_gb': 0, 'used_gb': 0, 'free_gb': 0, 'percent': 0, 'exceeded': False}
    
    @staticmethod
    def check_all_resources() -> Dict:
        """检查所有资源"""
        memory = ResourceMonitor.get_memory_usage()
        cpu = ResourceMonitor.get_cpu_usage()
        disk = ResourceMonitor.get_disk_usage()
        
        return {
            'memory': memory,
            'cpu': cpu,
            'disk': disk,
            'healthy': not (memory['exceeded'] or cpu['exceeded'] or disk['exceeded'])
        }


# ========== 健康日志 ==========

class HealthLogger:
    """健康日志记录器"""
    
    def __init__(self, log_file: str = 'health.log'):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log_event(self, event_type: str, details: Dict):
        """记录事件"""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'details': details
        }
        
        # 追加写入
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
    
    def log_start(self, operation: str):
        """记录开始"""
        self.log_event('START', {'operation': operation})
    
    def log_complete(self, operation: str, duration: float, items_processed: int = 0):
        """记录完成"""
        self.log_event('COMPLETE', {
            'operation': operation,
            'duration_seconds': duration,
            'items_processed': items_processed
        })
    
    def log_error(self, operation: str, error: str):
        """记录错误"""
        self.log_event('ERROR', {
            'operation': operation,
            'error': error
        })
    
    def log_checkpoint(self, operation: str, progress: float):
        """记录断点"""
        self.log_event('CHECKPOINT', {
            'operation': operation,
            'progress': progress
        })
    
    def log_recovery(self, operation: str, reason: str):
        """记录恢复"""
        self.log_event('RECOVERY', {
            'operation': operation,
            'reason': reason
        })
    
    def get_recent_events(self, limit: int = 100) -> List[Dict]:
        """获取最近事件"""
        if not self.log_file.exists():
            return []
        
        events = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    events.append(json.loads(line))
                except:
                    pass
        
        return events[-limit:]


# ========== 全局健康守护 ==========

_global_guard = None
_health_logger = HealthLogger()

def init_health_guard(service_name: str = 'key-memory-extractor'):
    """初始化全局健康守护"""
    global _global_guard
    
    if _global_guard is None:
        _global_guard = ServiceGuard(service_name)
        logger.info(f"初始化健康守护：{service_name}")
    
    return _global_guard


def get_health_guard() -> Optional[ServiceGuard]:
    """获取全局健康守护"""
    return _global_guard


def get_health_logger() -> HealthLogger:
    """获取健康日志记录器"""
    return _health_logger


# ========== 便捷函数 ==========

@contextmanager
def protected_operation(operation: str, 
                       timeout: int = DEFAULT_TIMEOUT_SECONDS,
                       max_retries: int = MAX_RETRIES,
                       checkpoint_file: Optional[str] = None):
    """
    受保护的操作上下文
    
    Usage:
        with protected_operation("处理大文件", timeout=300):
            process_large_file()
    """
    health_logger = get_health_logger()
    health_logger.log_start(operation)
    
    start_time = time.time()
    
    try:
        # 超时保护
        with timeout_guard(operation, timeout):
            # 资源检查
            resources = ResourceMonitor.check_all_resources()
            if not resources['healthy']:
                logger.warning(f"资源紧张：{resources}")
            
            yield
            
        # 记录完成
        duration = time.time() - start_time
        health_logger.log_complete(operation, duration)
        logger.info(f"操作完成：{operation} (耗时：{duration:.1f}s)")
        
    except TimeoutError as e:
        health_logger.log_error(operation, str(e))
        logger.error(f"操作超时：{operation}")
        raise
        
    except Exception as e:
        health_logger.log_error(operation, str(e))
        logger.error(f"操作失败：{operation} - {str(e)}")
        raise


def process_with_checkpoints(items: List,
                             process_func: Callable,
                             checkpoint_file: str,
                             progress_callback: Optional[Callable] = None):
    """
    带断点续传的处理
    
    Usage:
        process_with_checkpoints(
            files,
            process_file,
            checkpoint_file='checkpoint.json',
            progress_callback=lambda p: print(f"进度：{p:.1f}%")
        )
    """
    checkpoint_mgr = CheckpointManager(checkpoint_file)
    health_logger = get_health_logger()
    
    total = len(items)
    completed = 0
    
    logger.info(f"开始处理 {total} 项 (已完成 {len(checkpoint_mgr.state['completed'])} 项)")
    
    for i, item in enumerate(items):
        item_id = str(i) if not hasattr(item, 'id') else str(item.id)
        
        # 跳过已完成的
        if checkpoint_mgr.is_completed(item_id):
            logger.debug(f"跳过已完成项：{item_id}")
            completed += 1
            continue
        
        try:
            # 处理项
            process_func(item)
            
            # 保存断点
            progress = (i + 1) / total * 100
            checkpoint_mgr.save_checkpoint(item_id, progress)
            
            # 进度回调
            if progress_callback:
                progress_callback(progress)
            
            completed += 1
            
        except Exception as e:
            logger.error(f"处理项失败：{item_id} - {str(e)}")
            # 继续处理下一项
    
    # 清除断点 (全部完成)
    if completed == total:
        checkpoint_mgr.clear_checkpoint()
        logger.info(f"全部完成：{total} 项")
        health_logger.log_complete('batch_process', 0, total)
    
    return completed


# ========== 自动初始化 ==========

init_health_guard()
