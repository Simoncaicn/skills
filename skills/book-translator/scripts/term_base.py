#!/usr/bin/env python3
"""
term_base.py
跨翻译持久术语库管理。
存储路径：~/.book-translator/terms.json
"""

import os
import json
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Optional


TERM_DIR = os.path.expanduser("~/.book-translator")
TERM_FILE = os.path.join(TERM_DIR, "terms.json")


@dataclass
class TermEntry:
    source: str          # 英文原文
    zh: str               # 中文译法
    source_type: str = "auto"   # auto / user / confirmed
    context: str = ""           # 适用场景备注
    confirmed: bool = False     # 是否经 Simon 确认
    updated_at: str = ""         # ISO 日期


class TermBase:
    """
    读写 ~/.book-translator/terms.json
    提供：查找、新增、编辑距离建议、手动合并确认
    """

    def __init__(self, path: Optional[str] = None):
        self.path = path or TERM_FILE
        self._ensure_file()

    def _ensure_file(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if not os.path.exists(self.path):
            self._write({"version": 1, "last_updated": "", "entries": {}})

    def _read(self) -> dict:
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: dict):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── 核心 API ─────────────────────────────────────────

    def lookup(self, term: str) -> Optional[TermEntry]:
        """精确查找已有译法。"""
        data = self._read()
        entry = data.get("entries", {}).get(term)
        if entry:
            return TermEntry(source=term, **entry)
        return None

    def add(self, term: str, zh: str, source_type: str = "user",
            context: str = "", confirmed: bool = False) -> TermEntry:
        """新增或更新术语。"""
        data = self._read()
        entry = {
            "zh": zh,
            "source_type": source_type,
            "context": context,
            "confirmed": confirmed,
            "updated_at": self._today(),
        }
        data["entries"][term] = entry
        data["last_updated"] = self._today()
        self._write(data)
        return TermEntry(source=term, **entry)

    def confirm(self, term: str) -> bool:
        """确认一条术语（Simon 确认后调用）。"""
        data = self._read()
        if term in data["entries"]:
            data["entries"][term]["confirmed"] = True
            data["entries"][term]["updated_at"] = self._today()
            self._write(data)
            return True
        return False

    def similar_terms(self, term: str, threshold: float = 0.7) -> list[tuple[str, float]]:
        """
        找与 term 编辑距离相近的已有术语（用于合并提醒）。
        返回 [(相似词, 相似度分数), ...]，按分数降序。
        """
        data = self._read()
        candidates = list(data["entries"].keys())
        scored = []
        for candidate in candidates:
            score = self._jaro_similarity(term.lower(), candidate.lower())
            if score >= threshold:
                scored.append((candidate, round(score, 3)))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def merge_if_confirmed(self, new_terms: dict[str, str]) -> dict[str, str]:
        """
        对于 new_terms 里的每条术语，检查是否有相似已有术语：
        - 有相似（≥0.75）→ 视为"待确认"，不自动合并，返回原始 new_terms 中的译法
        - 无相似 → 直接追加到词库
        返回：{term: suggested_translation}，其中待确认项会带上特殊标记
        """
        data = self._read()
        results = {}
        for term, zh in new_terms.items():
            if term in data["entries"]:
                # 已有，直接取已有译法
                results[term] = data["entries"][term]["zh"]
            else:
                sims = self.similar_terms(term, threshold=0.75)
                if sims:
                    # 有相似，但不自动合并，保留新译法，标记需要确认
                    results[f"⚠️NEEDS_CONFIRM:{term}"] = zh
                    results[term] = zh
                else:
                    self.add(term, zh, source_type="auto")
                    results[term] = zh
        return results

    def export(self) -> dict:
        return self._read()

    def stats(self) -> dict:
        data = self._read()
        entries = data.get("entries", {})
        confirmed = sum(1 for e in entries.values() if e.get("confirmed"))
        return {
            "total": len(entries),
            "confirmed": confirmed,
            "last_updated": data.get("last_updated", ""),
        }

    # ── 辅助 ─────────────────────────────────────────────

    @staticmethod
    def _today() -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d")

    @staticmethod
    def _jaro_similarity(s1: str, s2: str) -> float:
        """
        Jaro-Winkler 相似度算法的简化版（仅 Jaro）。
        用于快速判断两个字符串是否高度相似。
        """
        if s1 == s2:
            return 1.0
        len1, len2 = len(s1), len(s2)
        if len1 == 0 or len2 == 0:
            return 0.0
        match_dist = max(len1, len2) // 2 - 1
        if match_dist < 0:
            match_dist = 0

        s1_matches = [False] * len1
        s2_matches = [False] * len2
        matches = 0
        transpositions = 0

        for i in range(len1):
            start = max(0, i - match_dist)
            end = min(i + match_dist + 1, len2)
            for j in range(start, end):
                if s2_matches[j] or s1[i] != s2[j]:
                    continue
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break

        if matches == 0:
            return 0.0

        k = 0
        for i in range(len1):
            if not s1_matches[i]:
                continue
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1

        return (matches / len1 + matches / len2 +
                (matches - transpositions / 2) / matches) / 3


if __name__ == "__main__":
    import sys, json

    tb = TermBase()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"

    if cmd == "stats":
        print(json.dumps(tb.stats(), ensure_ascii=False, indent=2))
    elif cmd == "lookup" and len(sys.argv) > 2:
        result = tb.lookup(sys.argv[2])
        print(json.dumps(asdict(result) if result else None, ensure_ascii=False, indent=2))
    elif cmd == "similar" and len(sys.argv) > 2:
        print(json.dumps(tb.similar_terms(sys.argv[2]), ensure_ascii=False, indent=2))
    elif cmd == "add" and len(sys.argv) > 4:
        print(json.dumps(asdict(tb.add(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "user")), ensure_ascii=False))
    else:
        print("Usage: term_base.py stats | lookup <term> | similar <term> | add <term> <zh> [source]")
