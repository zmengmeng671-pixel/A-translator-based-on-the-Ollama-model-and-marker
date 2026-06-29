#!/usr/bin/env python3
"""解析翻译后的 JSON 文件，生成格式规范的中文 Word 文档（DOCX）。

用法:
    python json_to_docx.py <翻译JSON> <图片目录> <输出DOCX>

JSON 格式规范:
    {
      "chunk_id": "chunk_0",
      "elements": [
        {"type": "title", "text": "..."},
        {"type": "heading", "level": 1, "text": "..."},
        {"type": "paragraph", "text": "..."},
        {"type": "table", "caption": "...", "headers": [...], "rows": [...]},
        {"type": "figure", "fig_id": 1, "caption": "..."},
        {"type": "formula", "text": "..."},
        {"type": "reference", "text": "..."}
      ]
    }
"""
import sys
import os
import json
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


def add_paragraph_text(doc, text):
    """添加正文段落（10.5pt，首行缩进）"""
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
    """插入图片+图注（宽度15cm，居中）

    支持的fig_id格式：
    - 数字：1, 2, 3... -> fig_01.jpg, fig_02.jpg
    - 字符串：S1, S2, A1, A2... -> fig_S1.jpg, fig_S2.jpg（附录图片）
    """
    fig_file = None

    # 判断fig_id类型，生成对应的文件名模式
    if isinstance(fig_id, int):
        # 数字类型：fig_01.jpg, fig_02.jpg
        patterns = [f"fig_{fig_id:02d}.jpg", f"fig_{fig_id:02d}_p*.jpg"]
    elif isinstance(fig_id, str):
        # 字符串类型：fig_S1.jpg, fig_A1.jpg（附录图片）
        fig_id_str = str(fig_id).upper()
        patterns = [f"fig_{fig_id_str}.jpg", f"fig_{fig_id_str}_p*.jpg",
                    f"fig_{fig_id_str.lower()}.jpg", f"fig_{fig_id_str.lower()}_p*.jpg"]
    else:
        # 尝试转换为整数
        try:
            fig_num = int(fig_id)
            patterns = [f"fig_{fig_num:02d}.jpg", f"fig_{fig_num:02d}_p*.jpg"]
        except (ValueError, TypeError):
            fig_id_str = str(fig_id)
            patterns = [f"fig_{fig_id_str}.jpg"]

    for pattern in patterns:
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
    import re
    initials = re.findall(r'[A-Z]\.(?:[A-Z]\.)*', line)
    commas = line.count(',')
    if len(initials) >= 2 and commas >= 2:
        return True
    return False


def _strip_page_footers(text):
    """移除PDF页脚/页眉文本"""
    import re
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
    import re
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
    import re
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
# JSON 解析器
# ============================================================

def parse_json_file(json_path):
    """读取并解析 JSON 文件，返回元素列表"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    chunk_id = data.get('chunk_id', 'unknown')
    elements = data.get('elements', [])

    print(f"  解析 JSON: {os.path.basename(json_path)} (chunk_id={chunk_id}, {len(elements)} 个元素)")
    return elements


def generate_docx_from_json(json_path, fig_dir, output_path):
    """主函数：读取 JSON 文件，生成 DOCX"""
    print(f"正在读取 JSON: {json_path}")
    elements = parse_json_file(json_path)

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


def reorder_figures_after_paragraphs(elements):
    """将紧跟在heading后的figure移动到下一个paragraph之后

    学术论文惯例：图片应放在相关段落的后面，而不是直接放在标题后面
    转换前: heading → figure → paragraph
    转换后: heading → paragraph → figure
    """
    if len(elements) < 3:
        return elements

    reordered = list(elements)
    i = 0
    while i < len(reordered) - 2:
        # 检查是否为 heading → figure → paragraph 模式
        curr = reordered[i]
        next_elem = reordered[i + 1]
        next_next = reordered[i + 2]

        if (curr.get('type') == 'heading' and
            next_elem.get('type') == 'figure' and
            next_next.get('type') == 'paragraph'):
            # 将figure移动到paragraph之后
            figure = reordered.pop(i + 1)
            reordered.insert(i + 2, figure)
            print(f"  重排: 图{figure.get('fig_id', '?')} 移至段落之后")
            # 不增加i，继续检查当前位置
        else:
            i += 1

    return reordered


def generate_docx_from_elements(elements, fig_dir, output_path):
    """从元素列表生成 DOCX（用于合并多个 JSON 文件）"""
    doc = Document()
    setup_styles(doc)

    # 重排元素：将图片移到段落后
    elements = reorder_figures_after_paragraphs(elements)

    stats = {'title': 0, 'citation': 0, 'heading': 0, 'paragraph': 0, 'table': 0,
             'figure': 0, 'formula': 0, 'reference': 0, 'keywords': 0}

    total = len(elements)
    for idx, elem in enumerate(elements):
        elem_type = elem.get('type', 'paragraph')
        stats[elem_type] = stats.get(elem_type, 0) + 1

        if (idx + 1) % 20 == 0 or idx == total - 1:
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
        print("用法: python json_to_docx.py <翻译JSON> <图片目录> <输出DOCX>")
        sys.exit(1)
    generate_docx_from_json(sys.argv[1], sys.argv[2], sys.argv[3])
