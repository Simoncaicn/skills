#!/usr/bin/env python3
"""
progress_tracker.py
分章节翻译进度追踪器。
记录每章的翻译状态：pending / translating / review / done / skipped
支持断点续翻，自动跳过已完成章节。
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import Optional

TRACKER_FILE = "progress.json"

@dataclass
class ChapterProgress:
    id: str
    title: str
    order: int
    status: str = "pending"      # pending | translating | review | done | skipped
    translated_file: str = ""    # 已翻译文件路径
    word_count: int = 0
    ambiguity_count: int = 0
    ambiguity_confirmed: bool = False
    notes: str = ""
    started_at: str = ""
    finished_at: str = ""

class ProgressTracker:
    """
    用法:
        tracker = ProgressTracker("/workspace/trans/book-name/")
        tracker.init(chapters)           # 初始化（仅首次或重新开始）
        tracker.start_chapter("ch01")    # 开始翻第1章
        tracker.done_chapter("ch01")     # 标记完成
        tracker.skip_chapter("ch02")    # 跳过某章
        remaining = tracker.get_pending()  # 获取未完成章节
    """

    def __init__(self, project_dir: str):
        self.project_dir = project_dir
        self.tracker_path = os.path.join(project_dir, TRACKER_FILE)
        self._chapters: dict[str, ChapterProgress] = {}
        self._loaded = False

    def _ensure_loaded(self):
        if not self._loaded:
            self.load()

    # ── 初始化 / 加载 ──────────────────────────────────────────

    def init(self, chapters: list[dict], resume: bool = True):
        """
        chapters: [{id, title, order}, ...]
        resume=True: 读取已有 tracker，继续进度
        resume=False: 重置，所有章节回到 pending
        """
        if resume and os.path.exists(self.tracker_path):
            self.load()
            return

        self._chapters = {}
        for ch in chapters:
            self._chapters[ch["id"]] = ChapterProgress(
                id=ch["id"],
                title=ch["title"],
                order=ch["order"],
            )
        self.save()

    def load(self):
        if not os.path.exists(self.tracker_path):
            return
        with open(self.tracker_path) as f:
            raw = json.load(f)
        self._chapters = {k: ChapterProgress(**v) for k, v in raw["chapters"].items()}
        self._loaded = True

    def save(self):
        data = {
            "chapters": {k: asdict(v) for k, v in self._chapters.items()},
        }
        os.makedirs(self.project_dir, exist_ok=True)
        with open(self.tracker_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── 状态操作 ────────────────────────────────────────────────

    def start_chapter(self, ch_id: str, notes: str = ""):
        self._ensure_loaded()
        if ch_id not in self._chapters:
            raise ValueError(f"Unknown chapter: {ch_id}")
        from datetime import datetime
        self._chapters[ch_id].status = "translating"
        self._chapters[ch_id].started_at = datetime.now().isoformat()
        if notes:
            self._chapters[ch_id].notes = notes
        self.save()

    def mark_review(self, ch_id: str, translated_file: str, word_count: int = 0, ambiguity_count: int = 0):
        self._ensure_loaded()
        self._chapters[ch_id].status = "review"
        self._chapters[ch_id].translated_file = translated_file
        self._chapters[ch_id].word_count = word_count
        self._chapters[ch_id].ambiguity_count = ambiguity_count
        self.save()

    def done_chapter(self, ch_id: str):
        self._ensure_loaded()
        from datetime import datetime
        self._chapters[ch_id].status = "done"
        self._chapters[ch_id].finished_at = datetime.now().isoformat()
        self.save()

    def skip_chapter(self, ch_id: str, reason: str = ""):
        self._ensure_loaded()
        self._chapters[ch_id].status = "skipped"
        self._chapters[ch_id].notes = reason
        self.save()

    def confirm_ambiguities(self, ch_id: str):
        self._ensure_loaded()
        self._chapters[ch_id].ambiguity_confirmed = True
        self.save()

    # ── 查询 ────────────────────────────────────────────────────

    def get_pending(self) -> list[ChapterProgress]:
        """返回所有未开始的章节，按 order 排序"""
        self._ensure_loaded()
        return sorted(
            [v for v in self._chapters.values() if v.status == "pending"],
            key=lambda x: x.order
        )

    def get_next(self) -> Optional[ChapterProgress]:
        """返回下一个待翻章节"""
        pending = self.get_pending()
        return pending[0] if pending else None

    def get_translating(self) -> list[ChapterProgress]:
        self._ensure_loaded()
        return [v for v in self._chapters.values() if v.status == "translating"]

    def get_review(self) -> list[ChapterProgress]:
        self._ensure_loaded()
        return [v for v in self._chapters.values() if v.status == "review"]

    def get_done(self) -> list[ChapterProgress]:
        self._ensure_loaded()
        return [v for v in self._chapters.values() if v.status == "done"]

    def get_summary(self) -> dict:
        """返回总体进度摘要"""
        self._ensure_loaded()
        vals = list(self._chapters.values())
        total = len(vals)
        done = sum(1 for v in vals if v.status == "done")
        skipped = sum(1 for v in vals if v.status == "skipped")
        active = total - done - skipped
        return {
            "total": total,
            "done": done,
            "skipped": skipped,
            "active": active,
            "pct": round((done + skipped) / total * 100, 1) if total else 0,
        }

    def get_all(self) -> list[ChapterProgress]:
        self._ensure_loaded()
        return sorted(self._chapters.values(), key=lambda x: x.order)

    def report(self) -> str:
        """生成进度报告字符串"""
        self._ensure_loaded()
        summary = self.get_summary()
        lines = [
            f"📖 翻译进度报告",
            f"总章节：{summary['total']} | ✅ 完成：{summary['done']} | ⏭ 跳过：{summary['skipped']} | 🔄 进行中：{summary['active']} | 📊 {summary['pct']}%",
            ""
        ]
        for ch in self.get_all():
            icon = {"pending":"⏳","translating":"🔄","review":"👀","done":"✅","skipped":"⏭"}.get(ch.status,"?")
            line = f"{icon} [{ch.id}] {ch.title}"
            if ch.status == "done":
                line += f" — {ch.word_count}词"
            elif ch.status == "translating":
                line += " 进行中..."
            lines.append(line)
        return "\n".join(lines)


if __name__ == "__main__":
    import sys
    # 简单测试
    tracker = ProgressTracker("/tmp/test-progress")
    tracker.init([
        {"id":"ch01","title":"Introduction","order":1},
        {"id":"ch02","title":"Chapter 1","order":2},
        {"id":"ch03","title":"Chapter 2","order":3},
    ])
    tracker.start_chapter("ch01")
    tracker.done_chapter("ch01")
    print(tracker.report())
