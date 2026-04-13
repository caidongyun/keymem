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

## 输出格式

### 记忆卡片示例

```markdown
# 关键记忆卡片 - 2026-04-12

## 📁 活跃项目

| 项目 | Gitee | GitHub | 本地路径 | 分支 |
|------|-------|--------|---------|------|
| v5.8.0 | caidongyun/agent-security-skill-scanner | caidongyun/agent-security-skill-scanner | ~/.openclaw/workspace/agent-security-skill-scanner-master/ | master |
| ROS | - | - | ~/.openclaw/workspace/ai-work/skills/research-orchestrator/ | master |

## ✅ 完成事项

- v5.8.0 阶段 4 完成 (文档与发布)
- 基准测试：601 files/s (真实场景)
- 报告推送 Gitee

## 🔴 进行中

- 全量样本扫描 → Gitee 报告仓库

## 💡 关键决策

- 性能目标：≥250 files/s → 实际 601 files/s ✅
- 规则置信度：≥90 (减少误报)
- 三层架构：Pattern + Rule + LLM

## 📝 习惯偏好

- 喜欢简洁报告 (markdown 表格)
- 偏好 Gitee 作为主仓库
- 习惯早晨查看基准结果
```

---

## 配置文件

### `config.yaml`

```yaml
# 项目映射
projects:
  - name: "agent-security-skill-scanner"
    gitee: "caidongyun/agent-security-skill-scanner"
    github: "caidongyun/agent-security-skill-scanner"
    local: "~/.openclaw/workspace/agent-security-skill-scanner-master/"
    
  - name: "research-orchestrator"
    gitee: null
    github: null
    local: "~/.openclaw/workspace/ai-work/skills/research-orchestrator/"

# 记忆提取规则
extraction:
  keywords:
    - "完成"
    - "进行中"
    - "关键"
    - "决策"
    - "习惯"
    - "偏好"
    
  # 统计阈值 (出现次数≥N 才记录)
  min_occurrences: 3

# 定时任务
schedule:
  daily_time: "09:00"
  timezone: "Asia/Shanghai"
```

---

## 文件结构

```
key-memory-extractor/
├── SKILL.md              # 技能说明
├── extract_key_memory.py # 主脚本
├── config.yaml           # 配置文件
├── memory_cards/         # 生成的记忆卡片
│   └── 2026-04-12.md
└── stats/                # 统计数据
    └── habits.json
```

---

## 集成建议

### 1. 与 HEARTBEAT.md 集成

```markdown
# HEARTBEAT.md

## 每日检查 (09:00)

- [ ] 运行关键记忆提取
- [ ] 查看昨天完成事项
- [ ] 确认今天优先级
```

### 2. 与 MEMORY.md 集成

每天自动更新 `MEMORY.md` 的"最近完成"部分。

### 3. 定时提醒

使用 OpenClaw 的定时任务功能，每天 09:00 自动运行。

---

## 下一步

1. ✅ 设计完成
2. ⏳ 创建脚本
3. ⏳ 配置定时任务
4. ⏳ 测试运行

需要我创建这个 Skill 吗？
