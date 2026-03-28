#!/usr/bin/env python3
"""
epub_preprocessor.py
将 EPUB 文件解析为章节列表和各章节文本/HTML。
纯标准库实现，不引入外部依赖。
"""

import os
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Chapter:
    id: str
    title: str
    content_html: str  # 含 HTML 标签
    content_text: str  # 纯文本
    order: int
    file_path: str = ""  # 原始文件路径


class EpubPreprocessor:
    NS = {
        "opf": "http://www.idpf.org/2007/opf",
        "dc": "http://purl.org/dc/elements/1.1/",
        "nav": "http://www.w3.org/2005/10/atk",
        "xhtml": "http://www.w3.org/1999/xhtml",
    }

    def __init__(self, epub_path: str):
        if not os.path.exists(epub_path):
            raise FileNotFoundError(f"EPUB not found: {epub_path}")
        self.epub_path = epub_path
        self.epub_dir = os.path.dirname(epub_path)

    def extract_chapters(self, output_dir: str) -> list[Chapter]:
        """
        主入口：解析 EPUB，返回章节列表。
        同时将每章原始内容写入 output_dir/content/。
        """
        os.makedirs(os.path.join(output_dir, "content"), exist_ok=True)

        with zipfile.ZipFile(self.epub_path, "r") as z:
            # 1. 找到并解析 OPF 文件
            opf_path = self._find_opf(z)
            if not opf_path:
                raise ValueError("无法在 EPUB 中找到 OPF 文件")

            opf_dir = os.path.dirname(opf_path)
            manifest, spine = self._parse_opf(z, opf_path)

            # 2. 解析 NCX / NAV 获取章节标题和层级
            ncx_title_map = self._parse_ncx_or_nav(z, opf_dir, manifest)

            # 3. 按 spine 顺序提取每章内容
            chapters = []
            for order, itemref in enumerate(spine):
                item_id = itemref.get("idref")
                if item_id not in manifest:
                    continue

                item = manifest[item_id]
                href = item.get("href", "")
                full_path = os.path.join(opf_dir, href) if opf_dir else href
                full_path = full_path.replace("\\", "/")

                try:
                    html_content = z.read(full_path).decode("utf-8", errors="replace")
                except KeyError:
                    continue

                # 提取标题
                title = ncx_title_map.get(item_id, "") or self._extract_title_from_html(html_content) or f"Chapter {order + 1}"

                # 清理 HTML，保留结构
                content_html = self._clean_html(html_content)
                content_text = self._html_to_text(content_html)

                # 写文件
                safe_id = re.sub(r"[^\w]", "_", item_id or f"ch{order}")
                html_path = os.path.join(output_dir, "content", f"{safe_id}.html")
                txt_path = os.path.join(output_dir, "content", f"{safe_id}.txt")

                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(content_html)
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write(content_text)

                chapters.append(Chapter(
                    id=safe_id,
                    title=title,
                    content_html=content_html,
                    content_text=content_text,
                    order=order,
                    file_path=html_path,
                ))

        return chapters

    # ── 内部方法 ──────────────────────────────────────────

    def _find_opf(self, z: zipfile.ZipFile) -> Optional[str]:
        """从 META-INF/container.xml 找到 OPF 路径。"""
        try:
            container = z.read("META-INF/container.xml").decode("utf-8")
            root = ET.fromstring(container)
            rootfile = root.find("rootfile")
            if rootfile is not None:
                return rootfile.get("full-path") or rootfile.get("href")
        except Exception:
            pass
        # 回退：猜测 opf 位置
        for name in z.namelist():
            if name.endswith(".opf"):
                return name
        return None

    def _parse_opf(self, z: zipfile.ZipFile, opf_path: str):
        """解析 OPF，返回 manifest dict 和 spine list。"""
        opf_content = z.read(opf_path).decode("utf-8", errors="replace")
        opf_dir = os.path.dirname(opf_path).replace("\\", "/")
        root = ET.fromstring(opf_content)

        # 注册命名空间
        for prefix, uri in self.NS.items():
            try:
                ET.register_namespace(prefix, uri)
            except Exception:
                pass

        manifest = {}
        for item in root.iter("{http://www.idpf.org/2007/opf}item"):
            attrs = item.attrib
            iid = attrs.get("id", "")
            href = attrs.get("href", "")
            media_type = attrs.get("media-type", "")
            if iid and href:
                manifest[iid] = {
                    "href": href,
                    "media_type": media_type,
                    "full_href": os.path.join(opf_dir, href) if opf_dir else href,
                }

        spine = []
        for itemref in root.iter("{http://www.idpf.org/2007/opf}itemref"):
            spine.append(itemref.attrib)

        return manifest, spine

    def _parse_ncx_or_nav(self, z: zipfile.ZipFile, opf_dir: str, manifest: dict):
        """解析 NCX 或 NAV 文件，返回 {item_id: title} 映射。"""
        title_map = {}

        # 尝试 NAV（EPUB3）
        nav_items = {k: v for k, v in manifest.items() if "nav" in v["media_type"]}
        for item_id, item in nav_items.items():
            try:
                nav_path = item["full_href"].replace("\\", "/")
                nav_content = z.read(nav_path).decode("utf-8", errors="replace")
                nav_root = ET.fromstring(nav_content)
                for a in nav_root.iter("{http://www.w3.org/1999/xhtml}a"):
                    href = a.get("href", "")
                    text = "".join(a.itertext()).strip()
                    if text and href:
                        # 建立 href → title 映射
                        ref_id = href.split("#")[-1]
                        title_map[ref_id] = text
            except Exception:
                pass

        # 尝试 NCX（EPUB2）
        ncx_items = {k: v for k, v in manifest.items() if v["media_type"] == "application/x-dtbncx+xml"}
        for item_id, item in ncx_items.items():
            try:
                ncx_path = item["full_href"].replace("\\", "/")
                ncx_content = z.read(ncx_path).decode("utf-8", errors="replace")
                ncx_root = ET.fromstring(ncx_content)
                for navpoint in ncx_root.iter("{http://www.daisy.org/z3986/2005/ncx/}navPoint"):
                    label = navpoint.find("{http://www.daisy.org/z3986/2005/ncx/}navLabel")
                    content = navpoint.find("{http://www.daisy.org/z3986/2005/ncx/}content")
                    if label is not None and content is not None:
                        text = "".join(label.itertext()).strip()
                        src = content.get("src", "")
                        ref_id = src.split("#")[-1]
                        if text:
                            title_map[ref_id] = text
            except Exception:
                pass

        return title_map

    def _extract_title_from_html(self, html: str) -> str:
        """从 HTML 提取 <title> 或 <h1>。"""
        m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        m = re.search(r"<h1[^>]*>([^<]+)</h1>", html, re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return ""

    def _clean_html(self, html: str) -> str:
        """保留基本结构和语义标签，移除脚本和样式。"""
        html = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", html, flags=re.IGNORECASE)
        html = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", html, flags=re.IGNORECASE)
        html = re.sub(r"<nav[^>]*>[\s\S]*?</nav>", "", html, flags=re.IGNORECASE)
        return html.strip()

    def _clean_extracted_text(self, text: str) -> str:
        """
        清理 EPUB / HTML 提取后的残留格式。
        处理：[text](url)、[1] 引用角标、反斜杠转义、HTML 实体。
        """
        # [text](url) → text
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
        # [1] [2] 等 Wikipedia 引用角标
        text = re.sub(r"\[\d+\]", "", text)
        # 残留反斜杠转义（\' \" \* \\）
        text = re.sub(r"\\(['\"\\*_])", r"\1", text)
        # HTML 实体
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        # 折叠多余空格
        text = re.sub(r"[ \t]+", " ", text)
        return text.strip()

    def _html_to_text(self, html: str) -> str:
        """
        HTML 转纯文本，保留段落和换行。
        同时注入段落锚点 §[Pxxx]¶，用于翻译后语义对齐。
        """
        text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
        text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</div>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</h\d>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</li>", "\n", text, flags=re.IGNORECASE)
        # 移除剩余标签
        text = re.sub(r"<[^>]+>", "", text)
        # 清理实体 + 格式残留
        text = self._clean_extracted_text(text)
        # 折叠空白
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        # 注入段落锚点
        lines = text.split("\n\n")
        anchored_lines = []
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            if re.match(r"§\[P\d+\]¶", line):
                anchored_lines.append(line)
            else:
                seq = str(i + 1).zfill(3)
                anchored_lines.append(f"§[P{seq}]¶{line}")
        return "\n\n".join(anchored_lines)


if __name__ == "__main__":
    import sys, json

    if len(sys.argv) < 3:
        print("Usage: epub_preprocessor.py <epub_path> <output_dir>")
        sys.exit(1)

    epub_path, output_dir = sys.argv[1], sys.argv[2]
    os.makedirs(output_dir, exist_ok=True)

    try:
        preprocessor = EpubPreprocessor(epub_path)
        chapters = preprocessor.extract_chapters(output_dir)
        result = [{"id": c.id, "title": c.title, "order": c.order, "file_path": c.file_path, "text_length": len(c.content_text)} for c in chapters]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
