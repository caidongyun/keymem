#!/usr/bin/env python3
"""
记忆分析器 - 评估记忆质量和有效性

功能:
1. 分析昨天到今天的记忆
2. 评估信息有效性 (重复/冲突/价值)
3. 生成质量报告
4. 提供清理建议
"""

import os
import re
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Set, Tuple
from collections import Counter


class MemoryAnalyzer:
    """记忆分析器"""
    
    def __init__(self, workspace: str = "~/.openclaw/workspace"):
        self.workspace = Path(workspace).expanduser()
        self.memory_dir = self.workspace / "memory"
        self.memory_file = self.workspace / "MEMORY.md"
        self.cards_dir = self.workspace / "skills" / "key-memory-extractor" / "memory_cards"
        self.analysis_file = self.workspace / "memory" / "memory-analysis.json"
    
    def analyze_date_range(self, start_date: str = "yesterday", end_date: str = "today") -> Dict:
        """分析日期范围内的记忆"""
        # 解析日期
        if start_date == "yesterday":
            start = datetime.now() - timedelta(days=1)
        else:
            start = datetime.strptime(start_date, "%Y-%m-%d")
        
        if end_date == "today":
            end = datetime.now()
        else:
            end = datetime.strptime(end_date, "%Y-%m-%d")
        
        # 收集记忆文件
        memory_files = []
        current = start
        while current <= end:
            date_str = current.strftime("%Y-%m-%d")
            file_path = self.memory_dir / f"{date_str}.md"
            if file_path.exists():
                memory_files.append((date_str, file_path))
            current += timedelta(days=1)
        
        if not memory_files:
            return self._empty_analysis()
        
        # 分析内容
        analysis = {
            "date_range": f"{start.strftime('%Y-%m-%d')} ~ {end.strftime('%Y-%m-%d')}",
            "files_analyzed": len(memory_files),
            "total_content_length": 0,
            "keywords": Counter(),
            "projects_mentioned": Counter(),
            "completed_items": [],
            "in_progress_items": [],
            "decisions": [],
            "duplicates": [],
            "quality_score": 0,
            "recommendations": []
        }
        
        all_content = []
        for date_str, file_path in memory_files:
            content = file_path.read_text(encoding='utf-8')
            all_content.append((date_str, content))
            analysis["total_content_length"] += len(content)
            
            # 提取关键词
            analysis["keywords"].update(self._extract_keywords(content))
            
            # 提取项目
            analysis["projects_mentioned"].update(self._extract_projects(content))
            
            # 提取完成事项
            completed = self._extract_completed(content)
            for item in completed:
                analysis["completed_items"].append({"date": date_str, "content": item})
            
            # 提取进行中
            in_progress = self._extract_in_progress(content)
            for item in in_progress:
                analysis["in_progress_items"].append({"date": date_str, "content": item})
        
        # 检测重复
        analysis["duplicates"] = self._find_duplicates(analysis["completed_items"])
        
        # 评估质量
        analysis["quality_score"] = self._calculate_quality_score(analysis)
        
        # 生成建议
        analysis["recommendations"] = self._generate_recommendations(analysis)
        
        # 保存分析结果
        self._save_analysis(analysis)
        
        return analysis
    
    def _extract_keywords(self, content: str) -> List[str]:
        """提取关键词"""
        keywords = []
        important_words = ["完成", "进行中", "关键", "决策", "目标", "性能", "优化", "发布", "测试", "基准"]
        for word in important_words:
            count = content.lower().count(word.lower())
            if count > 0:
                keywords.extend([word] * count)
        return keywords
    
    def _extract_projects(self, content: str) -> List[str]:
        """提取项目名称"""
        projects = []
        project_names = ["v5.8.0", "v5.7.0", "scanner", "benchmark", "ROS", "research-orchestrator", 
                        "supply-chain", "key-memory", "skill-detect"]
        for name in project_names:
            if name.lower() in content.lower():
                projects.append(name)
        return projects
    
    def _extract_completed(self, content: str) -> List[str]:
        """提取完成事项"""
        completed = []
        patterns = [r'✅.*?([^\n]+)', r'已完成.*?([^\n]+)', r'完成.*?([^\n]+)']
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            completed.extend([m.strip() for m in matches if len(m.strip()) > 5])
        return completed
    
    def _extract_in_progress(self, content: str) -> List[str]:
        """提取进行中事项"""
        in_progress = []
        patterns = [r'🔴.*?([^\n]+)', r'进行中.*?([^\n]+)', r'待.*?([^\n]+)']
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            in_progress.extend([m.strip() for m in matches if len(m.strip()) > 5])
        return in_progress
    
    def _find_duplicates(self, items: List[Dict]) -> List[Dict]:
        """查找重复项"""
        seen = {}
        duplicates = []
        
        for item in items:
            content = item["content"].lower()
            # 简化内容用于比较
            simplified = re.sub(r'[^\w\u4e00-\u9fff]', '', content)[:50]
            
            if simplified in seen:
                duplicates.append({
                    "original_date": seen[simplified],
                    "duplicate_date": item["date"],
                    "content": item["content"]
                })
            else:
                seen[simplified] = item["date"]
        
        return duplicates
    
    def _calculate_quality_score(self, analysis: Dict) -> int:
        """计算质量分数 (0-100)"""
        score = 50  # 基础分
        
        # 有具体内容 +10
        if analysis["total_content_length"] > 1000:
            score += 10
        
        # 有完成事项 +10
        if len(analysis["completed_items"]) > 0:
            score += 10
        
        # 有关键词多样性 +10
        if len(analysis["keywords"]) > 5:
            score += 10
        
        # 有项目上下文 +10
        if len(analysis["projects_mentioned"]) > 0:
            score += 10
        
        # 重复项扣分
        score -= min(len(analysis["duplicates"]) * 5, 20)
        
        return max(0, min(100, score))
    
    def _generate_recommendations(self, analysis: Dict) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        # 重复项过多
        if len(analysis["duplicates"]) > 3:
            recommendations.append(f"⚠️ 发现 {len(analysis['duplicates'])} 条重复记录，建议去重")
        
        # 内容太少
        if analysis["total_content_length"] < 500:
            recommendations.append("📝 记忆内容较少，建议增加关键决策和上下文")
        
        # 缺少项目信息
        if len(analysis["projects_mentioned"]) == 0:
            recommendations.append("📁 未提及具体项目，建议记录项目名称和路径")
        
        # 缺少完成事项
        if len(analysis["completed_items"]) == 0:
            recommendations.append("✅ 缺少完成事项记录，建议每日总结")
        
        # 质量评分低
        if analysis["quality_score"] < 60:
            recommendations.append(f"📊 记忆质量评分较低 ({analysis['quality_score']}/100)，需要改进")
        
        if not recommendations:
            recommendations.append("✅ 记忆质量良好，继续保持！")
        
        return recommendations
    
    def _empty_analysis(self) -> Dict:
        """空分析结果"""
        return {
            "date_range": "N/A",
            "files_analyzed": 0,
            "total_content_length": 0,
            "keywords": {},
            "projects_mentioned": {},
            "completed_items": [],
            "in_progress_items": [],
            "decisions": [],
            "duplicates": [],
            "quality_score": 0,
            "recommendations": ["⚠️ 未找到记忆文件"]
        }
    
    def _save_analysis(self, analysis: Dict):
        """保存分析结果"""
        # 转换 Counter 为 dict
        analysis["keywords"] = dict(analysis["keywords"].most_common(10))
        analysis["projects_mentioned"] = dict(analysis["projects_mentioned"].most_common(10))
        
        with open(self.analysis_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
        
        print(f"✅ 分析结果已保存：{self.analysis_file}")
    
    def print_report(self, analysis: Dict):
        """打印分析报告"""
        print("\n" + "="*70)
        print("📊 记忆质量分析报告")
        print("="*70)
        
        print(f"\n📅 日期范围：{analysis['date_range']}")
        print(f"📁 分析文件：{analysis['files_analyzed']} 个")
        print(f"📝 总内容量：{analysis['total_content_length']:,} 字符")
        
        print(f"\n📊 质量评分：{analysis['quality_score']}/100")
        if analysis['quality_score'] >= 80:
            print("   等级：✅ 优秀")
        elif analysis['quality_score'] >= 60:
            print("   等级：✅ 良好")
        elif analysis['quality_score'] >= 40:
            print("   等级：⚠️ 需改进")
        else:
            print("   等级：❌ 较差")
        
        print(f"\n🔑 高频关键词:")
        for kw, count in list(analysis['keywords'].items())[:5]:
            print(f"   {kw}: {count}次")
        
        print(f"\n📁 提及项目:")
        for proj, count in list(analysis['projects_mentioned'].items())[:5]:
            print(f"   {proj}: {count}次")
        
        print(f"\n✅ 完成事项：{len(analysis['completed_items'])} 条")
        for item in analysis['completed_items'][:5]:
            print(f"   [{item['date']}] {item['content'][:50]}...")
        
        print(f"\n🔴 进行中：{len(analysis['in_progress_items'])} 条")
        for item in analysis['in_progress_items'][:3]:
            print(f"   [{item['date']}] {item['content'][:50]}...")
        
        if analysis['duplicates']:
            print(f"\n⚠️ 重复记录：{len(analysis['duplicates'])} 条")
            for dup in analysis['duplicates'][:3]:
                print(f"   {dup['original_date']} → {dup['duplicate_date']}: {dup['content'][:40]}...")
        
        print(f"\n💡 改进建议:")
        for rec in analysis['recommendations']:
            print(f"   {rec}")
        
        print("\n" + "="*70)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="记忆分析器")
    parser.add_argument("--start", default="yesterday", help="开始日期")
    parser.add_argument("--end", default="today", help="结束日期")
    parser.add_argument("--save", action="store_true", help="保存分析结果")
    
    args = parser.parse_args()
    
    analyzer = MemoryAnalyzer()
    
    print(f"🔍 分析记忆：{args.start} ~ {args.end}")
    analysis = analyzer.analyze_date_range(args.start, args.end)
    
    analyzer.print_report(analysis)
    
    if args.save:
        print(f"\n✅ 分析已保存到：{analyzer.analysis_file}")


if __name__ == "__main__":
    main()
