#!/usr/bin/env python3
"""解析翻译后的 Markdown + {{TAG}} 标记，生成格式规范的中文 Word 文档（DOCX）。

用法:
    python markdown_to_docx.py <翻译Markdown> <图片目录> <输出DOCX>

Markdown 标记规范:
    {{TITLE}}...{{/TITLE}}          论文标题（英文+换行+中文）
    {{CITATION}}...{{/CITATION}}    引用格式行
    {{KEYWORDS}}...{{/KEYWORDS}}    关键词
    # ~ ####                        1-4级标题
    普通段落                         正文
    {{TABLE|caption}}\n|...|        表格
    {{FIGURE|N|caption}}            图片占位符
    $$formula$$                     数学公式
    {{REFERENCES}}...{{/REFERENCES}} 参考文献
"""
import sys
import os
import re
import glob

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml, OxmlElement

# 导入 LaTeX → OMML 公式转换模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from latex_to_omml import add_formula_omml


def set_outline_level(paragraph, level):
    """设置段落的大纲级别（0=Level1, 1=Level2, ...），使导航窗格能识别"""
    pPr = paragraph._p.get_or_add_pPr()
    outlineLvl = OxmlElement('w:outlineLvl')
    outlineLvl.set(qn('w:val'), str(level))
    pPr.append(outlineLvl)


def setup_styles(doc):
    """设置文档样式：页面、字体、行距"""
    for section in doc.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)

    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.font.size = Pt(12)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.first_line_indent = Cm(0.74)
    return doc


def add_paper_title(doc, text):
    """添加论文标题（14pt 加粗）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.5
    set_outline_level(p, 0)
    title_text = text.replace('\n', ' ').strip()
    run = p.add_run(title_text)
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_citation(doc, text):
    """添加引用格式行（12pt）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    run = p.add_run(text)
    run.font.size = Pt(12)
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_heading_text(doc, text, level=1):
    """添加标题（12pt 加粗，支持导航窗格）"""
    size = 12
    space_before_map = {1: 12, 2: 6, 3: 3, 4: 3}
    space_after_map = {1: 6, 2: 3, 3: 3, 4: 3}

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(space_before_map.get(level, 6))
    p.paragraph_format.space_after = Pt(space_after_map.get(level, 6))
    p.paragraph_format.line_spacing = 1.5
    set_outline_level(p, level)

    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_keywords(doc, text):
    """添加关键词行（"关键词："加粗 + 关键词列表，10.5pt）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)

    label_run = p.add_run('关键词：')
    label_run.bold = True
    label_run.font.size = Pt(10.5)
    label_run.font.name = 'Times New Roman'
    label_run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    kw_text = text
    for prefix in ['关键词：', '关键词:', 'Keywords:', 'Keywords：', 'Key Words:', 'Key Words：',
                    '关键词 ', 'keywords:', 'key words:']:
        if kw_text.startswith(prefix):
            kw_text = kw_text[len(prefix):].strip()
            break

    content_run = p.add_run(kw_text)
    content_run.font.size = Pt(10.5)
    content_run.font.name = 'Times New Roman'
    content_run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def strip_inline_markdown(text):
    """去除内联 Markdown 标记：**加粗**、*斜体*、`代码`"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # **bold**
    text = re.sub(r'\*(.+?)\*', r'\1', text)       # *italic*
    text = re.sub(r'`(.+?)`', r'\1', text)         # `code`
    return text


def add_paragraph_text(doc, text):
    """添加正文段落（10.5pt，首行缩进）"""
    text = strip_inline_markdown(text)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    run.font.size = Pt(10.5)
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_formula(doc, text):
    """添加公式（使用 OMML 原生公式格式，失败则回退到 Unicode 文本）"""
    return add_formula_omml(doc, text)


def add_table(doc, caption, headers, rows):
    """添加 Word 表格（表头加粗浅蓝底色）"""
    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.first_line_indent = Cm(0)
    cap_p.paragraph_format.space_before = Pt(6)
    caption = caption.rstrip('。.')
    cap_run = cap_p.add_run(caption)
    cap_run.bold = True
    cap_run.font.size = Pt(11)
    cap_run.font.name = 'Times New Roman'
    cap_run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    num_cols = len(headers) if headers else (len(rows[0]) if rows else 1)
    table = doc.add_table(rows=1 + len(rows), cols=num_cols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    if headers:
        for i, h in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = ''
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.left_indent = Cm(0)
            run = p.add_run(str(h))
            run.bold = True
            run.font.size = Pt(11)
            run.font.name = 'Times New Roman'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D6E4F0"/>')
            cell._tc.get_or_add_tcPr().append(shading)

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row[:num_cols]):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ''
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.left_indent = Cm(0)
            run = p.add_run(str(val))
            run.font.size = Pt(11)
            run.font.name = 'Times New Roman'
            run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    return table


def add_figure(doc, fig_id, caption, fig_dir):
    """插入图片+图注（宽度15cm，居中）"""
    fig_file = None
    for pattern in [f"fig_{int(fig_id):02d}.jpg", f"fig_{int(fig_id):02d}_p*.jpg"]:
        matches = glob.glob(os.path.join(fig_dir, pattern))
        if matches:
            fig_file = matches[0]
            break

    if fig_file and os.path.exists(fig_file):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        run = p.add_run()
        run.add_picture(fig_file, width=Cm(15))
    else:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        run = p.add_run(f"[图片 {fig_id} 未找到]")
        run.font.color.rgb = RGBColor(255, 0, 0)

    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_p.paragraph_format.first_line_indent = Cm(0)
    cap_p.paragraph_format.space_after = Pt(6)
    caption = caption.rstrip('。.')
    cap_run = cap_p.add_run(caption)
    cap_run.font.size = Pt(10)
    cap_run.font.name = 'Times New Roman'
    cap_run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def _is_author_continuation(line):
    """判断一行是否主要由作者姓名组成"""
    initials = re.findall(r'[A-Z]\.(?:[A-Z]\.)*', line)
    commas = line.count(',')
    if len(initials) >= 2 and commas >= 2:
        return True
    return False


def _strip_page_footers(text):
    """移除PDF页脚/页眉文本"""
    footer_pat = re.compile(
        r'[A-Z]\.\s+\w+\s+et\s+al\.\s+.{10,60}\s+\(\d{4}\)\s+\d[\d\s]*$'
    )
    cleaned = []
    for line in text.split('\n'):
        stripped = line.strip()
        m = footer_pat.search(stripped)
        if m:
            before = stripped[:m.start()].rstrip()
            if before:
                cleaned.append(before)
        else:
            cleaned.append(line)
    return '\n'.join(cleaned)


def _split_inline_entries(text):
    """拆分同一行内的多条参考文献"""
    split_pat = re.compile(
        r'(\d+)\.\s+'
        r'([A-Z][a-z]+,\s+[A-Z]\.'
        r'.{0,80}(?:19|20)\d{2}[a-z]?\.)'
    )
    lines = text.split('\n')
    result = []
    for line in lines:
        parts = []
        last_end = 0
        for m in split_pat.finditer(line):
            split_pos = m.start(2)
            parts.append(line[last_end:split_pos].rstrip())
            last_end = split_pos
        if parts:
            parts.append(line[last_end:])
            result.extend(p for p in parts if p.strip())
        else:
            result.append(line)
    return '\n'.join(result)


def merge_reference_lines(text):
    """将PDF提取的跨行参考文献合并为完整条目"""
    text = _strip_page_footers(text)
    text = _split_inline_entries(text)

    numbered_bracket = re.compile(r'^\[\d+\]')
    numbered_dot = re.compile(r'^\d{1,3}[.)]\s*[A-Z]')
    year_paren = re.compile(r'\(\d{4}[a-z]?\)')
    year_bare = re.compile(r'(?:19|20)\d{2}[,;.]')
    entry_complete = re.compile(r'(?:19|20)\d{2}[a-z]?[.)]*\.\s+\S')
    entries = []
    current = []

    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        is_new = False

        if numbered_bracket.match(line):
            is_new = True
        elif numbered_dot.match(line):
            is_new = True
        elif line[0].isupper() and ',' in line[:30]:
            c60 = line[:60].count(',')
            if c60 >= 3:
                is_new = True
            elif year_paren.search(line) or year_bare.search(line):
                is_new = True

        if is_new and current:
            prev_line = current[-1].rstrip()
            accumulated = ' '.join(current)
            is_complete = entry_complete.search(accumulated)
            if prev_line and prev_line[-1] in (',', '-', ';'):
                is_new = False
            elif not is_complete:
                if _is_author_continuation(line):
                    is_new = False
                else:
                    is_new = False

        if is_new and current:
            entries.append(' '.join(current))
            current = [line]
        else:
            current.append(line)

    if current:
        entries.append(' '.join(current))
    return entries


def add_references(doc, text):
    """添加参考文献（保持英文，Times New Roman 10pt）"""
    entries = merge_reference_lines(text)
    for entry in entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(-0.74)
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(entry)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)


# ============================================================
# Markdown 解析器
# ============================================================

# 标记正则
RE_TITLE_OPEN = re.compile(r'^{{TITLE}}\s*$')
RE_TITLE_CLOSE = re.compile(r'^{{/TITLE}}\s*$')
RE_CITATION_OPEN = re.compile(r'^{{CITATION}}\s*$')
RE_CITATION_CLOSE = re.compile(r'^{{/CITATION}}\s*$')
RE_KEYWORDS_OPEN = re.compile(r'^{{KEYWORDS}}\s*$')
RE_KEYWORDS_CLOSE = re.compile(r'^{{/KEYWORDS}}\s*$')
RE_REFERENCES_OPEN = re.compile(r'^{{REFERENCES}}\s*$')
RE_REFERENCES_CLOSE = re.compile(r'^{{/REFERENCES}}\s*$')
RE_TABLE_TAG = re.compile(r'^{{TABLE\|(.+?)}}\s*$')
RE_FIGURE_TAG = re.compile(r'^{{FIGURE\|(\d+)\|(.+?)}}\s*$')
RE_HEADING = re.compile(r'^(#{1,4})\s+(.+)$')
RE_FORMULA = re.compile(r'^\$\$(.+?)\$\$$')
RE_TABLE_ROW = re.compile(r'^\|(.+)\|\s*$')
RE_TABLE_SEP = re.compile(r'^\|[\s:|-]+\|\s*$')


def parse_markdown_table(lines):
    """解析 Markdown 表格行，返回 (headers, rows)"""
    if not lines:
        return [], []

    headers = []
    rows = []
    header_done = False

    for line in lines:
        # 跳过分隔行
        if RE_TABLE_SEP.match(line):
            header_done = True
            continue

        m = RE_TABLE_ROW.match(line)
        if m:
            cells = [c.strip() for c in m.group(1).split('|')]
            if not header_done:
                headers = cells
            else:
                rows.append(cells)

    return headers, rows


def parse_markdown(md_text):
    """解析 Markdown + {{TAG}} 标记，返回元素列表。

    每个元素是 dict，兼容 generate_docx.py 的格式：
      {"type": "title|citation|keywords|heading|paragraph|table|figure|formula|reference", ...}
    """
    lines = md_text.split('\n')
    elements = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # 跳过空行
        if not stripped:
            i += 1
            continue

        # --- {{TITLE}} 块 ---
        if RE_TITLE_OPEN.match(stripped):
            i += 1
            title_lines = []
            while i < n and not RE_TITLE_CLOSE.match(lines[i].strip()):
                if lines[i].strip():
                    title_lines.append(lines[i].strip())
                i += 1
            i += 1  # 跳过 {{/TITLE}}
            elements.append({"type": "title", "text": '\n'.join(title_lines)})
            continue

        # --- {{CITATION}} 块 ---
        if RE_CITATION_OPEN.match(stripped):
            i += 1
            cite_lines = []
            while i < n and not RE_CITATION_CLOSE.match(lines[i].strip()):
                if lines[i].strip():
                    cite_lines.append(lines[i].strip())
                i += 1
            i += 1
            elements.append({"type": "citation", "text": ' '.join(cite_lines)})
            continue

        # --- {{KEYWORDS}} 块 ---
        if RE_KEYWORDS_OPEN.match(stripped):
            i += 1
            kw_lines = []
            while i < n and not RE_KEYWORDS_CLOSE.match(lines[i].strip()):
                if lines[i].strip():
                    kw_lines.append(lines[i].strip())
                i += 1
            i += 1
            elements.append({"type": "keywords", "text": ' '.join(kw_lines)})
            continue

        # --- {{REFERENCES}} 块 ---
        if RE_REFERENCES_OPEN.match(stripped):
            i += 1
            ref_lines = []
            while i < n and not RE_REFERENCES_CLOSE.match(lines[i].strip()):
                ref_lines.append(lines[i])
                i += 1
            i += 1
            elements.append({"type": "reference", "text": '\n'.join(ref_lines)})
            continue

        # --- {{TABLE|caption}} + Markdown 表格 ---
        m_table = RE_TABLE_TAG.match(stripped)
        if m_table:
            caption = m_table.group(1)
            i += 1
            table_lines = []
            while i < n and RE_TABLE_ROW.match(lines[i].strip()):
                table_lines.append(lines[i].strip())
                i += 1
            headers, rows = parse_markdown_table(table_lines)
            elements.append({
                "type": "table",
                "caption": caption,
                "headers": headers,
                "rows": rows,
            })
            continue

        # --- {{FIGURE|N|caption}} ---
        m_fig = RE_FIGURE_TAG.match(stripped)
        if m_fig:
            fig_id = int(m_fig.group(1))
            caption = m_fig.group(2)
            elements.append({
                "type": "figure",
                "fig_id": fig_id,
                "caption": caption,
            })
            i += 1
            continue

        # --- $$ 公式 $$ （单行）---
        m_formula = RE_FORMULA.match(stripped)
        if m_formula:
            elements.append({"type": "formula", "text": m_formula.group(1)})
            i += 1
            continue

        # --- $$ 多行公式 $$ ---
        if stripped == '$$':
            i += 1
            formula_lines = []
            while i < n and lines[i].strip() != '$$':
                formula_lines.append(lines[i].strip())
                i += 1
            i += 1  # 跳过结束 $$
            elements.append({"type": "formula", "text": ' '.join(formula_lines)})
            continue

        # --- # 标题 ---
        m_heading = RE_HEADING.match(stripped)
        if m_heading:
            level = len(m_heading.group(1))
            text = strip_inline_markdown(m_heading.group(2).strip())
            elements.append({"type": "heading", "level": level, "text": text})
            i += 1
            continue

        # --- 裸 Markdown 表格（无 {{TABLE}} 标签，直接 | 开头） ---
        if RE_TABLE_ROW.match(stripped) and not stripped.startswith('{{'):
            table_lines = []
            while i < n and (RE_TABLE_ROW.match(lines[i].strip()) or RE_TABLE_SEP.match(lines[i].strip())):
                table_lines.append(lines[i].strip())
                i += 1
            headers, rows = parse_markdown_table(table_lines)
            elements.append({
                "type": "table",
                "caption": "",
                "headers": headers,
                "rows": rows,
            })
            continue

        # --- 普通段落 ---
        # 收集连续的非空、非特殊标记行为一个段落
        para_lines = [stripped]
        i += 1
        while i < n:
            next_stripped = lines[i].strip()
            # 遇到空行或特殊标记或标题则结束段落
            if (not next_stripped or
                next_stripped.startswith('#') or
                next_stripped.startswith('{{') or
                next_stripped.startswith('$$') or
                RE_TABLE_ROW.match(next_stripped)):
                break
            para_lines.append(next_stripped)
            i += 1

        elements.append({"type": "paragraph", "text": ' '.join(para_lines)})

    return elements


def generate_docx_from_markdown(md_path, fig_dir, output_path):
    """主函数：读取 Markdown 文件，生成 DOCX"""
    print(f"正在读取 Markdown: {md_path}")
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    elements = parse_markdown(md_text)
    print(f"  解析到 {len(elements)} 个元素")

    doc = Document()
    setup_styles(doc)

    stats = {'title': 0, 'citation': 0, 'heading': 0, 'paragraph': 0, 'table': 0,
             'figure': 0, 'formula': 0, 'reference': 0, 'keywords': 0}

    total = len(elements)
    for idx, elem in enumerate(elements):
        elem_type = elem.get('type', 'paragraph')
        stats[elem_type] = stats.get(elem_type, 0) + 1

        if (idx + 1) % 10 == 0 or idx == total - 1:
            print(f"  [{idx+1}/{total}] 正在生成 DOCX...")

        if elem_type == 'title':
            add_paper_title(doc, elem['text'])
        elif elem_type == 'citation':
            add_citation(doc, elem['text'])
        elif elem_type == 'keywords':
            add_keywords(doc, elem['text'])
        elif elem_type == 'heading':
            level = elem.get('level', 1)
            add_heading_text(doc, elem['text'], level)
        elif elem_type == 'paragraph':
            add_paragraph_text(doc, elem['text'])
        elif elem_type == 'formula':
            add_formula(doc, elem['text'])
        elif elem_type == 'table':
            add_table(doc, elem.get('caption', ''),
                      elem.get('headers', []),
                      elem.get('rows', []))
        elif elem_type == 'figure':
            fig_id = elem.get('fig_id')
            if not fig_id:
                print(f"  警告: 第{idx+1}个元素缺少 fig_id，跳过图片插入")
                continue
            add_figure(doc, fig_id, elem.get('caption', ''), fig_dir)
        elif elem_type == 'reference':
            add_references(doc, elem['text'])

    doc.save(output_path)
    size_kb = os.path.getsize(output_path) / 1024
    print(f"\n生成完成: {output_path} ({size_kb:.1f} KB)")
    print(f"统计: {stats}")
    return stats


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("用法: python markdown_to_docx.py <翻译Markdown> <图片目录> <输出DOCX>")
        sys.exit(1)
    generate_docx_from_markdown(sys.argv[1], sys.argv[2], sys.argv[3])
