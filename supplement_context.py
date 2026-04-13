#!/usr/bin/env python3
"""
上下文补充工具 - 自动补充缺失的项目上下文

用法:
python3 supplement_context.py --date 2026-04-12
"""

import sys
import re
from pathlib import Path
from datetime import datetime, timedelta

def supplement_memory_file(date_str: str):
    """补充记忆文件的上下文"""
    workspace = Path.home() / ".openclaw" / "workspace"
    memory_file = workspace / "memory" / f"{date_str}.md"
    
    if not memory_file.exists():
        print(f"❌ 记忆文件不存在：{memory_file}")
        return
    
    content = memory_file.read_text(encoding='utf-8')
    
    # 检查是否需要补充
    supplements = []
    
    # 1. 检查是否提到项目但缺少路径
    if "agent-security-skill-scanner" in content.lower() or "scanner" in content.lower():
        if "~/.openclaw/workspace/agent-security-skill-scanner" not in content:
            supplements.append("\n**本地路径**: `~/.openclaw/workspace/agent-security-skill-scanner-master/`")
        
        if "gitee.com/caidongyun/agent-security-skill-scanner" not in content:
            supplements.append("\n**Gitee**: `caidongyun/agent-security-skill-scanner`")
    
    # 2. 检查是否提到报告仓库
    if "skill-detect-report" in content.lower() or "报告仓库" in content:
        if "~/Desktop/security-benchmark/gitee-reports" not in content:
            supplements.append("\n**报告路径**: `~/Desktop/security-benchmark/gitee-reports/`")
    
    # 3. 检查是否提到 benchmark
    if "benchmark" in content.lower() or "全量样本" in content:
        if "~/Desktop/security-benchmark" not in content:
            supplements.append("\n**Benchmark 路径**: `~/Desktop/security-benchmark/`")
    
    if supplements:
        # 在文件末尾添加补充信息
        supplement_text = "\n\n---\n\n## 📍 项目上下文 (自动补充)\n" + "\n".join(supplements)
        
        # 询问用户确认
        print("发现以下缺失的上下文信息:")
        for s in supplements:
            print(f"  {s.strip()}")
        
        confirm = input("\n是否自动补充到记忆文件？(y/n): ")
        if confirm.lower() == 'y':
            new_content = content + supplement_text
            memory_file.write_text(new_content, encoding='utf-8')
            print(f"✅ 已补充上下文到：{memory_file}")
        else:
            print("❌ 已取消")
    else:
        print("✅ 上下文完整，无需补充")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="上下文补充工具")
    parser.add_argument("--date", default="yesterday", help="日期")
    
    args = parser.parse_args()
    
    if args.date == "yesterday":
        date_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    else:
        date_str = args.date
    
    supplement_memory_file(date_str)
