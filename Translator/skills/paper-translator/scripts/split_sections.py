#!/usr/bin/env python3
"""按章节标题分割 PDF 全文为 chunk 文件，供并行翻译使用。

用法:
    python split_sections.py <PDF路径> [输出目录]

输出:
    <PDF名>_chunks/ 目录，包含:
    - chunk_0.txt: 标题 + Abstract + Keywords（直到 Introduction 前）
    - chunk_1.txt ~ chunk_N.txt: 各正文章节
    - refs.txt: References 以后的内容
    - manifest.json: chunk 清单（文件名、章节标题、行数）
"""
import sys
import os
import re
import json
import fitz  # PyMuPDF


# 一级章节标题的正则模式（匹配常见论文章节）
SECTION_PATTERNS = [
    # 带编号的章节：1. Introduction, 2 Methods, 3. Results
    re.compile(
        r'^(\d+)\s*[.)]?\s*'
        r'(Introduction|Background|Literature\s+Review|Study\s+Area|'
        r'Materials?\s+and\s+Methods?|Methods?|Methodology|Data\s+and\s+Methods?|'
        r'Experimental\s+(?:Setup|Design|Section)|'
        r'Results?|Results?\s+and\s+Discussion|'
        r'Discussion|Discussions?|'
        r'Conclusions?|Summary|Summary\s+and\s+Conclusions?|'
        r'Acknowledg(?:e)?ments?|'
        r'(?:Data\s+)?Availability\s+(?:Statement|Section)?|'
        r'Author\s+Contributions?|Funding|'
        r'Supplementary\s+(?:Materials?|Information|Data)|Appendix(?:es)?)\s*$',
        re.IGNORECASE
    ),
    # 不带编号的章节
    re.compile(
        r'^(Abstract|Introduction|Background|Literature\s+Review|Study\s+Area|'
        r'Materials?\s+and\s+Methods?|Methods?|Methodology|Data\s+and\s+Methods?|'
        r'Experimental\s+(?:Setup|Design|Section)|'
        r'Results?|Results?\s+and\s+Discussion|'
        r'Discussion|Discussions?|'
        r'Conclusions?|Summary|Summary\s+and\s+Conclusions?|'
        r'Acknowledg(?:e)?ments?|'
        r'(?:Data\s+)?Availability\s+(?:Statement|Section)?|'
        r'Author\s+Contributions?|Funding|'
        r'Supplementary\s+(?:Materials?|Information|Data)|Appendix(?:es)?)\s*$',
        re.IGNORECASE
    ),
]

# References 标题模式
REFERENCES_PATTERN = re.compile(
    r'^(?:\d+\s*[.)]?\s*)?(?:References?|Bibliography|Works?\s+Cited)\s*$',
    re.IGNORECASE
)

# 二级标题模式（用于拆分过长章节）
SUBSECTION_PATTERN = re.compile(
    r'^(\d+\.\d+)\s+\S',  # 如 2.1 Study area
)

# 最大/最小 chunk 行数阈值（基于 PDF 页面，约60行/页）
MAX_CHUNK_LINES = 480   # 约8页
MIN_CHUNK_LINES = 60    # 约1页
FALLBACK_CHUNK_LINES = 360  # 回退模式：约5-8页


def read_pdf_text(filepath):
    """读取 PDF 全文，返回文本和总页数"""
    if not os.path.exists(filepath):
        print(f"错误: 文件不存在 {filepath}")
        sys.exit(1)

    doc = fitz.open(filepath)
    total_pages = len(doc)
    pages_text = []
    for page_num in range(total_pages):
        page = doc[page_num]
        text = page.get_text("text")
        pages_text.append(text)
    doc.close()

    full_text = "\n".join(pages_text)
    return full_text, total_pages


def is_section_heading(line):
    """判断一行是否是一级章节标题"""
    stripped = line.strip()
    if not stripped or len(stripped) > 100:
        return False, None

    for pat in SECTION_PATTERNS:
        m = pat.match(stripped)
        if m:
            return True, stripped
    return False, None


def is_references_heading(line):
    """判断一行是否是参考文献标题"""
    stripped = line.strip()
    if not stripped:
        return False
    return bool(REFERENCES_PATTERN.match(stripped))


def split_by_sections(full_text):
    """按章节标题分割全文。

    返回:
        sections: [(title, content_lines), ...]
        refs_text: 参考文献部分文本（可能为空）
    """
    lines = full_text.split('\n')
    sections = []
    current_title = "PREAMBLE"  # 标题+摘要+关键词部分
    current_lines = []
    refs_text = None
    in_refs = False

    for line in lines:
        # 检查参考文献标题
        if not in_refs and is_references_heading(line):
            # 保存当前章节
            if current_lines:
                sections.append((current_title, current_lines))
            # 开始参考文献
            in_refs = True
            refs_lines = [line]
            continue

        if in_refs:
            refs_lines.append(line)
            continue

        # 检查章节标题
        is_heading, heading_text = is_section_heading(line)
        if is_heading:
            # 保存前一个章节
            if current_lines:
                sections.append((current_title, current_lines))
            current_title = heading_text
            current_lines = [line]
        else:
            current_lines.append(line)

    # 保存最后一个章节
    if not in_refs and current_lines:
        sections.append((current_title, current_lines))

    if in_refs:
        refs_text = '\n'.join(refs_lines)

    return sections, refs_text


def split_long_section(title, lines):
    """将过长的章节在二级标题处进一步拆分"""
    sub_chunks = []
    current_sub_title = title
    current_sub_lines = []

    for line in lines:
        if SUBSECTION_PATTERN.match(line.strip()):
            if current_sub_lines:
                sub_chunks.append((current_sub_title, current_sub_lines))
            current_sub_title = f"{title} / {line.strip()}"
            current_sub_lines = [line]
        else:
            current_sub_lines.append(line)

    if current_sub_lines:
        sub_chunks.append((current_sub_title, current_sub_lines))

    return sub_chunks


def merge_short_sections(chunks):
    """合并过短的章节与相邻章节"""
    if len(chunks) <= 1:
        return chunks

    merged = []
    i = 0
    while i < len(chunks):
        title, lines = chunks[i]
        # 如果当前 chunk 太短且不是第一个（chunk_0 不合并）
        if len(lines) < MIN_CHUNK_LINES and merged and i < len(chunks) - 1:
            # 合并到前一个 chunk
            prev_title, prev_lines = merged[-1]
            merged[-1] = (f"{prev_title} + {title}", prev_lines + lines)
        else:
            merged.append((title, lines))
        i += 1

    return merged


def fallback_split(full_text, total_pages):
    """回退方案：按固定行数分割"""
    lines = full_text.split('\n')
    total_lines = len(lines)
    chunk_size = FALLBACK_CHUNK_LINES

    # 尝试找到参考文献
    refs_start = None
    for i, line in enumerate(lines):
        if is_references_heading(line):
            refs_start = i
            break

    if refs_start:
        main_lines = lines[:refs_start]
        refs_text = '\n'.join(lines[refs_start:])
    else:
        main_lines = lines
        refs_text = None

    chunks = []
    for start in range(0, len(main_lines), chunk_size):
        end = min(start + chunk_size, len(main_lines))
        chunk_lines = main_lines[start:end]
        chunk_idx = len(chunks)
        title = f"chunk_{chunk_idx} (lines {start+1}-{end})"
        chunks.append((title, chunk_lines))

    return chunks, refs_text


def split_sections(pdf_path, output_dir=None):
    """主入口：分割 PDF 为 chunk 文件。

    Args:
        pdf_path: PDF 文件路径
        output_dir: 输出目录（默认为 <PDF名>_chunks）

    Returns:
        manifest: chunk 清单字典
    """
    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    if output_dir is None:
        output_dir = os.path.join(os.path.dirname(pdf_path), f"{pdf_name}_chunks")

    os.makedirs(output_dir, exist_ok=True)

    # 读取全文
    print(f"正在读取 PDF: {pdf_path}")
    full_text, total_pages = read_pdf_text(pdf_path)
    total_lines = len(full_text.split('\n'))
    print(f"  总页数: {total_pages}, 总行数: {total_lines}")

    # 尝试按章节分割
    sections, refs_text = split_by_sections(full_text)

    # 检查分割质量：如果章节数太少（<=1，意味着没找到标题），回退
    if len(sections) <= 1:
        print("  未识别到章节标题，回退到按行数分割")
        sections, refs_text = fallback_split(full_text, total_pages)
    else:
        print(f"  识别到 {len(sections)} 个章节")

        # 处理过长章节
        processed = []
        for title, lines in sections:
            if len(lines) > MAX_CHUNK_LINES:
                sub_chunks = split_long_section(title, lines)
                processed.extend(sub_chunks)
            else:
                processed.append((title, lines))
        sections = processed

        # 合并过短章节（跳过 chunk_0）
        if len(sections) > 1:
            chunk_0 = sections[0]
            rest = merge_short_sections(sections[1:])
            sections = [chunk_0] + rest

    # 写出 chunk 文件
    manifest = {"pdf": pdf_path, "total_pages": total_pages, "chunks": []}

    for i, (title, lines) in enumerate(sections):
        chunk_file = f"chunk_{i}.txt"
        chunk_path = os.path.join(output_dir, chunk_file)
        content = '\n'.join(lines)
        with open(chunk_path, 'w', encoding='utf-8') as f:
            f.write(content)

        chunk_info = {
            "file": chunk_file,
            "title": title,
            "lines": len(lines),
            "chars": len(content),
        }
        manifest["chunks"].append(chunk_info)
        print(f"  [{i}/{len(sections)-1}] {chunk_file}: {title} ({len(lines)} 行)")

    # 写出参考文献
    if refs_text:
        refs_path = os.path.join(output_dir, "refs.txt")
        with open(refs_path, 'w', encoding='utf-8') as f:
            f.write(refs_text)
        manifest["refs"] = {
            "file": "refs.txt",
            "lines": len(refs_text.split('\n')),
            "chars": len(refs_text),
        }
        print(f"  参考文献: refs.txt ({manifest['refs']['lines']} 行)")
    else:
        manifest["refs"] = None
        print("  未找到独立的参考文献部分")

    # 写出 manifest
    manifest_path = os.path.join(output_dir, "manifest.json")
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"  manifest: {manifest_path}")

    print(f"\n分割完成: {len(sections)} 个 chunk + {'1' if refs_text else '0'} 个参考文献")
    return manifest


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python split_sections.py <PDF路径> [输出目录]")
        sys.exit(1)

    pdf_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else None
    split_sections(pdf_path, out_dir)
