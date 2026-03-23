#!/usr/bin/env python3
"""
translation_logger.py
过程日志写入：00-translation-log.md
每步操作记录为 Markdown table 行，时间戳+操作+结果摘要。
"""

import os
from datetime import datetime
from typing import Optional


class TranslationLogger:
    """
    写入翻译工作目录下的 00-translation-log.md
    """

    def __init__(self, work_dir: str):
        self.work_dir = work_dir
        self.log_path = os.path.join(work_dir, "00-translation-log.md")
        self._ensure_header()

    def _ensure_header(self):
        if os.path.exists(self.log_path):
            return
        header = f"""# 翻译过程日志

> 书名：{os.path.basename(self.work_dir)}
> 开始时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 模式：Refined

## 操作记录

| # | 时间 | 步骤 | 操作 | 结果 | 备注 |
|---|------|------|------|------|------|
"""
        os.makedirs(self.work_dir, exist_ok=True)
        with open(self.log_path, "w", encoding="utf-8") as f:
            f.write(header)

    def log(self, step: str, action: str, result: str, note: str = ""):
        """追加一行日志。"""
        now = datetime.now().strftime("%H:%M:%S")
        # 读取现有行数作为序号
        with open(self.log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        seq = len([l for l in lines if l.startswith("|") and l[1].isdigit()])

        row = f"| {seq+1} | {now} | {step} | {action} | {result} | {note} |\n"
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(row)

    def log_start(self, book_name: str, mode: str, file_type: str):
        self.log("初始化", "开始翻译", f"模式={mode}", f"文件类型={file_type}, 书名={book_name}")

    def log_step(self, step_num: str, step_name: str, action: str, result: str, note: str = ""):
        self.log(f"Step {step_num}", step_name, action, result, note)

    def log_ambiguity_confirm(self, count: int):
        self.log("Step 1.5", "歧义确认", f"确认了 {count} 条歧义", "")

    def log_glossary_lock(self, count: int):
        self.log("Step 2", "术语表锁定", f"锁定 {count} 条术语", "")

    def log_model_a(self, model: str, chunks: int):
        self.log("Step 3", "模型A翻译", f"模型={model}", f"完成 {chunks} 个 chunk")

    def log_model_b(self, model: str, chunks: int):
        self.log("Step 4", "模型B翻译", f"模型={model}", f"完成 {chunks} 个 chunk")

    def log_fusion(self, ambiguous_resolved: int):
        self.log("Step 5", "融合翻译", "完成融合", f"处理了 {ambiguous_resolved} 个歧义点")

    def log_review(self, issues_found: int):
        self.log("Step 7", "审校", f"发现 {issues_found} 个问题", "已全部处理" if issues_found == 0 else "需关注")

    def log_bilingual(self, mode: str, path: str):
        self.log("Step 9.5", "生成对照视图", f"模式={mode}", f"输出={os.path.basename(path)}")

    def log_complete(self, final_path: str):
        self.log("完成", "翻译结束", f"最终文件={os.path.basename(final_path)}", "")
        # 更新头部结束时间
        with open(self.log_path, "r", encoding="utf-8") as f:
            content = f.read()
        content = content.replace(
            "开始时间：",
            f"结束时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n> 开始时间："
        )
        with open(self.log_path, "w", encoding="utf-8") as f:
            f.write(content)


if __name__ == "__main__":
    import sys, tempfile, shutil

    # 快速测试
    tmp = tempfile.mkdtemp()
    logger = TranslationLogger(tmp)
    logger.log_start("Test Book", "Refined", "epub")
    logger.log_ambiguity_confirm(3)
    logger.log_glossary_lock(12)
    logger.log_bilingual("inspection", "bilingual-view.html")
    logger.log_complete("translation.md")
    print(f"Log written to: {tmp}/00-translation-log.md")
    with open(f"{tmp}/00-translation-log.md") as f:
        print(f.read())
    shutil.rmtree(tmp)
