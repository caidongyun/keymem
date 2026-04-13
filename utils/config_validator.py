#!/usr/bin/env python3
"""
配置验证器 - JSON Schema 验证

提供:
1. 配置 schema 定义
2. 配置验证
3. 默认值处理
4. 环境变量支持
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from .robust_utils import safe_load_json, ConfigError, logger


# ========== 配置 Schema ==========

CONFIG_SCHEMA = {
    'type': 'object',
    'required': ['projects'],
    'properties': {
        'projects': {
            'type': 'array',
            'items': {
                'type': 'object',
                'required': ['name', 'local_path'],
                'properties': {
                    'name': {'type': 'string', 'minLength': 1},
                    'aliases': {'type': 'array', 'items': {'type': 'string'}},
                    'local_path': {'type': 'string'},
                    'local_path_backup': {'type': 'string'},
                    'gitee': {'type': ['string', 'null']},
                    'github': {'type': ['string', 'null']},
                    'branch': {'type': ['string', 'null']},
                    'description': {'type': 'string'}
                }
            }
        },
        'extraction': {
            'type': 'object',
            'properties': {
                'keywords': {'type': 'array', 'items': {'type': 'string'}},
                'min_occurrences': {'type': 'integer', 'minimum': 1}
            }
        },
        'schedule': {
            'type': 'object',
            'properties': {
                'daily_time': {'type': 'string', 'pattern': r'^\d{2}:\d{2}$'},
                'timezone': {'type': 'string'},
                'enabled': {'type': 'boolean'}
            }
        },
        'output': {
            'type': 'object',
            'properties': {
                'memory_cards_dir': {'type': 'string'},
                'stats_dir': {'type': 'string'},
                'format': {'type': 'string', 'enum': ['markdown', 'json']}
            }
        },
        'limits': {
            'type': 'object',
            'properties': {
                'max_cards': {'type': 'integer', 'minimum': 1, 'maximum': 365},
                'min_cards': {'type': 'integer', 'minimum': 1},
                'cleanup_threshold': {'type': 'integer', 'minimum': 1}
            }
        },
        'state': {
            'type': 'object',
            'properties': {
                'file': {'type': 'string'},
                'track_runs': {'type': 'boolean'},
                'track_cleanup': {'type': 'boolean'}
            }
        }
    }
}

# 默认配置
DEFAULT_CONFIG = {
    'projects': [],
    'extraction': {
        'keywords': ['完成', '进行中', '关键', '决策', '习惯', '偏好'],
        'min_occurrences': 3
    },
    'schedule': {
        'daily_time': '09:00',
        'timezone': 'Asia/Shanghai',
        'enabled': True
    },
    'output': {
        'memory_cards_dir': 'memory_cards',
        'stats_dir': 'stats',
        'format': 'markdown'
    },
    'limits': {
        'max_cards': 30,
        'min_cards': 7,
        'cleanup_threshold': 35
    },
    'state': {
        'file': 'memory/key-memory-state.json',
        'track_runs': True,
        'track_cleanup': True
    }
}


# ========== 验证函数 ==========

def validate_type(value: Any, expected_type: str) -> bool:
    """验证类型"""
    if expected_type == 'string':
        return isinstance(value, str)
    elif expected_type == 'integer':
        return isinstance(value, int) and not isinstance(value, bool)
    elif expected_type == 'boolean':
        return isinstance(value, bool)
    elif expected_type == 'array':
        return isinstance(value, list)
    elif expected_type == 'object':
        return isinstance(value, dict)
    elif expected_type == 'null':
        return value is None
    return False


def validate_schema(data: Dict, schema: Dict, path: str = '') -> List[str]:
    """
    验证数据是否符合 schema
    
    Returns:
        错误消息列表
    """
    errors = []
    
    # 类型检查
    if 'type' in schema:
        expected_type = schema['type']
        
        # 支持联合类型 ['string', 'null']
        if isinstance(expected_type, list):
            valid = any(validate_type(data, t) for t in expected_type)
        else:
            valid = validate_type(data, expected_type)
        
        if not valid:
            errors.append(f"{path or 'root'}: 期望类型 {expected_type}, 实际 {type(data).__name__}")
            return errors  # 类型错误，停止验证
    
    # 字符串约束
    if schema.get('type') == 'string':
        if 'minLength' in schema and len(data) < schema['minLength']:
            errors.append(f"{path}: 字符串长度至少 {schema['minLength']}")
        if 'maxLength' in schema and len(data) > schema['maxLength']:
            errors.append(f"{path}: 字符串长度最多 {schema['maxLength']}")
        if 'pattern' in schema:
            import re
            if not re.match(schema['pattern'], data):
                errors.append(f"{path}: 不匹配模式 {schema['pattern']}")
    
    # 整数约束
    if schema.get('type') == 'integer':
        if 'minimum' in schema and data < schema['minimum']:
            errors.append(f"{path}: 值至少 {schema['minimum']}")
        if 'maximum' in schema and data > schema['maximum']:
            errors.append(f"{path}: 值最多 {schema['maximum']}")
    
    # 数组验证
    if schema.get('type') == 'array':
        if 'items' in schema:
            for i, item in enumerate(data):
                item_path = f"{path}[{i}]"
                errors.extend(validate_schema(item, schema['items'], item_path))
    
    # 对象验证
    if schema.get('type') == 'object':
        # 必需字段
        for required_field in schema.get('required', []):
            if required_field not in data:
                errors.append(f"{path}: 缺少必需字段 '{required_field}'")
        
        # 属性验证
        if 'properties' in schema:
            for key, value in data.items():
                if key in schema['properties']:
                    prop_path = f"{path}.{key}" if path else key
                    errors.extend(validate_schema(value, schema['properties'][key], prop_path))
    
    return errors


def merge_defaults(config: Dict, defaults: Dict) -> Dict:
    """合并默认配置"""
    result = defaults.copy()
    
    for key, value in config.items():
        if isinstance(value, dict) and key in result and isinstance(result[key], dict):
            result[key] = merge_defaults(value, result[key])
        else:
            result[key] = value
    
    return result


def load_config(config_file: Optional[str] = None) -> Dict:
    """
    加载并验证配置
    
    Args:
        config_file: 配置文件路径
    
    Returns:
        验证后的配置
    """
    # 默认配置文件路径
    if config_file is None:
        config_file = Path(__file__).parent.parent / 'config.yaml'
    
    config_path = Path(config_file)
    
    # 加载配置
    if config_path.exists():
        # 支持 YAML 或 JSON
        if config_path.suffix in ['.yaml', '.yml']:
            try:
                import yaml
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f) or {}
            except ImportError:
                logger.warning("PyYAML 未安装，使用默认配置")
                config = {}
        else:
            config = safe_load_json(str(config_path))
        
        logger.info(f"加载配置文件：{config_path}")
    else:
        logger.warning(f"配置文件不存在：{config_path}, 使用默认配置")
        config = {}
    
    # 合并默认配置
    config = merge_defaults(config, DEFAULT_CONFIG)
    
    # 验证配置
    errors = validate_schema(config, CONFIG_SCHEMA)
    
    if errors:
        error_msg = "配置验证失败:\n" + "\n".join(f"  - {e}" for e in errors)
        logger.error(error_msg)
        raise ConfigError(error_msg)
    
    # 应用环境变量覆盖
    config = apply_env_overrides(config)
    
    logger.info("配置验证通过")
    return config


def apply_env_overrides(config: Dict) -> Dict:
    """应用环境变量覆盖"""
    # 示例：KEY_MEMORY_MAX_CARDS=50
    env_mappings = {
        'KEY_MEMORY_MAX_CARDS': ('limits', 'max_cards'),
        'KEY_MEMORY_DAILY_TIME': ('schedule', 'daily_time'),
        'KEY_MEMORY_LOG_LEVEL': ('logging', 'level'),
    }
    
    for env_var, (section, key) in env_mappings.items():
        if env_var in os.environ:
            value = os.environ[env_var]
            
            # 类型转换
            if isinstance(config.get(section, {}).get(key), int):
                try:
                    value = int(value)
                except:
                    pass
            
            if section not in config:
                config[section] = {}
            
            config[section][key] = value
            logger.info(f"环境变量覆盖：{env_var}={value}")
    
    return config


# ========== 工具函数 ==========

def get_project_by_name(config: Dict, name: str) -> Optional[Dict]:
    """按名称获取项目配置"""
    for project in config.get('projects', []):
        if project.get('name') == name:
            return project
        
        # 检查别名
        for alias in project.get('aliases', []):
            if alias == name:
                return project
    
    return None


def get_all_project_paths(config: Dict) -> List[str]:
    """获取所有项目路径"""
    paths = []
    for project in config.get('projects', []):
        if 'local_path' in project:
            paths.append(project['local_path'])
        if 'local_path_backup' in project:
            paths.append(project['local_path_backup'])
    return paths


# ========== 命令行接口 ==========

if __name__ == '__main__':
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='配置验证器')
    parser.add_argument('--file', help='配置文件路径')
    parser.add_argument('--validate', action='store_true', help='仅验证')
    parser.add_argument('--show', action='store_true', help='显示最终配置')
    
    args = parser.parse_args()
    
    try:
        config = load_config(args.file)
        
        if args.validate:
            print("✅ 配置验证通过")
        elif args.show:
            print(json.dumps(config, indent=2, ensure_ascii=False))
        else:
            print("✅ 配置加载成功")
            print(f"  项目数：{len(config['projects'])}")
            print(f"  每日时间：{config['schedule']['daily_time']}")
            print(f"  最大卡片数：{config['limits']['max_cards']}")
    
    except ConfigError as e:
        print(f"❌ 配置错误：{e.message}")
        exit(1)
    except Exception as e:
        print(f"❌ 未知错误：{str(e)}")
        exit(1)
