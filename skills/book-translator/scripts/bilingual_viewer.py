#!/usr/bin/env python3
"""
bilingual_viewer.py
生成左右双语对照 HTML 页面。
inspection 模式：原文术语高亮、歧义标注。
delivery 模式：纯净对照，无调试信息。
"""

import os
import html as _html


class BilingualViewer:
    MODE_INSPECTION = "inspection"
    MODE_DELIVERY = "delivery"

    def __init__(self, book_title: str = "翻译对照"):
        self.book_title = book_title

    def generate(
        self,
        chapters: list[dict],
        output_path: str,
        mode: str = MODE_DELIVERY,
        ambiguity_annotations: dict = None,
        term_highlights: dict = None,
    ):
        ambiguity_annotations = ambiguity_annotations or {}
        term_highlights = term_highlights or {}
        is_inspection = mode == self.MODE_INSPECTION

        rows_html = self._build_rows(chapters, is_inspection,
                                      ambiguity_annotations, term_highlights)
        meta_banner = self._meta_banner(is_inspection)
        mode_label_str = "检查版" if is_inspection else "交付版"
        mode_note_str = ("（含术语和歧义标注，仅供对照检查使用）"
                         if is_inspection else "（双语对照，供阅读使用）")
        banner_color = "#e67e22" if is_inspection else "#27ae60"
        css_extra = (self._CSS_EXTRA_INSPECTION
                     if is_inspection else self._CSS_EXTRA_DELIVERY)

        html_content = self._HTML_TEMPLATE.format(
            title=_html.escape(self.book_title),
            mode_label=mode_label_str,
            mode_note=mode_note_str,
            mode_banner_color=banner_color,
            meta_banner=meta_banner,
            rows=rows_html,
            today=self._today(),
            mode_class="inspection" if is_inspection else "delivery",
            css_extra=css_extra,
        )

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        return output_path

    # ── 内部方法 ─────────────────────────────────────────

    def _build_rows(self, chapters, is_inspection, amb_ann, term_hl):
        parts = []
        for ch in chapters:
            title_esc = _html.escape(ch.get("title", ""))
            parts.append(
                f'<tr class="chapter-header"><td colspan="2">'
                f'<strong>{title_esc}</strong></td></tr>'
            )
            originals = ch.get("original", [])
            translations = ch.get("translated", [])
            pairs = list(zip(originals, translations))
            for orig, trans in pairs:
                orig_clean = orig.strip()
                trans_clean = trans.strip()
                if not orig_clean and not trans_clean:
                    continue
                if is_inspection:
                    orig_html = self._highlight(orig_clean, term_hl)
                    amb_note = self._build_amb_note(orig_clean, amb_ann)
                else:
                    orig_html = _html.escape(orig_clean)
                    amb_note = ""
                trans_html = _html.escape(trans_clean)
                row_class = "ambiguous-row" if is_inspection and amb_note else ""
                parts.append(
                    f'<tr class="{row_class}">'
                    f'<td class="cell-orig">{orig_html}</td>'
                    f'<td class="cell-trans">{trans_html}{amb_note}</td>'
                    f'</tr>'
                )
        return "\n".join(parts)

    def _highlight(self, text: str, highlights: dict) -> str:
        """
        在原文文本中插入 <mark> 高亮标签。
        正确流程：
          1. 先做 HTML 转义（& → &amp; 等）
          2. 再把高亮标签里的字符也转成实体（& → &amp;）
          3. 合并：&lt;mark&gt; + 转义后的term + &lt;/mark&gt;
        浏览器看到 &lt;mark&gt; 就渲染为 <mark>，看到 &amp; 就渲染为 &。
        """
        import re
        escaped = _html.escape(text)
        for term in sorted(highlights.keys(), key=lambda x: -len(x)):
            esc_term = self._mark_escape(term)
            safe_term_in_mark = _html.escape(term)
            # 在转义后的文本里找已转义的 term（& → &amp;）
            esc_pattern = re.compile(rf"\b({re.escape(_html.escape(term))})\b",
                                     re.IGNORECASE)
            replacement = f"<mark class='term'>{safe_term_in_mark}</mark>"
            escaped = esc_pattern.sub(replacement, escaped)
        return escaped

    @staticmethod
    def _mark_escape(text: str) -> str:
        """
        将 < > & \" 四个字符转成 HTML 实体。
        用于 mark 标签内部，使其被浏览器渲染为正确字符。
        例如: "a & b" → "a &amp; b"
        """
        result = []
        for ch in text:
            if ch == "&":
                result.append("&amp;")
            elif ch == "<":
                result.append("&lt;")
            elif ch == ">":
                result.append("&gt;")
            elif ch == '"':
                result.append("&quot;")
            else:
                result.append(ch)
        return "".join(result)

    def _build_amb_note(self, text: str, amb_ann: dict) -> str:
        for term, explanation in amb_ann.items():
            if term.lower() in text.lower():
                return (
                    f'<span class="amb-tag" title="{_html.escape(explanation)}">'
                    f'⚠️歧义: {_html.escape(term)} → {_html.escape(explanation[:60])}'
                    f'</span>'
                )
        return ""

    def _meta_banner(self, is_inspection: bool) -> str:
        if is_inspection:
            return (
                '<div class="meta-banner">'
                '<strong>⚠️ 检查版</strong> — 术语已高亮，歧义已标注'
                ' — 翻译完成后请对照检查术语一致性和歧义处理'
                '</div>'
            )
        return ""

    @staticmethod
    def _today() -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d")

    # ── CSS ──────────────────────────────────────────────

    _CSS_EXTRA_INSPECTION = """
  tr:not(.chapter-header):not(.col-header) td.cell-orig::after {
    font-size: 11px; color: #ccc; display: block; margin-top: 4px;
  }"""

    _CSS_EXTRA_DELIVERY = ""

    _HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — 双语对照 {mode_label}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
                 "Microsoft YaHei", sans-serif;
    font-size: 15px; line-height: 1.8; color: #1a1a1a; background: #f5f5f5;
  }}
  header {{
    background: #1a1a2e; color: #fff; padding: 20px 32px;
    position: sticky; top: 0; z-index: 100;
  }}
  header h1 {{ font-size: 18px; font-weight: 600; }}
  .mode-label {{
    display: inline-block; margin-top: 4px; padding: 2px 10px; border-radius: 3px;
    font-size: 12px; background: {mode_banner_color}; color: #fff;
  }}
  .meta-banner {{
    background: #fff3cd; border-left: 4px solid #ffc107;
    padding: 8px 16px; font-size: 13px; color: #856404; margin: 0;
  }}
  main {{ max-width: 1400px; margin: 0 auto; padding: 24px 16px; }}
  .bilingual-table {{
    width: 100%; border-collapse: collapse; background: #fff;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08); border-radius: 6px; overflow: hidden;
  }}
  .col-header {{
    background: #2c3e50; color: #ecf0f1; font-size: 13px;
    font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase;
  }}
  .col-header td {{ padding: 10px 16px; text-align: left; }}
  tr.chapter-header td {{
    background: #ecf0f1; color: #2c3e50; font-size: 14px;
    padding: 8px 16px; border-top: 2px solid #bdc3c7;
  }}
  td.cell-orig, td.cell-trans {{
    padding: 10px 16px; vertical-align: top; border-bottom: 1px solid #eef0f1; width: 50%;
  }}
  td.cell-orig {{ background: #fff; border-right: 1px solid #eef0f1; }}
  td.cell-trans {{ background: #fafcff; }}
  tr:not(.chapter-header):not(.col-header):nth-child(odd) td.cell-orig {{ background: #f9f9f9; }}
  tr:not(.chapter-header):not(.col-header):nth-child(odd) td.cell-trans {{ background: #f5f8ff; }}
  tr.ambiguous-row td {{ background: #fff8e1 !important; }}
  mark.term {{
    background: #d4edda; color: #155724; border-radius: 2px;
    padding: 0 2px; font-weight: 500;
  }}
  .amb-tag {{
    display: block; margin-top: 4px; font-size: 12px; color: #e67e22;
    background: #fff3e0; border-radius: 3px; padding: 2px 6px; cursor: help;
  }}
{css_extra}
  @media print {{
    header {{ position: static; }}
    body {{ background: #fff; font-size: 12px; }}
    .bilingual-table {{ box-shadow: none; border: 1px solid #ccc; }}
    td.cell-orig, td.cell-trans {{ padding: 6px 10px; }}
    tr.chapter-header {{ break-after: page; }}
  }}
  @media (max-width: 768px) {{
    .bilingual-table, .bilingual-table tbody, .bilingual-table tr,
    .bilingual-table td {{ display: block; }}
    tr.chapter-header {{ display: none; }}
    td.cell-orig, td.cell-trans {{
      width: 100%; border: none; border-bottom: 1px dashed #ddd;
    }}
    td.cell-orig::before {{ content: "原文"; font-weight: 700; display: block;
      color: #888; font-size: 12px; }}
    td.cell-trans::before {{ content: "译文"; font-weight: 700; display: block;
      color: #888; font-size: 12px; }}
  }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <span class="mode-label">{mode_label}</span>
  <span style="font-size:13px;opacity:0.8">{mode_note}</span>
</header>
{meta_banner}
<main>
<table class="bilingual-table">
  <tr class="col-header">
    <td>原文 / Original</td>
    <td>译文 / Translated ({mode_label})</td>
  </tr>
{rows}
</table>
</main>
<footer style="text-align:center;padding:24px 16px;font-size:12px;color:#999;">
  {title} — {today} — book-translator v2
</footer>
</body>
</html>"""


if __name__ == "__main__":
    import sys, tempfile

    mode = sys.argv[1] if len(sys.argv) > 1 else "delivery"
    output = sys.argv[2] if len(sys.argv) > 2 else "/tmp/bilingual.html"

    viewer = BilingualViewer("Test Book")
    chapters = [
        {
            "title": "Chapter 1: Machine Learning",
            "original": ["Machine learning is a subset of artificial intelligence."],
            "translated": ["机器学习是人工智能的一个子领域。"],
        },
    ]
    viewer.generate(chapters, output, mode=mode,
                    term_highlights={"Machine learning": "default"})
    print(f"Generated: {output}")
