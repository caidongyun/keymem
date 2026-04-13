#!/usr/bin/env python3
"""
上下文验证器 - 检查并补充缺失的关键信息

功能:
1. 检查项目描述/路径/仓库/分支是否完整
2. 检测术语歧义 (如"全量样本 benchmark"指代不明)
3. 验证发布规范是否遵守
4. 提醒遗漏的原则
"""

import os
import re
import json
from pathlib import Path
from typing import List, Dict, Set, Tuple
from datetime import datetime


class ContextValidator:
    """上下文验证器"""
    
    def __init__(self, workspace: str = "~/.openclaw/workspace"):
        self.workspace = Path(workspace).expanduser()
        self.memory_dir = self.workspace / "memory"
        self.context_file = self.workspace / "memory" / "key-projects-context.md"
        self.principles_file = self.workspace / "memory" / "key-principles.md"
        self.terminology_file = self.workspace / "memory" / "key-terminology-mapping.md"
        
        # 加载关键信息
        self.projects = self._load_projects_context()
        self.principles = self._load_principles()
        self.terminology = self._load_terminology()
    
    def _load_projects_context(self) -> Dict:
        """加载项目上下文"""
        # 默认项目列表
        return {
            "agent-security-skill-scanner": {
                "aliases": ["scanner", "v5.8.0", "v5.7.0", "安全扫描器"],
                "local_path": "~/.openclaw/workspace/agent-security-skill-scanner-master/",
                "gitee": "caidongyun/agent-security-skill-scanner",
                "github": "caidongyun/agent-security-skill-scanner",
                "branch": "master",
                "description": "Agent Security Skill Scanner - AI 技能安全检测工具"
            },
            "research-orchestrator": {
                "aliases": ["ROS", "研究编排系统", "灵顺"],
                "local_path": "~/.openclaw/workspace/ai-work/skills/research-orchestrator/",
                "gitee": None,
                "github": None,
                "branch": "master",
                "description": "Research Orchestrator System - 自动化研究编排"
            },
            "supply-chain-defender": {
                "aliases": ["供应链防御", "Supply Chain"],
                "local_path": "~/.openclaw/workspace/ai-work/projects/supply-chain-defender/",
                "gitee": None,
                "github": None,
                "branch": "master",
                "description": "Supply Chain Defender - 供应链攻击检测"
            },
            "benchmark-samples": {
                "aliases": ["全量样本", "benchmark", "测试样本", "22K 样本"],
                "local_path": "~/Desktop/security-benchmark/",
                "gitee": None,
                "github": None,
                "branch": None,
                "description": "基准测试样本库 - 22K+ 恶意/良性样本"
            },
            "skill-detect-report": {
                "aliases": ["检测报告", "report", "Gitee 报告"],
                "local_path": "~/Desktop/security-benchmark/gitee-skill-detect-report/",
                "local_path_backup": "~/.openclaw/workspace/skill-detect-report/",
                "gitee": "caidongyun/skill-detect-report",
                "github": None,
                "branch": "master",
                "description": "Skill Detection Report - 技能检测报告仓库 (Gitee)"
            },
            "key-memory-extractor": {
                "aliases": ["记忆提取器", "关键记忆", "memory"],
                "local_path": "~/.openclaw/workspace/skills/key-memory-extractor/",
                "gitee": None,
                "github": None,
                "branch": "master",
                "description": "Key Memory Extractor - 关键记忆提取工具"
            }
        }
    
    def _load_principles(self) -> List[Dict]:
        """加载强调的原则"""
        return [
            {
                "id": "P001",
                "principle": "发布规范要求",
                "details": [
                    "1. 发布前必须完成测试 (边界/压力/全量)",
                    "2. 文档完整度 100%",
                    "3. Changelog 英中文双语",
                    "4. 禁止个人纠错/玩笑/道歉",
                    "5. 详细汇报 → 等待确认 → 执行发布"
                ],
                "last_emphasized": "2026-04-12",
                "status": "active"
            },
            {
                "id": "P002",
                "principle": "项目上下文记录",
                "details": [
                    "1. 必须记录完整路径 (绝对路径)",
                    "2. 必须记录仓库链接 (Gitee/GitHub)",
                    "3. 必须记录分支名",
                    "4. 必须记录提交 Hash"
                ],
                "last_emphasized": "2026-04-13",
                "status": "active"
            },
            {
                "id": "P003",
                "principle": "术语一致性",
                "details": [
                    "1. 使用标准术语 (参考术语映射表)",
                    "2. 歧义术语需要确认",
                    "3. 不要自己创建 benchmark 目录"
                ],
                "last_emphasized": "2026-04-13",
                "status": "active"
            },
            {
                "id": "P004",
                "principle": "性能目标",
                "details": [
                    "1. Scanner 速度目标：≥250 files/s",
                    "2. p99 延迟目标：<50ms",
                    "3. 检测率目标：≥95%",
                    "4. 误报率目标：<5%"
                ],
                "last_emphasized": "2026-04-13",
                "status": "active"
            }
        ]
    
    def _load_terminology(self) -> Dict:
        """加载术语映射"""
        return {
            "全量样本": {
                "standard": "benchmark-samples",
                "path": "~/Desktop/security-benchmark/",
                "description": "22K+ 恶意/良性样本库",
                "aliases": ["benchmark", "测试样本", "22K 样本", "全量 benchmark"],
                "search_patterns": ["~/Desktop/security-benchmark/", "*/benchmark_samples/"]
            },
            "scanner": {
                "standard": "agent-security-skill-scanner",
                "path": "~/.openclaw/workspace/agent-security-skill-scanner-master/",
                "description": "Agent Security Skill Scanner",
                "aliases": ["安全扫描器", "v5.8.0", "v5.7.0"]
            },
            "ROS": {
                "standard": "research-orchestrator",
                "path": "~/.openclaw/workspace/ai-work/skills/research-orchestrator/",
                "description": "Research Orchestrator System",
                "aliases": ["研究编排系统", "灵顺"]
            },
            "报告仓库": {
                "standard": "skill-detect-report",
                "path": "~/Desktop/security-benchmark/gitee-reports/",
                "description": "Gitee 报告仓库",
                "aliases": ["Gitee 报告", "检测报告", "report"]
            }
        }
    
    def validate_memory(self, content: str, date: str = "today") -> Dict:
        """验证记忆内容"""
        validation = {
            "date": date,
            "issues": [],
            "warnings": [],
            "suggestions": [],
            "missing_context": [],
            "ambiguous_terms": [],
            "violated_principles": []
        }
        
        # 1. 检查项目上下文完整性
        for proj_name, proj_info in self.projects.items():
            if proj_name.lower() in content.lower() or any(alias.lower() in content.lower() for alias in proj_info.get("aliases", [])):
                # 项目被提及，检查是否有完整信息
                if proj_info["local_path"] and proj_info["local_path"] not in content:
                    validation["missing_context"].append({
                        "project": proj_name,
                        "missing": "local_path",
                        "value": proj_info["local_path"]
                    })
                
                if proj_info["gitee"] and f"gitee.com/{proj_info['gitee']}" not in content and proj_info["gitee"] not in content:
                    validation["missing_context"].append({
                        "project": proj_name,
                        "missing": "gitee_repo",
                        "value": proj_info["gitee"]
                    })
        
        # 2. 检测歧义术语
        for term, mapping in self.terminology.items():
            if term in content:
                # 检查是否有标准路径
                if mapping["path"] and mapping["path"] not in content:
                    validation["ambiguous_terms"].append({
                        "term": term,
                        "standard": mapping["standard"],
                        "correct_path": mapping["path"],
                        "suggestion": f"'{term}' 应该指代 {mapping['path']}，请确认"
                    })
        
        # 3. 检查发布规范
        if "发布" in content or "release" in content.lower():
            # 检查是否提到测试
            if "测试" not in content and "test" not in content.lower():
                validation["violated_principles"].append({
                    "principle": "P001",
                    "issue": "发布未提及测试",
                    "requirement": "发布前必须完成测试"
                })
            
            # 检查是否提到文档
            if "文档" not in content:
                validation["violated_principles"].append({
                    "principle": "P001",
                    "issue": "发布未提及文档",
                    "requirement": "文档完整度 100%"
                })
        
        # 4. 检查原则遵守
        if "benchmark" in content.lower() and "Desktop" not in content and "~/Desktop" not in content:
            validation["warnings"].append({
                "type": "benchmark_location",
                "message": "提到 benchmark 但未使用标准路径 ~/Desktop/security-benchmark/",
                "suggestion": "请确认是否使用的是桌面的 benchmark 目录，而不是新建的"
            })
        
        # 5. 查找缺失的仓库路径
        if validation["missing_context"]:
            for item in validation["missing_context"]:
                if item["missing"] in ["local_path", "gitee_repo"]:
                    # 尝试查找可能的路径
                    found_paths = self._search_for_path(item["project"])
                    if found_paths:
                        item["found_paths"] = found_paths
                        item["suggestion"] = f"找到可能的路径：{', '.join(found_paths)}"
        
        # 5. 生成建议
        if validation["missing_context"]:
            validation["suggestions"].append(
                f"发现 {len(validation['missing_context'])} 个项目缺少完整上下文，建议补充路径/仓库/分支信息"
            )
        
        if validation["ambiguous_terms"]:
            validation["suggestions"].append(
                f"发现 {len(validation['ambiguous_terms'])} 个歧义术语，需要确认具体指代"
            )
        
        return validation
    
    def _search_for_path(self, project_name: str) -> List[str]:
        """查找项目可能的路径"""
        found_paths = []
        
        # 搜索模式
        search_patterns = [
            f"~/.openclaw/workspace/*{project_name}*",
            f"~/Desktop/security-benchmark/*{project_name}*",
            f"~/.openclaw/workspace/*{project_name.split('-')[0]}*",
        ]
        
        import subprocess
        for pattern in search_patterns:
            try:
                result = subprocess.run(
                    ["bash", "-c", f"ls -d {pattern} 2>/dev/null"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.stdout.strip():
                    found_paths.extend(result.stdout.strip().split('\n'))
            except:
                pass
        
        return list(set(found_paths))[:5]  # 最多 5 个结果
    
    def print_validation_report(self, validation: Dict):
        """打印验证报告"""
        print("\n" + "="*70)
        print("🔍 上下文验证报告")
        print("="*70)
        
        print(f"\n📅 日期：{validation['date']}")
        
        # 缺失上下文
        if validation["missing_context"]:
            print(f"\n❌ 缺失上下文 ({len(validation['missing_context'])} 项):")
            for item in validation["missing_context"]:
                print(f"   项目：{item['project']}")
                print(f"   缺失：{item['missing']}")
                print(f"   建议值：{item['value']}")
                if "found_paths" in item:
                    print(f"   🔍 找到路径:")
                    for path in item["found_paths"]:
                        print(f"      - {path}")
                if "suggestion" in item and item["suggestion"]:
                    print(f"   💡 {item['suggestion']}")
        else:
            print("\n✅ 上下文完整")
        
        # 歧义术语
        if validation["ambiguous_terms"]:
            print(f"\n⚠️  歧义术语 ({len(validation['ambiguous_terms'])} 项):")
            for item in validation["ambiguous_terms"]:
                print(f"   术语：'{item['term']}'")
                print(f"   标准：{item['standard']}")
                print(f"   正确路径：{item['correct_path']}")
                print(f"   建议：{item['suggestion']}")
        else:
            print("\n✅ 术语清晰")
        
        # 违反原则
        if validation["violated_principles"]:
            print(f"\n⚠️  违反原则 ({len(validation['violated_principles'])} 项):")
            for item in validation["violated_principles"]:
                print(f"   原则：{item['principle']}")
                print(f"   问题：{item['issue']}")
                print(f"   要求：{item['requirement']}")
        else:
            print("\n✅ 原则遵守")
        
        # 警告
        if validation["warnings"]:
            print(f"\n⚠️  警告 ({len(validation['warnings'])} 项):")
            for item in validation["warnings"]:
                print(f"   类型：{item['type']}")
                print(f"   消息：{item['message']}")
                print(f"   建议：{item['suggestion']}")
        
        # 建议
        if validation["suggestions"]:
            print(f"\n💡 建议 ({len(validation['suggestions'])} 条):")
            for sug in validation["suggestions"]:
                print(f"   {sug}")
        
        print("\n" + "="*70)
        
        # 总体评估
        total_issues = (
            len(validation["missing_context"]) +
            len(validation["ambiguous_terms"]) +
            len(validation["violated_principles"])
        )
        
        if total_issues == 0:
            print("✅ 记忆质量优秀，无遗漏！")
        elif total_issues <= 3:
            print(f"⚠️  发现 {total_issues} 个问题，建议补充")
        else:
            print(f"❌ 发现 {total_issues} 个问题，需要改进")
        
        print("="*70)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="上下文验证器")
    parser.add_argument("--date", default="yesterday", help="验证日期")
    parser.add_argument("--file", help="验证指定文件")
    
    args = parser.parse_args()
    
    validator = ContextValidator()
    
    if args.file:
        # 验证指定文件
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"❌ 文件不存在：{file_path}")
            return
        
        content = file_path.read_text(encoding='utf-8')
        validation = validator.validate_memory(content, file_path.stem)
    else:
        # 验证昨天的记忆
        from analyze_memory import MemoryAnalyzer
        analyzer = MemoryAnalyzer()
        analysis = analyzer.analyze_date_range(args.date, args.date)
        
        # 读取记忆文件内容
        date_file = analyzer.memory_dir / f"{args.date}.md" if args.date != "yesterday" else analyzer.memory_dir / f"{(datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')}.md"
        
        if date_file.exists():
            content = date_file.read_text(encoding='utf-8')
            validation = validator.validate_memory(content, args.date)
        else:
            print(f"⚠️  记忆文件不存在：{date_file}")
            return
    
    validator.print_validation_report(validation)


if __name__ == "__main__":
    from datetime import timedelta
    main()
