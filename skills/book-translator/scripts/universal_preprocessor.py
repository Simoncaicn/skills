#!/usr/bin/env python3
"""
universal_preprocessor.py
通用文本预处理工具 — 将 EPUB / HTML / PDF / TXT 来源文件
转换为干净的锚点文本（§[P001]¶ 段落格式），
可直接送入 bilingual_viewer.py 生成双语对照 HTML。

零外部依赖（仅 Python 标准库）。
"""

import os
import re
import sys
import html as _html
import zipfile
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
from urllib.request import urlopen
from dataclasses import dataclass


@dataclass
class Document:
    paragraphs: list[str]  # 每段正文（不含锚点）
    title: str
    source_url: str = ""


# ═══════════════════════════════════════════════════════════
# 1. EPUB → Document
# ═══════════════════════════════════════════════════════════

class EpubExtractor:
    NS = {
        "opf": "http://www.idpf.org/2007/opf",
        "dc":  "http://purl.org/dc/elements/1.1/",
        "xhtml": "http://www.w3.org/1999/xhtml",
    }

    @staticmethod
    def extract(path: str) -> Document:
        with zipfile.ZipFile(path) as z:
            # 找 OPF
            opf_path = None
            try:
                container = z.read("META-INF/container.xml").decode("utf-8")
                root = ET.fromstring(container)
                rf = root.find("rootfile")
                if rf is not None:
                    opf_path = rf.get("full-path") or rf.get("href")
            except Exception:
                pass
            if not opf_path:
                for name in z.namelist():
                    if name.endswith(".opf"):
                        opf_path = name; break

            opf_dir = os.path.dirname(opf_path).replace("\\", "/")
            opf = ET.fromstring(z.read(opf_path).decode("utf-8"))
            for prefix, uri in EpubExtractor.NS.items():
                try: ET.register_namespace(prefix, uri)
                except Exception: pass

            manifest = {}
            for item in opf.iter("{http://www.idpf.org/2007/opf}item"):
                iid = item.get("id", "")
                href = item.get("href", "")
                if iid and href:
                    manifest[iid] = os.path.join(opf_dir, href).replace("\\", "/")

            spine = []
            for ref in opf.iter("{http://www.idpf.org/2007/opf}itemref"):
                spine.append(ref.get("idref", ""))

            # 收集所有章节 HTML
            all_text = []
            title = os.path.basename(path)
            for item_id in spine:
                if item_id not in manifest:
                    continue
                full = manifest[item_id]
                try:
                    raw = z.read(full).decode("utf-8", errors="replace")
                except KeyError:
                    continue
                text = EpubExtractor._html_to_text(raw)
                if text.strip():
                    all_text.append(text.strip())
                # 取第一个非空的 <title> 作为书名
                t = re.search(r"<title[^>]*>([^<]+)</title>", raw, re.I)
                if t and title == os.path.basename(path):
                    title = t.group(1).strip()

            return Document(paragraphs=all_text, title=title)

    @staticmethod
    def _html_to_text(html: str) -> str:
        text = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
        text = re.sub(r"</p>", "\n\n", text, flags=re.I)
        text = re.sub(r"</div>", "\n", text)
        text = re.sub(r"</h\d>", "\n", text)
        text = re.sub(r"</li>", "\n", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        return text


# ═══════════════════════════════════════════════════════════
# 2. HTML / Webpage → Document
# ═══════════════════════════════════════════════════════════

class HtmlExtractor:
    """
    从任意 HTML 页面提取正文。零外部依赖，纯 stdlib 实现。
    策略：
      1. 尝试读取 <article>、<main>、role="main" 等语义标签
      2. 降级：找最大文本块（<div> 包含大量文字）
      3. 降级：<body> 全文
    """

    # 移除干扰标签
    STRIP_TAGS = {"script", "style", "nav", "header", "footer",
                  "aside", "form", "iframe", "noscript", "svg"}

    # 正文标签（按优先级）
    CONTENT_TAGS = ["article", "main", "[role='main']",
                    "[role='article']", "div"]

    @staticmethod
    def extract_from_file(path: str) -> Document:
        with open(path, encoding="utf-8", errors="replace") as f:
            html = f.read()
        return HtmlExtractor._parse(html, path)

    @staticmethod
    def extract_from_url(url: str, timeout: int = 15) -> Document:
        parsed = urlparse(url)
        if not parsed.scheme:
            raise ValueError(f"Invalid URL: {url}")
        with urlopen(url, timeout=timeout) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            html = resp.read().decode(charset, errors="replace")
        return HtmlExtractor._parse(html, url)

    @staticmethod
    def _parse(html: str, source: str) -> Document:
        # 提取 <title>
        title_m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.I)
        title = title_m.group(1).strip() if title_m else os.path.basename(source)

        # 移除注释和声明
        html = re.sub(r"<!--[\s\S]*?-->", "", html)
        html = re.sub(r"<!DOCTYPE[^>]*>", "", html, flags=re.I)
        html = re.sub(r"<\?xml[^>]*\?>", "", html)

        # 移除干扰标签
        for tag in HtmlExtractor.STRIP_TAGS:
            html = re.sub(
                rf"<{tag}[^>]*>[\s\S]*?</{tag}>", "", html, flags=re.I
            )

        # 提取正文
        content = HtmlExtractor._extract_main_content(html)
        paragraphs = HtmlExtractor._split_paragraphs(content)
        return Document(paragraphs=paragraphs, title=title, source_url=source)

    @staticmethod
    def _extract_main_content(html: str) -> str:
        # 策略1：<article>
        m = re.search(r"<article[^>]*>([\s\S]*)</article>", html, re.I)
        if m and len(m.group(1)) > 200:
            return m.group(1)

        # 策略2：<main>
        m = re.search(r"<main[^>]*>([\s\S]*)</main>", html, re.I)
        if m and len(m.group(1)) > 200:
            return m.group(1)

        # 策略3：找含 <p> 最多的大 div
        best_div, best_len = "", 0
        for m in re.finditer(r"<div[^>]*>([\s\S]*?)</div>", html, re.I):
            inner = m.group(1)
            p_count = len(re.findall(r"<p", inner, re.I))
            text_len = len(re.sub(r"<[^>]+>", "", inner))
            score = p_count * 200 + text_len
            if score > best_len and text_len > 200:
                best_len = score
                best_div = inner
        if best_div:
            return best_div

        # 策略4：<body>
        m = re.search(r"<body[^>]*>([\s\S]*)</body>", html, re.I)
        if m:
            return m.group(1)
        return html

    @staticmethod
    def _split_paragraphs(content: str) -> list[str]:
        # 转文本 + 分段
        text = re.sub(r"<br\s*/?>", "\n", content, flags=re.I)
        text = re.sub(r"</p>", "\n\n", text, flags=re.I)
        text = re.sub(r"</div>", "\n", text)
        text = re.sub(r"</h\d>", "\n", text)
        text = re.sub(r"</li>", "\n", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"&nbsp;", " ", text)
        text = re.sub(r"&amp;", "&", text)
        text = re.sub(r"&lt;", "<", text)
        text = re.sub(r"&gt;", ">", text)
        text = re.sub(r"&quot;", '"', text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        paras = []
        for block in text.split("\n\n"):
            block = block.strip()
            if len(block) < 30:          # 过滤太短的（导航残留等）
                continue
            if re.match(r"^\s*[\W\d]+\s*$", block):  # 过滤纯符号/数字块
                continue
            paras.append(block)
        return paras


# ═══════════════════════════════════════════════════════════
# 3. PDF → Document（pdfminer.six，call as subprocess）
# ═══════════════════════════════════════════════════════════

class PdfExtractor:
    """
    调用 pdfminer.six 的命令行工具提取 PDF 文本。
    使用 python -m pdfminer.tools.pdf2txt 或 pdf2txt.py
    """

    PDFMINER_CMD = "python3 -m pdfminer.config"

    @staticmethod
    def extract(path: str) -> Document:
        import subprocess, tempfile, shutil

        # 优先用系统 python3 + pdfminer
        python = shutil.which("python3") or "python3"

        # pdfminer 的命令行工具
        pdf2txt = None
        for tool in ["pdf2txt.py", "pdfminer"]:
            try:
                r = subprocess.run(
                    [python, "-m", tool, "--help"],
                    capture_output=True, timeout=5
                )
                if r.returncode in (0, 1):  # help 也算有
                    pdf2txt = [python, "-m", tool]
                    break
            except Exception:
                pass

        if not pdf2txt:
            # 降级：试试 pdftotext（系统命令）
            pdftotext_bin = shutil.which("pdftotext")
            if pdftotext_bin:
                result = subprocess.run(
                    [pdftotext_bin, "-", path],
                    capture_output=True, timeout=30, text=True
                )
                if result.returncode == 0 and result.stdout.strip():
                    return PdfExtractor._from_text(
                        result.stdout, os.path.basename(path)
                    )

            raise RuntimeError(
                "PDF 提取需要 pdfminer.six 或 poppler-utils（pdftotext）。"
                " 可用以下方式安装：\n"
                "  pip install pdfminer.six\n"
                "  apt install poppler-utils"
            )

        # 用 pdfminer 提取
        result = subprocess.run(
            pdf2txt + [path],
            capture_output=True, timeout=60, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"pdfminer 提取失败: {result.stderr}")

        text = result.stdout
        return PdfExtractor._from_text(text, os.path.basename(path))

    @staticmethod
    def _from_text(text: str, fallback_title: str) -> Document:
        # 清理
        text = re.sub(r"\f", "", text)          # 移除分页符
        text = re.sub(r"-\n", "", text)         # 去除行末连字符
        text = re.sub(r"\n{3,}", "\n\n", text)
        # 去掉页码（单独一行的数字）
        text = re.sub(r"\n(\d+)\n", "\n\n", text)

        paras = []
        for block in text.split("\n\n"):
            block = block.strip()
            if len(block) < 50:
                continue
            if re.match(r"^\s*[\W\d\s]+\s*$", block):
                continue
            paras.append(block)

        return Document(paragraphs=paras, title=fallback_title)


# ═══════════════════════════════════════════════════════════
# 4. TXT → Document（直接按段落切分）
# ═══════════════════════════════════════════════════════════

class TxtExtractor:
    @staticmethod
    def extract(path: str) -> Document:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()

        title = os.path.basename(path)
        # 尝试从首行提取标题
        first = text.strip().split("\n")[0]
        if len(first) < 100 and not first.startswith("#"):
            title = first.strip()
            text = text[len(first):]

        text = re.sub(r"\r\n", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)

        paras = []
        for block in text.split("\n\n"):
            block = block.strip()
            if len(block) >= 30:
                paras.append(block)
        return Document(paragraphs=paras, title=title)


# ═══════════════════════════════════════════════════════════
# 5. 锚点注入
# ═══════════════════════════════════════════════════════════

def clean_text(text: str) -> str:
    """
    清理 EPUB / HTML 提取后的残留格式。
    处理：markdown 链接、Wikipedia 引用角标、残留 HTML 实体。
    """
    # [text](url) → text（去掉链接，保留显示文字）
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # [1] [2] 等 Wikipedia 引用角标
    text = re.sub(r'\[\d+\]', '', text)
    # 残留的反斜杠转义（\' \" \* \\ 等）
    text = re.sub(r'\\([\'"\\*_])', r'\1', text)
    # 残留 HTML 实体（如 &nbsp; &amp; &lt; &gt;）
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    # 折叠多余空格
    text = re.sub(r'[ \t]+', ' ', text)
    # 去掉首尾空白
    return text.strip()


def inject_anchors(doc: Document) -> str:
    """
    将 Document 注入 §[Pxxx]¶ 锚点，输出符合 bilingual_viewer.py 格式。
    """
    lines = []
    for i, para in enumerate(doc.paragraphs):
        seq = str(i + 1).zfill(3)
        # 先清理残留格式，再注入锚点
        clean_para = clean_text(para)
        if clean_para:  # 跳过清理后为空的段落
            lines.append(f"§[P{seq}]¶{clean_para}")
    return "\n\n".join(lines)


# ═══════════════════════════════════════════════════════════
# 6. 主入口
# ═══════════════════════════════════════════════════════════

def preprocess(
    source: str,
    output_dir: str = ".",
    source_type: str = "auto"
) -> dict:
    """
    统一入口。

    参数:
        source: 文件路径或 URL
        output_dir: 输出目录（默认当前目录）
        source_type: "auto" | "epub" | "html" | "pdf" | "txt"
                    "auto" 时根据扩展名/URL 自动判断

    返回:
        dict，含 title / output_path / anchor_count / char_count
    """
    ext_map = {
        ".epub": "epub",
        ".html": "html", ".htm": "html",
        ".pdf": "pdf",
        ".txt": "txt", ".md": "txt",
    }

    guessed = source_type
    if guessed == "auto":
        parsed = urlparse(source)
        if parsed.scheme in ("http", "https"):
            guessed = "html"
        else:
            _, ext = os.path.splitext(source.lower())
            guessed = ext_map.get(ext, "html")

    # 选择提取器
    if guessed == "epub":
        doc = EpubExtractor.extract(source)
    elif guessed == "html":
        if re.match(r"https?://", source):
            doc = HtmlExtractor.extract_from_url(source)
        else:
            doc = HtmlExtractor.extract_from_file(source)
    elif guessed == "pdf":
        doc = PdfExtractor.extract(source)
    elif guessed == "txt":
        doc = TxtExtractor.extract(source)
    else:
        raise ValueError(f"不支持的文件类型: {guessed}")

    # 生成锚点文本
    anchored = inject_anchors(doc)

    # 生成输出文件名
    safe_name = re.sub(r"[^\w\-]", "_", doc.title)[:60]
    out_path = os.path.join(output_dir, f"{safe_name}_en.md")
    os.makedirs(output_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(anchored)

    return {
        "title":       doc.title,
        "source_url":  doc.source_url or source,
        "source_type":  guessed,
        "paragraph_count": len(doc.paragraphs),
        "char_count":   len(anchored),
        "output_path":  out_path,
    }


if __name__ == "__main__":
    import json

    if len(sys.argv) < 2:
        print("用法: python3 universal_preprocessor.py <file|url> [output_dir] [type]")
        print("  type: auto|epub|html|pdf|txt  (默认 auto)")
        sys.exit(1)

    src  = sys.argv[1]
    out  = sys.argv[2] if len(sys.argv) > 2 else "."
    typ  = sys.argv[3] if len(sys.argv) > 3 else "auto"

    try:
        result = preprocess(src, out, typ)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
