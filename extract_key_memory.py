#!/usr/bin/env python3
"""
Key Memory Extractor - 关键记忆提取器

从记忆文件中提取关键项目习惯，生成记忆卡片
"""

import os
import re
import json
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Set


class KeyMemoryExtractor:
    """关键记忆提取器"""
    
    # 配置常量
    MAX_CARDS = 30  # 最多保留 30 张卡片 (约 1 个月)
    MIN_CARDS = 7   # 最少保留 7 张 (1 周)
    CLEANUP_THRESHOLD = 35  # 超过 35 张时触发清理
    
    def __init__(self, workspace: str = "~/.openclaw/workspace"):
        self.workspace = Path(workspace).expanduser()
        self.memory_dir = self.workspace / "memory"
        self.memory_file = self.workspace / "MEMORY.md"
        self.output_dir = self.workspace / "skills" / "key-memory-extractor" / "memory_cards"
        self.stats_dir = self.workspace / "skills" / "key-memory-extractor" / "stats"
        self.state_file = self.workspace / "memory" / "key-memory-state.json"  # 定时状态
        
        # 确保输出目录存在
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.stats_dir.mkdir(parents=True, exist_ok=True)
        
        # 项目映射
        self.projects = self._load_project_map()
        
        # 加载状态
        self.state = self._load_state()
    
    def _load_state(self) -> Dict:
        """加载定时任务状态"""
        if self.state_file.exists():
            with open(self.state_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "last_run": None,
            "total_runs": 0,
            "cards_created": 0,
            "cards_cleaned": 0,
            "last_cleanup": None
        }
    
    def _save_state(self):
        """保存定时任务状态"""
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(self.state, f, indent=2, ensure_ascii=False)
    
    def _cleanup_old_cards(self):
        """清理旧卡片，保留最近 MAX_CARDS 张"""
        cards = list(self.output_dir.glob("*.md"))
        if len(cards) <= self.CLEANUP_THRESHOLD:
            return 0
        
        # 按日期排序
        cards_with_date = []
        for card in cards:
            try:
                date_str = card.stem  # 文件名不含扩展名
                date = datetime.strptime(date_str, "%Y-%m-%d")
                cards_with_date.append((date, card))
            except:
                continue
        
        cards_with_date.sort(key=lambda x: x[0], reverse=True)  # 新的在前
        
        # 删除超出 MAX_CARDS 的旧卡片
        to_delete = cards_with_date[self.MAX_CARDS:]
        for _, card_path in to_delete:
            card_path.unlink()
            print(f"  🗑️  删除旧卡片：{card_path.name}")
        
        deleted_count = len(to_delete)
        if deleted_count > 0:
            self.state["cards_cleaned"] += deleted_count
            self.state["last_cleanup"] = datetime.now().isoformat()
            self._save_state()
            print(f"✅ 清理完成：删除 {deleted_count} 张旧卡片，保留 {self.MAX_CARDS} 张")
        
        return deleted_count
    
    def _load_project_map(self) -> List[Dict]:
        """加载项目映射"""
        default_projects = [
            {
                "name": "agent-security-skill-scanner",
                "gitee": "caidongyun/agent-security-skill-scanner",
                "github": "caidongyun/agent-security-skill-scanner",
                "local": "~/.openclaw/workspace/agent-security-skill-scanner-master/"
            },
            {
                "name": "research-orchestrator",
                "gitee": None,
                "github": None,
                "local": "~/.openclaw/workspace/ai-work/skills/research-orchestrator/"
            },
            {
                "name": "supply-chain-defender",
                "gitee": None,
                "github": None,
                "local": "~/.openclaw/workspace/ai-work/projects/supply-chain-defender/"
            }
        ]
        return default_projects
    
    def extract_date(self, date_str: str = "yesterday") -> Dict:
        """提取指定日期的记忆"""
        # 解析日期
        if date_str == "yesterday":
            target_date = datetime.now() - timedelta(days=1)
        elif date_str == "today":
            target_date = datetime.now()
        else:
            target_date = datetime.strptime(date_str, "%Y-%m-%d")
        
        date_file = self.memory_dir / f"{target_date.strftime('%Y-%m-%d')}.md"
        
        # 读取记忆文件
        if not date_file.exists():
            print(f"⚠️  记忆文件不存在：{date_file}")
            return self._empty_card(target_date)
        
        content = date_file.read_text()
        
        # 提取关键信息
        card = {
            "date": target_date.strftime("%Y-%m-%d"),
            "projects": self._extract_projects(content),
            "completed": self._extract_completed(content),
            "in_progress": self._extract_in_progress(content),
            "decisions": self._extract_decisions(content),
            "habits": self._extract_habits(content),
            "stats": self._update_stats(content)
        }
        
        return card
    
    def _extract_projects(self, content: str) -> List[Dict]:
        """提取项目信息"""
        projects = []
        
        # 查找提到的项目
        for proj in self.projects:
            if proj["name"].lower() in content.lower():
                projects.append(proj)
        
        return projects
    
    def _extract_completed(self, content: str) -> List[str]:
        """提取完成事项"""
        completed = []
        
        # 匹配完成标记
        patterns = [
            r'✅.*?([^\n]+)',
            r'已完成.*?([^\n]+)',
            r'完成.*?([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            completed.extend([m.strip() for m in matches])
        
        return completed[:10]  # 最多 10 条
    
    def _extract_in_progress(self, content: str) -> List[str]:
        """提取进行中事项"""
        in_progress = []
        
        patterns = [
            r'🔴.*?([^\n]+)',
            r'进行中.*?([^\n]+)',
            r'待.*?([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            in_progress.extend([m.strip() for m in matches])
        
        return in_progress[:10]
    
    def _extract_decisions(self, content: str) -> List[str]:
        """提取关键决策"""
        decisions = []
        
        patterns = [
            r'目标.*?:.*?([^\n]+)',
            r'决策.*?:.*?([^\n]+)',
            r'关键.*?:.*?([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            decisions.extend([m.strip() for m in matches])
        
        return decisions[:10]
    
    def _extract_habits(self, content: str) -> List[str]:
        """提取习惯偏好"""
        habits = []
        
        patterns = [
            r'喜欢.*?([^\n]+)',
            r'偏好.*?([^\n]+)',
            r'习惯.*?([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            habits.extend([m.strip() for m in matches])
        
        return habits[:5]
    
    def _update_stats(self, content: str) -> Dict:
        """更新统计"""
        stats_file = self.stats_dir / "habits.json"
        
        # 加载现有统计
        if stats_file.exists():
            with open(stats_file, 'r') as f:
                stats = json.load(f)
        else:
            stats = {"keywords": {}, "projects": {}}
        
        # 更新关键词统计
        keywords = ["完成", "进行中", "关键", "决策", "习惯", "偏好"]
        for kw in keywords:
            count = content.lower().count(kw.lower())
            if count > 0:
                stats["keywords"][kw] = stats["keywords"].get(kw, 0) + count
        
        # 保存统计
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2, ensure_ascii=False)
        
        return stats
    
    def _empty_card(self, date: datetime) -> Dict:
        """空记忆卡片"""
        return {
            "date": date.strftime("%Y-%m-%d"),
            "projects": [],
            "completed": [],
            "in_progress": [],
            "decisions": [],
            "habits": [],
            "stats": {}
        }
    
    def generate_card(self, card: Dict) -> str:
        """生成记忆卡片"""
        lines = [
            f"# 关键记忆卡片 - {card['date']}",
            "",
            "## 📁 活跃项目",
            ""
        ]
        
        if card["projects"]:
            lines.append("| 项目 | Gitee | GitHub | 本地路径 |")
            lines.append("|------|-------|--------|---------|")
            for proj in card["projects"]:
                gitee = proj.get("gitee", "-") or "-"
                github = proj.get("github", "-") or "-"
                local = proj.get("local", "-")
                lines.append(f"| {proj['name']} | {gitee} | {github} | {local} |")
        else:
            lines.append("无活跃项目")
        
        lines.extend(["", "## ✅ 完成事项", ""])
        if card["completed"]:
            for item in card["completed"]:
                lines.append(f"- {item}")
        else:
            lines.append("无")
        
        lines.extend(["", "## 🔴 进行中", ""])
        if card["in_progress"]:
            for item in card["in_progress"]:
                lines.append(f"- {item}")
        else:
            lines.append("无")
        
        lines.extend(["", "## 💡 关键决策", ""])
        if card["decisions"]:
            for item in card["decisions"]:
                lines.append(f"- {item}")
        else:
            lines.append("无")
        
        lines.extend(["", "## 📝 习惯偏好", ""])
        if card["habits"]:
            for item in card["habits"]:
                lines.append(f"- {item}")
        else:
            lines.append("无")
        
        lines.extend(["", "---", f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}"])
        
        return "\n".join(lines)
    
    def save_card(self, card: Dict):
        """保存记忆卡片"""
        output_file = self.output_dir / f"{card['date']}.md"
        content = self.generate_card(card)
        output_file.write_text(content, encoding='utf-8')
        print(f"✅ 记忆卡片已保存：{output_file}")
    
    def run_daily(self):
        """每日运行"""
        print("🔍 提取昨天记忆...")
        card = self.extract_date("yesterday")
        self.save_card(card)
        
        # 更新状态
        self.state["last_run"] = datetime.now().isoformat()
        self.state["total_runs"] += 1
        self.state["cards_created"] += 1
        self._save_state()
        
        # 检查并清理旧卡片
        print("\n🗑️  检查卡片数量...")
        card_count = len(list(self.output_dir.glob("*.md")))
        print(f"  当前卡片数：{card_count}")
        print(f"  限制：{self.MAX_CARDS} 张 (超过 {self.CLEANUP_THRESHOLD} 张时清理)")
        
        if card_count > self.CLEANUP_THRESHOLD:
            self._cleanup_old_cards()
        
        print("\n📊 统计摘要:")
        print(f"  完成事项：{len(card['completed'])}")
        print(f"  进行中：{len(card['in_progress'])}")
        print(f"  关键决策：{len(card['decisions'])}")
        print(f"\n📈 累计统计:")
        print(f"  总运行次数：{self.state['total_runs']}")
        print(f"  创建卡片：{self.state['cards_created']}")
        print(f"  清理卡片：{self.state['cards_cleaned']}")
        print(f"  上次清理：{self.state.get('last_cleanup', '无')}")
        
        return card


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="关键记忆提取器")
    parser.add_argument("--date", default="yesterday", help="日期 (yesterday/today/YYYY-MM-DD)")
    parser.add_argument("--daily", action="store_true", help="每日模式")
    parser.add_argument("--card", action="store_true", help="生成记忆卡片")
    parser.add_argument("--status", action="store_true", help="显示状态")
    parser.add_argument("--cleanup", action="store_true", help="手动清理旧卡片")
    parser.add_argument("--analyze", action="store_true", help="分析记忆质量")
    parser.add_argument("--start", default="yesterday", help="分析开始日期")
    parser.add_argument("--end", default="today", help="分析结束日期")
    parser.add_argument("--validate", action="store_true", help="验证上下文完整性")
    
    args = parser.parse_args()
    
    extractor = KeyMemoryExtractor()
    
    if args.status:
        print("📊 关键记忆提取器状态")
        print("="*60)
        print(f"  总运行次数：{extractor.state['total_runs']}")
        print(f"  创建卡片：{extractor.state['cards_created']}")
        print(f"  清理卡片：{extractor.state['cards_cleaned']}")
        print(f"  上次运行：{extractor.state.get('last_run', '无')}")
        print(f"  上次清理：{extractor.state.get('last_cleanup', '无')}")
        
        card_count = len(list(extractor.output_dir.glob("*.md")))
        print(f"\n  当前卡片数：{card_count}")
        print(f"  限制：{extractor.MAX_CARDS} 张")
        print(f"  清理阈值：{extractor.CLEANUP_THRESHOLD} 张")
        return
    
    if args.cleanup:
        print("🗑️  手动清理旧卡片...")
        deleted = extractor._cleanup_old_cards()
        if deleted == 0:
            print(f"✅ 无需清理 (当前 {len(list(extractor.output_dir.glob('*.md')))} 张，阈值 {extractor.CLEANUP_THRESHOLD})")
        return
    
    if args.analyze:
        from analyze_memory import MemoryAnalyzer
        analyzer = MemoryAnalyzer()
        print(f"🔍 分析记忆：{args.start} ~ {args.end}")
        analysis = analyzer.analyze_date_range(args.start, args.end)
        analyzer.print_report(analysis)
        return
    
    if args.validate:
        from context_validator import ContextValidator
        validator = ContextValidator()
        
        # 读取记忆文件
        from datetime import timedelta
        if args.start == "yesterday":
            date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            date = args.start
        
        date_file = extractor.memory_dir / f"{date}.md"
        if date_file.exists():
            content = date_file.read_text(encoding='utf-8')
            validation = validator.validate_memory(content, date)
            validator.print_validation_report(validation)
        else:
            print(f"⚠️  记忆文件不存在：{date_file}")
        return
    
    if args.daily:
        extractor.run_daily()
    else:
        card = extractor.extract_date(args.date)
        if args.card:
            extractor.save_card(card)
            print("\n" + "="*60)
            print(extractor.generate_card(card))
        else:
            print(json.dumps(card, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
