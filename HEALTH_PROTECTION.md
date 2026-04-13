# Key Memory Extractor - 健康运行保障指南

**版本**: v1.2.0  
**更新日期**: 2026-04-13

---

## 🎯 保障目标

| 目标 | 指标 | 状态 |
|------|------|------|
| **大文件处理** | ≤500MB | ✅ |
| **超时保护** | ≤1 小时 | ✅ |
| **断点续传** | 100% 支持 | ✅ |
| **自动重试** | 最多 3 次 | ✅ |
| **健康检查** | 60 秒间隔 | ✅ |
| **资源监控** | 实时 | ✅ |
| **故障恢复** | 自动 | ✅ |

---

## 🛡️ 核心保障机制

### 1. 大文件处理保护 ✅

**问题**: 处理大文件时内存溢出、程序崩溃

**解决方案**:
```python
from utils import LargeFileHandler

# 自动检查文件大小 (≤500MB)
handler = LargeFileHandler('large_memory.md')

# 分块读取 (1MB/chunk)
for chunk in handler.read_chunks():
    process(chunk)

# 逐行读取 (适合日志文件)
for line in handler.read_lines_chunked():
    process_line(line)
```

**保护机制**:
- ✅ 文件大小限制 (500MB)
- ✅ 分块读取 (1MB/chunk)
- ✅ 内存友好 (生成器)
- ✅ 文件哈希校验

---

### 2. 超时保护 ✅

**问题**: 长时间运行无响应、卡死

**解决方案**:
```python
from utils import timeout_guard, TimeoutError

try:
    with timeout_guard("处理记忆文件", timeout_seconds=300):
        process_memory_file()
except TimeoutError as e:
    logger.error(f"操作超时：{e.operation}")
```

**保护机制**:
- ✅ 可配置超时 (默认 5 分钟)
- ✅ 最大超时限制 (1 小时)
- ✅ 自动中断超时操作
- ✅ 友好的错误提示

---

### 3. 自动重试机制 ✅

**问题**: 临时故障导致失败

**解决方案**:
```python
from utils import with_retry

@with_retry(max_retries=3, delay=5, backoff=2)
def process_file():
    # 失败后自动重试
    # 重试延迟：5s → 10s → 20s (指数退避)
    ...
```

**保护机制**:
- ✅ 可配置重试次数 (默认 3 次)
- ✅ 指数退避 (5s → 10s → 20s)
- ✅ 详细日志记录
- ✅ 最终失败报告

---

### 4. 断点续传 ✅

**问题**: 长时间运行中断后需要重新开始

**解决方案**:
```python
from utils import process_with_checkpoints

process_with_checkpoints(
    items=file_list,
    process_func=process_file,
    checkpoint_file='checkpoint.json',
    progress_callback=lambda p: print(f"进度：{p:.1f}%")
)
```

**保护机制**:
- ✅ 自动保存进度
- ✅ 中断后恢复
- ✅ 跳过已完成项
- ✅ 原子写入 (防损坏)

**断点文件格式**:
```json
{
  "completed": ["item_1", "item_2"],
  "progress": 45.5
}
```

---

### 5. 服务守护 (看门狗) ✅

**问题**: 定时服务故障无人知晓

**解决方案**:
```python
from utils import ServiceGuard, HealthStatus

def health_check():
    # 返回健康状态
    if is_healthy():
        return HealthStatus.HEALTHY
    else:
        return HealthStatus.UNHEALTHY

guard = ServiceGuard('memory-extractor')
guard.start(health_check)

# 60 秒自动检查一次
# 连续 3 次失败触发自动恢复
```

**保护机制**:
- ✅ 定期健康检查 (60 秒)
- ✅ 连续失败检测 (3 次)
- ✅ 自动故障恢复
- ✅ 状态实时监控

---

### 6. 资源监控 ✅

**问题**: 资源耗尽导致系统崩溃

**解决方案**:
```python
from utils import ResourceMonitor

# 检查所有资源
status = ResourceMonitor.check_all_resources()

if not status['healthy']:
    logger.warning(f"资源紧张：{status}")
    # 降级处理或暂停

# 单独检查
memory = ResourceMonitor.get_memory_usage()  # 内存
cpu = ResourceMonitor.get_cpu_usage()        # CPU
disk = ResourceMonitor.get_disk_usage()      # 磁盘
```

**限制阈值**:
| 资源 | 阈值 | 动作 |
|------|------|------|
| **内存** | 512MB | 警告 |
| **CPU** | 80% | 警告 |
| **磁盘** | 90% | 警告 |

---

### 7. 健康日志 ✅

**问题**: 故障无法追溯

**解决方案**:
```python
from utils import get_health_logger

logger = get_health_logger()

# 记录事件
logger.log_start("处理记忆")
logger.log_complete("处理记忆", duration=120.5, items_processed=100)
logger.log_error("处理记忆", "文件不存在")
logger.log_checkpoint("处理记忆", progress=50.0)
logger.log_recovery("处理记忆", reason="自动重试成功")

# 查看最近事件
events = logger.get_recent_events(limit=100)
```

**日志格式**:
```json
{
  "timestamp": "2026-04-13T09:45:30",
  "event_type": "COMPLETE",
  "details": {
    "operation": "处理记忆",
    "duration_seconds": 120.5,
    "items_processed": 100
  }
}
```

---

## 📋 使用场景

### 场景 1: 处理大量记忆文件

```python
from utils import (
    process_with_checkpoints,
    protected_operation,
    ResourceMonitor
)

# 受保护的操作 (超时 5 分钟)
with protected_operation("批量处理记忆", timeout=300):
    # 检查资源
    resources = ResourceMonitor.check_all_resources()
    if not resources['healthy']:
        logger.warning("资源紧张，暂停处理")
        return
    
    # 带断点续传的处理
    process_with_checkpoints(
        items=get_memory_files(),
        process_func=process_single_memory,
        checkpoint_file='memory_checkpoint.json',
        progress_callback=lambda p: logger.info(f"进度：{p:.1f}%")
    )
```

---

### 场景 2: 定时服务守护

```python
from utils import ServiceGuard, HealthStatus, init_health_guard

# 初始化守护
guard = init_health_guard('daily-memory-extractor')

def daily_check():
    """每日健康检查"""
    try:
        # 执行日常任务
        extract_yesterday_memory()
        
        # 检查服务状态
        if is_service_healthy():
            return HealthStatus.HEALTHY
        else:
            return HealthStatus.WARNING
            
    except Exception as e:
        logger.error(f"日常任务失败：{str(e)}")
        return HealthStatus.UNHEALTHY

# 启动守护 (60 秒检查一次)
guard.start(daily_check)

# 保持运行
try:
    while True:
        time.sleep(60)
except KeyboardInterrupt:
    guard.stop()
```

---

### 场景 3: 大文件安全处理

```python
from utils import LargeFileHandler, timeout_guard

# 处理大记忆文件
handler = LargeFileHandler('large_memory.md')

if handler.is_large_file():
    logger.info(f"检测到大文件：{handler.file_size / 1024 / 1024:.1f}MB")

# 超时保护 + 分块读取
with timeout_guard("读取大文件", timeout_seconds=60):
    content_chunks = []
    for chunk in handler.read_chunks():
        content_chunks.append(chunk)
    
    content = ''.join(content_chunks)

# 校验文件完整性
file_hash = handler.get_file_hash()
logger.info(f"文件哈希：{file_hash}")
```

---

### 场景 4: 故障自动恢复

```python
from utils import with_retry, TimeoutError

@with_retry(max_retries=3, delay=5, backoff=2)
def extract_memory_with_retry(date_str):
    """带重试的记忆提取"""
    try:
        return extract_memory(date_str)
    except FileNotFoundError:
        # 文件不存在不重试
        raise
    except TimeoutError:
        # 超时重试
        raise
    except Exception as e:
        # 其他错误重试
        logger.error(f"提取失败：{str(e)}")
        raise

# 使用
try:
    result = extract_memory_with_retry('2026-04-12')
except Exception as e:
    logger.error(f"最终失败：{str(e)}")
```

---

## 📊 监控指标

### 健康状态查询

```python
from utils import get_health_guard

guard = get_health_guard()
status = guard.get_status()

print(f"服务：{status['service']}")
print(f"状态：{status['status']}")
print(f"连续失败：{status['consecutive_failures']}")
print(f"最后检查：{status['last_check']}")
```

### 资源使用报告

```python
from utils import ResourceMonitor

memory = ResourceMonitor.get_memory_usage()
print(f"内存：{memory['rss_mb']:.1f}MB ({memory['percent']:.1f}%)")

cpu = ResourceMonitor.get_cpu_usage()
print(f"CPU: {cpu['percent']:.1f}%")

disk = ResourceMonitor.get_disk_usage()
print(f"磁盘：{disk['used_gb']:.1f}GB / {disk['total_gb']:.1f}GB ({disk['percent']:.1f}%)")
```

---

## ⚠️ 注意事项

### 1. 文件大小限制

| 类型 | 限制 | 处理 |
|------|------|------|
| **大文件阈值** | 50MB | 分块读取 |
| **最大文件** | 500MB | 拒绝处理 |

### 2. 超时限制

| 类型 | 默认 | 最大 |
|------|------|------|
| **普通操作** | 5 分钟 | 1 小时 |
| **批量处理** | 30 分钟 | 2 小时 |

### 3. 重试策略

| 参数 | 默认值 | 说明 |
|------|--------|------|
| **最大重试** | 3 次 | 超过则放弃 |
| **初始延迟** | 5 秒 | 首次重试等待 |
| **退避因子** | 2 | 指数增长 |

### 4. 资源限制

| 资源 | 阈值 | 动作 |
|------|------|------|
| **内存** | 512MB | 警告 + 降级 |
| **CPU** | 80% | 警告 + 限流 |
| **磁盘** | 90% | 警告 + 清理 |

---

## 🎯 最佳实践

### 1. 始终使用受保护的操作

```python
# ✅ 好
with protected_operation("处理记忆"):
    process()

# ❌ 不好
process()  # 无保护
```

### 2. 长时间运行必用断点续传

```python
# ✅ 好
process_with_checkpoints(items, process_func, 'checkpoint.json')

# ❌ 不好
for item in items:  # 中断后全部重来
    process_func(item)
```

### 3. 关键操作启用重试

```python
# ✅ 好
@with_retry(max_retries=3)
def critical_operation():
    ...

# ❌ 不好
def critical_operation():  # 一次失败就放弃
    ...
```

### 4. 定期检查健康状态

```python
# ✅ 好
guard = get_health_guard()
status = guard.get_status()
if status['consecutive_failures'] > 0:
    logger.warning(f"服务异常：{status}")

# ❌ 不好
# 从不检查服务状态
```

### 5. 记录完整健康日志

```python
# ✅ 好
logger = get_health_logger()
logger.log_start("操作")
logger.log_complete("操作", duration)

# ❌ 不好
print("完成")  # 无结构化日志
```

---

## 📁 相关文件

- `utils/health_guard.py` - 健康守护核心 (600 行)
- `utils/robust_utils.py` - 健壮工具 (300 行)
- `HEALTH_PROTECTION.md` - 本文档

---

**健康运行，从保护开始！** 🛡️
