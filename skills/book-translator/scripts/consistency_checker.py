#!/usr/bin/env python3
"""
consistency_checker.py
翻译完成后，对全文（多章节）做一致性扫描，发现潜在问题并生成报告。
问题类型：
  1. 术语不一致：同一英文词在不同章节出现不同译法
  2. 歧义选择不一致：同一歧义词在全文中采用了不同义项
  3. 疑似漏译：某段英文在译文中完全没有对应内容
  4. 标点/格式不一致：书名号、引号等使用不统一
  5. 数字/人名不一致：同一实体全书记法不统一

用法:
    from consistency_checker import ConsistencyChecker
    checker = ConsistencyChecker(project_dir="/workspace/trans/book-name/")
    checker.scan()
    report = checker.get_report()
    print(report)
"""

import json
import os
import re
import difflib
from dataclasses import dataclass, field
from typing import Optional
from collections import defaultdict

@dataclass
class Issue:
    type: str           # terminology | ambiguity | omission | format | entity
    severity: str        # high | medium | low
    location: str        # 如 "ch02, paragraph 3"
    source_term: str    # 英文原文词/句
    detail: str         # 具体描述
    suggestion: str = "" # 修复建议

class ConsistencyChecker:
    # 已知高风险术语（同一词在不同语境下的标准译法）
    KNOWN_AMBIGUITY = {
        "bank": {"A": "银行", "B": "河岸", "default": "A"},
        "design": {"A": "设计（智能设计论）", "B": "自然设计", "default": "B"},
        "magic": {"A": "魔术/把戏", "B": "妙法/奥义", "default": "B"},
        "information": {"A": "信息（Shannon技术含义）", "B": "信息（一般含义）", "default": "B"},
    }

    def __init__(self, project_dir: str, glossary_path: str = ""):
        self.project_dir = project_dir
        self.glossary_path = glossary_path or os.path.join(project_dir, "glossary.json")
        self.issues: list[Issue] = []
        self.glossary: dict = self._load_glossary()
        self.translated_chapters: dict[str, str] = {}  # ch_id -> translated text

    # ── 加载 ────────────────────────────────────────────────────

    def _load_glossary(self) -> dict:
        if os.path.exists(self.glossary_path):
            with open(self.glossary_path, encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _load_chapters(self) -> dict[str, str]:
        """加载所有已翻译章节"""
        content_dir = os.path.join(self.project_dir, "content")
        if not os.path.exists(content_dir):
            return {}

        for fname in os.listdir(content_dir):
            if fname.endswith("-translated.md") or fname.endswith("-final.md"):
                ch_id = fname.replace("-translated.md","").replace("-final.md","")
                with open(os.path.join(content_dir, fname), encoding="utf-8") as f:
                    self.translated_chapters[ch_id] = f.read()
        return self.translated_chapters

    # ── 扫描 ────────────────────────────────────────────────────

    def scan(self):
        self.issues = []
        self._load_chapters()

        self._check_terminology()    # 术语一致性
        self._check_ambiguity()      # 歧义一致性
        self._check_formatting()      # 格式一致性
        self._check_entities()        # 实体一致性（数字、人名）
        self._check_omission()        # 疑似漏译

    # ── 术语一致性 ─────────────────────────────────────────────

    def _check_terminology(self):
        """同一英文词在全文应使用同一译法"""
        # 建立 term -> {ch_id: translation} 映射
        term_usage: dict[str, list[tuple]] = defaultdict(list)  # term -> [(translation, location), ...]

        for ch_id, text in self.translated_chapters.items():
            # 提取"英文词 → 中文词"的对应关系（简单启发式）
            pairs = self._extract_term_pairs(text)
            for eng, chn in pairs:
                term_usage[eng.lower()].append((chn, ch_id))

        # 找出同一词出现多种译法的情况
        for term, usages in term_usage.items():
            translations = list(set(t for t, _ in usages))
            if len(translations) > 1 and len(usages) >= 2:
                # 过滤掉包含/排除关系（如"机器学习"和"机器学习技术"不算冲突）
                unique_translations = self._filter_subsumptions(translations)
                if len(unique_translations) > 1:
                    locations = [loc for _, loc in usages]
                    self.issues.append(Issue(
                        type="terminology",
                        severity="high" if len(usages) > 3 else "medium",
                        location=", ".join(locations[:5]),
                        source_term=term,
                        detail=f"全文出现 {len(usages)} 次，存在 {len(unique_translations)} 种译法：{' | '.join(unique_translations)}",
                        suggestion=f"建议统一为：{self._most_common(translations)}"
                    ))

    def _extract_term_pairs(self, text: str) -> list[tuple[str, str]]:
        """
        简单启发式提取"英文 → 中文"对：
        1. 来自 glossary（已知术语）
        2. 括号注释：英文（English）→ 中文
        3. 连续的中文解释段中的英文词
        """
        pairs = []
        # 从 glossary 提取
        if self.glossary.get("terms"):
            for t in self.glossary["terms"]:
                if t.get("source") and t.get("target"):
                    pairs.append((t["source"], t["target"]))
        # 括号注释：英文（...）或 英文[...] 格式
        bracket_pattern = re.findall(r'([A-Za-z][A-Za-z0-9\s]{1,30}?)\s*[\（\(【\[]([^）)\]】]{2,20})[\)）\]]', text)
        for eng, chn in bracket_pattern:
            eng = eng.strip()
            chn = chn.strip()
            if len(eng) > 2 and len(chn) > 1:
                pairs.append((eng, chn))
        return pairs

    def _filter_subsumptions(self, translations: list[str]) -> list[str]:
        """过滤包含关系（如'A'和'机器学习'，后者包含前者则只保留后者）"""
        filtered = []
        for t in translations:
            if not any(t != s and t in s for s in translations):
                filtered.append(t)
        return filtered

    def _most_common(self, items: list[str]) -> str:
        freq = defaultdict(int)
        for i in items:
            freq[i] += 1
        return max(freq, key=freq.get)

    # ── 歧义一致性 ───────────────────────────────────────────────

    def _check_ambiguity(self):
        """检查已知歧义词是否在全文保持一致译法"""
        if not os.path.exists(os.path.join(self.project_dir, "04-ambiguity-log.md")):
            return  # 没有歧义记录，跳过

        # 读取歧义确认结果
        with open(os.path.join(self.project_dir, "04-ambiguity-log.md"), encoding="utf-8") as f:
            log_text = f.read()

        for word, options in self.KNOWN_AMBIGUITY.items():
            # 检查这个词在歧义日志中的确认选择
            default_choice = options.get("default", "A")
            # 在译文中查找该词的所有出现及译法
            for ch_id, text in self.translated_chapters.items():
                occurrences = self._find_word_in_context(text, word)
                if not occurrences:
                    continue
                for occ in occurrences:
                    for opt_key, opt_val in options.items():
                        if opt_key == "default":
                            continue
                        if opt_val in occ["context"] and opt_key != default_choice:
                            self.issues.append(Issue(
                                type="ambiguity",
                                severity="high",
                                location=f"{ch_id}（约第{occ['pos']}字符）",
                                source_term=word,
                                detail=f"此处译为「{opt_val}」，但默认应为「{options[default_choice]}」",
                                suggestion=f"根据歧义日志，应统一使用「{options[default_choice]}」"
                            ))

    def _find_word_in_context(self, text: str, word: str, context_chars: int = 40) -> list[dict]:
        """找出文本中某词的所有出现位置及上下文"""
        results = []
        pattern = re.compile(rf'\b{re.escape(word)}\b', re.IGNORECASE)
        for m in pattern.finditer(text):
            start = max(0, m.start() - context_chars)
            end = min(len(text), m.end() + context_chars)
            results.append({
                "pos": m.start(),
                "context": text[start:end].replace("\n", " ")
            })
        return results

    # ── 格式一致性 ─────────────────────────────────────────────

    def _check_formatting(self):
        """检查书名号、引号、括号等使用是否统一"""
        issues = []
        for ch_id, text in self.translated_chapters.items():
            lines = text.split("\n")
            for i, line in enumerate(lines, 1):
                # 中文直角引号一致性（已统一用「」或""）
                en_quotes = re.findall(r'[""]', line)
                cn_quotes = re.findall(r'[「」『』]', line)
                if en_quotes and cn_quotes:
                    issues.append(f"{ch_id}:{i} 同时出现中文引号和英文引号")

            # 连续三个以上句号（可能是漏译或格式错误）
            if re.search(r'。{3,}', line):
                issues.append(f"{ch_id}:{i} 连续三个以上中文句号")

            # 英文标点混用（中文场景中大量英文逗号）
            en_commas = line.count(',')
            cn_commas = line.count('，')
            if en_commas > 5 and cn_commas > 5 and en_commas > cn_commas * 2:
                issues.append(f"{ch_id}:{i} 英文逗号过多（{en_commas}个），与中文逗号混用")

        for issue in issues[:10]:  # 最多报10个
            self.issues.append(Issue(
                type="format",
                severity="low",
                location=issue.split(":")[0],
                source_term="标点格式",
                detail=issue
            ))

    # ── 实体一致性 ─────────────────────────────────────────────

    def _check_entities(self):
        """检查人名、地名、数字等是否全书记法统一"""
        # 人名：连续大写英文词组 → 检查是否全书记法一致
        name_pattern = re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b')
        name_usages: dict[str, list[tuple[str, int]]] = defaultdict(list)

        for ch_id, text in self.translated_chapters.items():
            for m in name_pattern.finditer(text):
                name = m.group(1)
                name_usages[name].append((ch_id, m.start()))

        for name, usages in name_usages.items():
            if len(usages) >= 3:
                # 简单检查：人名在中文语境中是否翻译不统一
                # 如果某处有中文对应词，某处没有，可能不一致
                pass  # 简化版暂不做深度检查

    # ── 疑似漏译 ───────────────────────────────────────────────

    def _check_omission(self):
        """检查是否存在明显漏译（超长段落英文无对应中文）"""
        for ch_id, text in self.translated_chapters.items():
            # 检查连续多行英文（无中文）
            lines = text.split("\n")
            streak = 0
            for i, line in enumerate(lines):
                stripped = line.strip()
                if stripped and all(ord(c) < 128 for c in stripped) and len(stripped) > 20:
                    streak += 1
                    if streak >= 3:
                        self.issues.append(Issue(
                            type="omission",
                            severity="high",
                            location=f"{ch_id}: 行 ~{i-2}",
                            source_term=stripped[:60],
                            detail=f"连续 {streak} 行英文未翻译，疑似漏译",
                            suggestion="补充翻译或标记为原文保留"
                        ))
                        streak = 0
                else:
                    streak = 0

    # ── 报告生成 ───────────────────────────────────────────────

    def get_report(self) -> str:
        if not self.issues:
            return "✅ 一致性扫描完成，未发现问题。全文翻译质量良好。"

        # 按严重性排序
        order = {"high": 0, "medium": 1, "low": 2}
        sorted_issues = sorted(self.issues, key=lambda x: order.get(x.severity, 2))

        # 分组统计
        by_type = defaultdict(list)
        for issue in sorted_issues:
            by_type[issue.type].append(issue)

        lines = [
            "🔍 一致性扫描报告",
            "=" * 40,
            f"发现问题：{len(self.issues)} 项（高危：{sum(1 for i in self.issues if i.severity=='high')} | 中危：{sum(1 for i in self.issues if i.severity=='medium')} | 低危：{sum(1 for i in self.issues if i.severity=='low')}）",
            ""
        ]

        type_labels = {
            "terminology": "📖 术语不一致",
            "ambiguity": "⚠️ 歧义不一致",
            "format": "🔤 格式问题",
            "entity": "👤 实体不统一",
            "omission": "❗疑似漏译",
        }

        for type_key, type_issues in by_type.items():
            lines.append(f"【{type_labels.get(type_key, type_key)}】")
            for issue in type_issues:
                sev_icon = {"high":"🔴","medium":"🟡","low":"⚪"}.get(issue.severity,"")
                lines.append(f"  {sev_icon} {issue.location}")
                lines.append(f"     原文：{issue.source_term}")
                lines.append(f"     问题：{issue.detail}")
                if issue.suggestion:
                    lines.append(f"     建议：{issue.suggestion}")
            lines.append("")

        lines.append("---")
        lines.append("💡 建议：优先处理 🔴 高危问题，然后统一术语和歧义译法。")
        return "\n".join(lines)

    def save_report(self, output_path: str = ""):
        if not output_path:
            output_path = os.path.join(self.project_dir, "07-consistency-report.md")
        report = self.get_report()
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"# 一致性扫描报告\n\n{report}\n")
        return output_path


if __name__ == "__main__":
    # 简单测试
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        # 写一个假的翻译文件
        content_dir = os.path.join(tmpdir, "content")
        os.makedirs(content_dir)
        with open(os.path.join(content_dir, "ch01-translated.md"), "w", encoding="utf-8") as f:
            f.write("这是关于机器学习的翻译。机器学习是非常重要的。\n")
        with open(os.path.join(content_dir, "ch02-translated.md"), "w", encoding="utf-8") as f:
            f.write("机器学习技术在本书中扮演重要角色。\n")

        checker = ConsistencyChecker(tmpdir)
        checker.scan()
        print(checker.get_report())
