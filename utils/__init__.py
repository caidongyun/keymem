#!/usr/bin/env python3
"""
Key Memory Extractor - 工具模块

提供:
- 健壮工具函数
- 配置验证
- 日志系统
- 备份机制
"""

from .robust_utils import (
    logger,
    setup_logger,
    safe_read_file,
    safe_write_file,
    create_backup_file,
    safe_load_json,
    safe_save_json,
    validate_date_format,
    validate_path_safety,
    timer,
    handle_errors,
    validate_inputs,
    KeyMemoryError,
    FileNotFoundError,
    ConfigError,
    ValidationError,
    BackupError,
    init_workspace
)

from .config_validator import (
    load_config,
    validate_schema,
    merge_defaults,
    get_project_by_name,
    get_all_project_paths,
    CONFIG_SCHEMA,
    DEFAULT_CONFIG
)

from .health_guard import (
    # 大文件处理
    LargeFileHandler,
    
    # 超时保护
    TimeoutError,
    timeout_guard,
    
    # 重试机制
    with_retry,
    
    # 断点续传
    CheckpointManager,
    process_with_checkpoints,
    
    # 服务守护
    ServiceGuard,
    HealthStatus,
    init_health_guard,
    get_health_guard,
    
    # 资源监控
    ResourceMonitor,
    
    # 健康日志
    HealthLogger,
    get_health_logger,
    
    # 便捷函数
    protected_operation,
)

__all__ = [
    # 日志
    'logger',
    'setup_logger',
    
    # 文件操作
    'safe_read_file',
    'safe_write_file',
    'create_backup_file',
    'safe_load_json',
    'safe_save_json',
    
    # 验证
    'validate_date_format',
    'validate_path_safety',
    'validate_schema',
    
    # 配置
    'load_config',
    'merge_defaults',
    'get_project_by_name',
    'get_all_project_paths',
    'CONFIG_SCHEMA',
    'DEFAULT_CONFIG',
    
    # 工具
    'timer',
    'handle_errors',
    'validate_inputs',
    'init_workspace',
    
    # 异常
    'KeyMemoryError',
    'FileNotFoundError',
    'ConfigError',
    'ValidationError',
    'BackupError',
]
