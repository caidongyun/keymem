#!/usr/bin/env python3
"""
健壮工具函数 - 错误处理、日志、备份

提供:
1. 统一错误处理
2. 日志系统
3. 文件备份
4. 输入验证
"""

import os
import sys
import json
import logging
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, Callable
from functools import wraps


# ========== 日志系统 ==========

def setup_logger(name: str, log_file: Optional[str] = None, 
                 level: int = logging.INFO) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 记录器名称
        log_file: 日志文件路径 (None=仅控制台)
        level: 日志级别
    
    Returns:
        配置好的 Logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加 handler
    if logger.handlers:
        return logger
    
    # 日志格式
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台 handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件 handler (可选)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


# 全局日志记录器
logger = setup_logger('key-memory', 
                      log_file=str(Path.home() / '.openclaw' / 'workspace' / 'memory' / 'key-memory.log'))


# ========== 自定义异常 ==========

class KeyMemoryError(Exception):
    """基础异常类"""
    def __init__(self, message: str, code: str = 'UNKNOWN_ERROR'):
        self.message = message
        self.code = code
        self.timestamp = datetime.now().isoformat()
        super().__init__(self.message)
    
    def to_dict(self) -> Dict:
        return {
            'error': self.__class__.__name__,
            'code': self.code,
            'message': self.message,
            'timestamp': self.timestamp
        }


class FileNotFoundError(KeyMemoryError):
    """文件未找到"""
    def __init__(self, path: str):
        super().__init__(f"文件未找到：{path}", 'FILE_NOT_FOUND')
        self.path = path


class ConfigError(KeyMemoryError):
    """配置错误"""
    def __init__(self, message: str, config_key: Optional[str] = None):
        super().__init__(message, 'CONFIG_ERROR')
        self.config_key = config_key


class ValidationError(KeyMemoryError):
    """验证错误"""
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message, 'VALIDATION_ERROR')
        self.field = field


class BackupError(KeyMemoryError):
    """备份错误"""
    def __init__(self, message: str):
        super().__init__(message, 'BACKUP_ERROR')


# ========== 装饰器 ==========

def handle_errors(default_return: Any = None):
    """
    错误处理装饰器
    
    Usage:
        @handle_errors(default_return=[])
        def load_data():
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except KeyMemoryError as e:
                logger.error(f"{func.__name__} - {e.code}: {e.message}")
                return default_return
            except Exception as e:
                logger.exception(f"{func.__name__} - 未处理异常：{str(e)}")
                return default_return
        return wrapper
    return decorator


def validate_inputs(**validators):
    """
    输入验证装饰器
    
    Usage:
        @validate_inputs(date=lambda x: len(x) == 10)
        def process_date(date: str):
            ...
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 验证参数
            for param_name, validator in validators.items():
                if param_name in kwargs:
                    try:
                        if not validator(kwargs[param_name]):
                            raise ValidationError(
                                f"参数 '{param_name}' 验证失败",
                                field=param_name
                            )
                    except Exception as e:
                        raise ValidationError(
                            f"参数 '{param_name}' 验证失败：{str(e)}",
                            field=param_name
                        ) from e
            
            return func(*args, **kwargs)
        return wrapper
    return decorator


# ========== 文件操作 ==========

@handle_errors(default_return=None)
def safe_read_file(file_path: str, encoding: str = 'utf-8') -> Optional[str]:
    """
    安全读取文件
    
    Args:
        file_path: 文件路径
        encoding: 编码
    
    Returns:
        文件内容，失败返回 None
    """
    path = Path(file_path)
    
    if not path.exists():
        logger.warning(f"文件不存在：{file_path}")
        return None
    
    try:
        content = path.read_text(encoding=encoding)
        logger.debug(f"成功读取文件：{file_path} ({len(content)} 字符)")
        return content
    except Exception as e:
        logger.error(f"读取文件失败：{file_path} - {str(e)}")
        raise


@handle_errors(default_return=False)
def safe_write_file(file_path: str, content: str, 
                    encoding: str = 'utf-8', create_backup: bool = True) -> bool:
    """
    安全写入文件 (带备份)
    
    Args:
        file_path: 文件路径
        content: 文件内容
        encoding: 编码
        create_backup: 是否创建备份
    
    Returns:
        成功返回 True，失败返回 False
    """
    path = Path(file_path)
    
    # 创建备份
    if create_backup and path.exists():
        backup_path = create_backup_file(str(path))
        if backup_path:
            logger.info(f"已创建备份：{backup_path}")
    
    try:
        # 确保目录存在
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入文件
        path.write_text(content, encoding=encoding)
        logger.debug(f"成功写入文件：{file_path} ({len(content)} 字符)")
        return True
    except Exception as e:
        logger.error(f"写入文件失败：{file_path} - {str(e)}")
        raise


@handle_errors(default_return=None)
def create_backup_file(file_path: str, backup_dir: Optional[str] = None,
                       max_backups: int = 5) -> Optional[str]:
    """
    创建文件备份
    
    Args:
        file_path: 原文件路径
        backup_dir: 备份目录 (默认同目录)
        max_backups: 最大备份数
    
    Returns:
        备份文件路径，失败返回 None
    """
    path = Path(file_path)
    
    if not path.exists():
        logger.warning(f"文件不存在，跳过备份：{file_path}")
        return None
    
    # 备份目录
    if backup_dir:
        backup_path = Path(backup_dir) / f"{path.name}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    else:
        backup_path = path.parent / f"{path.name}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    try:
        shutil.copy2(path, backup_path)
        logger.debug(f"创建备份：{backup_path}")
        
        # 清理旧备份
        cleanup_old_backups(path.parent, path.name, max_backups)
        
        return str(backup_path)
    except Exception as e:
        logger.error(f"创建备份失败：{file_path} - {str(e)}")
        return None


@handle_errors()
def cleanup_old_backups(directory: str, filename: str, max_backups: int = 5):
    """
    清理旧备份文件
    
    Args:
        directory: 目录
        filename: 文件名
        max_backups: 保留的最大备份数
    """
    dir_path = Path(directory)
    
    # 查找所有备份
    backups = list(dir_path.glob(f"{filename}.backup.*"))
    backups.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    
    # 删除超出数量的备份
    for backup in backups[max_backups:]:
        try:
            backup.unlink()
            logger.debug(f"删除旧备份：{backup}")
        except Exception as e:
            logger.warning(f"删除备份失败：{backup} - {str(e)}")


# ========== JSON 操作 ==========

@handle_errors(default_return={})
def safe_load_json(file_path: str, encoding: str = 'utf-8') -> Dict:
    """
    安全加载 JSON 文件
    
    Args:
        file_path: 文件路径
        encoding: 编码
    
    Returns:
        JSON 数据，失败返回空字典
    """
    content = safe_read_file(file_path, encoding)
    
    if not content:
        return {}
    
    try:
        data = json.loads(content)
        logger.debug(f"成功加载 JSON: {file_path}")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"JSON 解析失败：{file_path} - {str(e)}")
        raise ValidationError(f"JSON 格式错误：{str(e)}")


@handle_errors(default_return=False)
def safe_save_json(file_path: str, data: Dict, 
                   encoding: str = 'utf-8', 
                   create_backup: bool = True,
                   indent: int = 2) -> bool:
    """
    安全保存 JSON 文件
    
    Args:
        file_path: 文件路径
        data: JSON 数据
        encoding: 编码
        create_backup: 是否创建备份
        indent: 缩进空格数
    
    Returns:
        成功返回 True
    """
    try:
        content = json.dumps(data, ensure_ascii=False, indent=indent)
        return safe_write_file(file_path, content, encoding, create_backup)
    except Exception as e:
        logger.error(f"保存 JSON 失败：{file_path} - {str(e)}")
        raise


# ========== 输入验证 ==========

def validate_date_format(date_str: str) -> bool:
    """验证日期格式 (YYYY-MM-DD)"""
    import re
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    if not re.match(pattern, date_str):
        return False
    
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def validate_path_safety(path: str) -> bool:
    """验证路径安全性 (防止路径遍历)"""
    # 不允许 ..
    if '..' in path:
        return False
    
    # 不允许绝对路径外的引用
    try:
        resolved = Path(path).resolve()
        workspace = Path.home() / '.openclaw' / 'workspace'
        return str(resolved).startswith(str(workspace)) or str(resolved).startswith(str(Path.home() / 'Desktop'))
    except:
        return False


# ========== 性能监控 ==========

import time
from contextlib import contextmanager

@contextmanager
def timer(operation_name: str, threshold_ms: float = 1000):
    """
    性能计时上下文管理器
    
    Usage:
        with timer("加载文件"):
            content = load_file()
    """
    start = time.time()
    try:
        yield
    finally:
        elapsed_ms = (time.time() - start) * 1000
        if elapsed_ms > threshold_ms:
            logger.warning(f"{operation_name} 耗时过长：{elapsed_ms:.1f}ms (阈值：{threshold_ms}ms)")
        else:
            logger.debug(f"{operation_name} 耗时：{elapsed_ms:.1f}ms")


# ========== 初始化 ==========

def init_workspace():
    """初始化工作区"""
    workspace = Path.home() / '.openclaw' / 'workspace'
    memory_dir = workspace / 'memory'
    logs_dir = workspace / 'logs'
    
    # 创建必要目录
    for dir_path in [workspace, memory_dir, logs_dir]:
        dir_path.mkdir(parents=True, exist_ok=True)
    
    # 设置日志文件
    global logger
    logger = setup_logger('key-memory', 
                         log_file=str(memory_dir / 'key-memory.log'))
    
    logger.info("工作区初始化完成")


# 自动初始化
init_workspace()
