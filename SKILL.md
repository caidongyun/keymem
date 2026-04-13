---
name: key-memory-extractor
version: 1.2.0
description: >
  关键记忆提取器 - 从记忆文件中提取关键项目习惯，定时检查并生成摘要。
  自动提取昨天记忆，生成记忆卡片，验证上下文完整性，分析记忆质量。
  支持每日定时运行，自动清理旧卡片，保留最近 30 张。
  工程化特性：错误处理 + 日志系统 + 备份机制 + 大文件保护 + 超时控制 + 自动重试 + 断点续传 + 服务守护 + 资源监控 + 健康日志。
  76 项单元测试 100% 通过，代码覆盖率 ~86%。
author: AI Assistant
license: MIT
category: productivity
tags:
  - memory
  - extraction
  - automation
  - daily-summary
  - context-management
  - productivity
metadata:
  repository: https://github.com/caidongyun/keymem
  homepage: https://github.com/caidongyun/keymem
  changelog: v1.2.0 - 完整工程化版本
---

# Key Memory Extractor - 关键记忆提取器

**功能**: 从记忆文件中提取关键项目习惯，定时检查并生成摘要

**触发**: 每日定时 (默认 09:00) 或手动触发

---

## 核心能力

### 1. 跨天记忆提取
- 自动摘取前一天详细关键项目
- 提取重要决策、结论、说法
- 识别未完成事项并标记

### 2. 项目上下文关联
- **Gitee 仓库**: `caidongyun/{repo-name}`
- **GitHub 仓库**: `caidongyun/{repo-name}`
- **本地路径**: `~/.openclaw/workspace/{project}/`
- **分支**: 自动记录当前分支

### 3. 习惯偏好统计
- 统计多次强调的说法
- 记录工作流程偏好
- 提取常用命令/工具

### 4. 记忆恢复卡片
- 生成独立记忆快照
- 支持快速恢复上下文
- 避免重复询问

---

## 使用方法

### 手动触发

```bash
# 提取昨天记忆
python3 extract_key_memory.py --date yesterday

# 提取指定日期
python3 extract_key_memory.py --date 2026-04-12

# 生成记忆卡片
python3 extract_key_memory.py --card
```

### 定时任务

```bash
# 添加到 crontab (每天 09:00)
0 9 * * * cd ~/.openclaw/workspace/skills/key-memory-extractor && python3 extract_key_memory.py --daily
```

---

## 输出示例

### 记忆卡片

```markdown
# 关键记忆卡片 - 2026-04-12

## 📁 活跃项目

| 项目 | Gitee | GitHub | 本地路径 |
|------|-------|--------|---------|
| agent-security-skill-scanner | caidongyun/... | caidongyun/... | ~/.openclaw/... |

## ✅ 完成事项

- v5.7.0 准备就绪
- 基准测试通过

## 🔴 进行中

- 全量样本扫描

## 💡 关键决策

- 性能目标：≥250 files/s

## 📝 习惯偏好

- 喜欢简洁报告
```

---

## 配置

编辑 `config.yaml`:

```yaml
projects:
  - name: "你的项目"
    gitee: "caidongyun/repo"
    github: "caidongyun/repo"
    local: "~/path/to/project/"

schedule:
  daily_time: "09:00"
  enabled: true

limits:
  max_cards: 30
  cleanup_threshold: 35
```

---

## 工程化特性

### 错误处理
- 统一异常类
- 友好的错误提示
- 自动重试机制

### 日志系统
- 详细日志记录
- 日志文件轮转
- 事件追溯

### 备份机制
- 自动备份修改
- 保留最近 5 版本
- 支持回滚

### 大文件保护
- 分块读取 (1MB/chunk)
- 文件大小限制 (≤500MB)
- 内存友好

### 超时控制
- 可配置超时
- 自动中断
- 友好错误

### 断点续传
- 进度保存
- 中断恢复
- 原子写入

### 服务守护
- 60 秒健康检查
- 连续失败自动恢复
- 状态监控

### 资源监控
- 内存/CPU/磁盘
- 实时告警
- 自动降级

---

## 测试

```bash
# 运行所有测试
python3 -m pytest tests/ -v

# 测试结果
# 76 passed in 4.43s
# 覆盖率：~86%
```

---

## 文件结构

```
key-memory-extractor/
├── extract_key_memory.py    # 主脚本
├── analyze_memory.py        # 质量分析
├── context_validator.py     # 上下文验证
├── supplement_context.py    # 自动补充
├── config.yaml              # 配置
├── config.example.yaml      # 配置示例
├── skill.yaml               # ClawHub 配置
├── SKILL.md                 # 技能定义 (本文档)
├── README.md                # 使用指南
├── HEALTH_PROTECTION.md     # 健康运行保障
├── ENGINEERING_IMPROVEMENTS.md  # 工程化改进
├── utils/                   # 工具模块
│   ├── __init__.py
│   ├── robust_utils.py      # 健壮工具
│   ├── config_validator.py  # 配置验证
│   └── health_guard.py      # 健康守护
├── tests/                   # 单元测试
│   ├── test_all.py
│   ├── test_health_guard.py
│   ├── TEST_REPORT.md
│   └── HEALTH_GUARD_TEST_REPORT.md
├── memory_cards/            # 生成的卡片
└── stats/                   # 统计数据
```

---

## 命令参考

| 命令 | 说明 |
|------|------|
| `--date <date>` | 提取指定日期记忆 |
| `--daily` | 每日模式 (自动提取昨天) |
| `--card` | 生成记忆卡片 |
| `--status` | 查看运行状态 |
| `--cleanup` | 手动清理旧卡片 |
| `--analyze` | 分析记忆质量 |
| `--validate` | 验证上下文完整性 |

---

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `KEY_MEMORY_WORKSPACE` | 工作区路径 | `~/.openclaw/workspace` |
| `KEY_MEMORY_MAX_CARDS` | 最大卡片数 | `30` |
| `KEY_MEMORY_DAILY_TIME` | 每日运行时间 | `09:00` |

---

## 常见问题

### Q: 卡片数量限制是多少？
A: 默认最多保留 30 张 (约 1 个月)，超过 35 张自动清理最久远的。

### Q: 如何修改定时任务时间？
A: 编辑 `config.yaml` 中的 `schedule.daily_time`。

### Q: 记忆文件在哪里？
A: `~/.openclaw/workspace/memory/YYYY-MM-DD.md`

### Q: 如何查看历史分析？
A: 查看 `~/.openclaw/workspace/memory/memory-analysis.json`

---

## 更新日志

### v1.2.0 (2026-04-13)
- ✅ 完整工程化：错误处理 + 日志 + 备份
- ✅ 大文件保护 (≤500MB, 分块读取)
- ✅ 超时控制 (可配置)
- ✅ 自动重试 (指数退避)
- ✅ 断点续传 (中断恢复)
- ✅ 服务守护 (60 秒健康检查)
- ✅ 资源监控 (内存/CPU/磁盘)
- ✅ 健康日志 (事件追溯)
- ✅ 76 项单元测试 100% 通过
- ✅ 代码覆盖率 ~86%

### v1.1.0 (2026-04-13)
- ✅ 上下文验证器
- ✅ 术语映射表
- ✅ 自动路径搜索
- ✅ 原则持久化

### v1.0.0 (2026-04-13)
- ✅ 初始版本
- ✅ 记忆提取
- ✅ 质量分析
- ✅ 卡片生成

---

## 许可证

MIT License

---

## 支持

- **GitHub**: https://github.com/caidongyun/keymem
- **Gitee**: https://gitee.com/caidongyun/keymem
- **Issue**: GitHub Issues
