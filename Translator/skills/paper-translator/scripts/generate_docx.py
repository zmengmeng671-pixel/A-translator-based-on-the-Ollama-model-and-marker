#!/usr/bin/env python3
"""读取翻译结果 JSON + 图片目录，生成格式规范的中文 Word 文档（DOCX）。

用法:
    python generate_docx.py <翻译JSON> <图片目录> <输出DOCX>
"""
import sys
import os
import json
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
    # 页面设置：A4，上下2.54cm，左右3.17cm
    for section in doc.sections:
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)

    # 正文样式
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.font.size = Pt(12)
    style.paragraph_format.line_spacing = 1.5
    style.paragraph_format.first_line_indent = Cm(0.74)  # 约2字符

    return doc


def add_paper_title(doc, text):
    """添加论文标题（三号16pt，加粗，段前12磅，段后3磅，居中，支持导航窗格）

    论文标题设置为大纲级别0（最高级别），使其在Word导航窗格中显示。
    英文+中文标题在同一行显示，用空格分隔。
    """
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.5

    # 设置大纲级别为0（文档标题级别）
    set_outline_level(p, 0)

    # 处理可能的换行（英文标题+中文标题），合并为一行
    title_text = text.replace('\n', ' ').strip()

    run = p.add_run(title_text)
    run.bold = True
    run.font.size = Pt(14)  # 四号
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    return p


def add_citation(doc, text):
    """添加引用格式行（小四12pt，宋体/Times New Roman混排，两端对齐）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5

    run = p.add_run(text)
    run.font.size = Pt(12)  # 小四
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_heading_text(doc, text, level=1):
    """添加标题（小四12pt，宋体/Times New Roman混排，加粗，两端对齐，支持导航窗格）"""
    # 统一使用小四号（12pt）
    size = 12
    space_before_map = {1: 12, 2: 6, 3: 3, 4: 3}
    space_after_map = {1: 6, 2: 3, 3: 3, 4: 3}

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(space_before_map.get(level, 6))
    p.paragraph_format.space_after = Pt(space_after_map.get(level, 6))
    p.paragraph_format.line_spacing = 1.5

    # 设置大纲级别，使导航窗格能识别
    set_outline_level(p, level)  # level从1开始，title占level 0

    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    return p


def add_keywords(doc, text):
    """添加关键词行（"关键词："加粗 + 关键词列表，五号10.5pt，无缩进，两端对齐）"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)

    # "关键词："加粗
    label_run = p.add_run('关键词：')
    label_run.bold = True
    label_run.font.size = Pt(10.5)
    label_run.font.name = 'Times New Roman'
    label_run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 关键词内容（去掉可能的前缀"关键词："或"Keywords:"）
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
    """添加正文段落（宋体10.5pt五号，首行缩进2字符，两端对齐）"""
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
    # 表格标题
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

    # 创建表格
    num_cols = len(headers) if headers else (len(rows[0]) if rows else 1)
    table = doc.add_table(rows=1 + len(rows), cols=num_cols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 表头行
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
            # 浅蓝底色
            shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D6E4F0"/>')
            cell._tc.get_or_add_tcPr().append(shading)

    # 数据行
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
    # 查找图片文件
    fig_file = None
    for pattern in [f"fig_{int(fig_id):02d}.jpg", f"fig_{int(fig_id):02d}_p*.jpg"]:
        matches = glob.glob(os.path.join(fig_dir, pattern))
        if matches:
            fig_file = matches[0]
            break

    if fig_file and os.path.exists(fig_file):
        # 插入图片
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        run = p.add_run()
        run.add_picture(fig_file, width=Cm(15))
    else:
        # 图片未找到，添加占位提示
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        run = p.add_run(f"[图片 {fig_id} 未找到]")
        run.font.color.rgb = RGBColor(255, 0, 0)

    # 图注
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
    """判断一行是否主要由作者姓名组成（续行特征）。

    作者列表续行的典型特征：
    - 大量逗号分隔的短片段（姓名+缩写）
    - 包含大量单字母缩写如 J., M., T.S.
    - 不包含论文标题的典型特征（长单词序列无逗号）
    """
    # 统计姓名缩写模式的数量（如 J., M.P., T.S.）
    initials = re.findall(r'[A-Z]\.(?:[A-Z]\.)*', line)
    commas = line.count(',')
    # 如果缩写≥2且逗号≥2，很可能是作者列表续行
    if len(initials) >= 2 and commas >= 2:
        return True
    return False


def _strip_page_footers(text):
    """移除PDF页脚/页眉文本（如 'S. Wang et al. Remote Sensing of Environment 334 (2026) 115198 17'）"""
    # 匹配常见期刊页脚格式：作者 et al. 期刊名 卷号 (年份) 文章号 页码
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
            # 否则整行都是页脚，丢弃
        else:
            cleaned.append(line)
    return '\n'.join(cleaned)


def _split_inline_entries(text):
    """拆分同一行内的多条参考文献。

    PDF排版有时会把两条参考文献挤在同一行，如：
    '...Meteorol. 249, 520-533. Ball, J.T., 1988. An Analysis of...'
    '...Res. 8, 14. Berchenko, Y., 2024. Simplicity bias...'
    识别模式：数字+句号+空格+新条目作者（姓氏, 缩写., ...年份）
    """
    # 匹配：数字+句号+空格+新作者姓氏+逗号+缩写+...+年份
    # 使用 .{0,80} 代替 [^.]* 以允许作者缩写中的句号
    split_pat = re.compile(
        r'(\d+)\.\s+'                       # 任意数字+句号+空格
        r'([A-Z][a-z]+,\s+[A-Z]\.'          # 新作者: 姓氏, 缩写.
        r'.{0,80}(?:19|20)\d{2}[a-z]?\.)'   # 后续80字符内含年份+句号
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
    """将PDF提取的跨行参考文献合并为完整条目（英文参考文献）。

    预处理：
    0. 移除PDF页脚/页眉文本
    1. 拆分同一行内的多条参考文献

    新条目识别（满足任一即可）：
    1. [数字] 开头（numbered reference 如 [1] Smith, J. ...）
    2. 数字. 或 数字) 开头（numbered reference 如 1. Smith 或 1) Smith）
    3. 大写字母开头 + 前60字符内逗号≥3（多作者列表）
    4. 大写字母开头 + 含逗号 + 该行含 (年份) 模式（APA单/双作者）
    5. 大写字母开头 + 含逗号 + 该行含 年份, 或 年份; 模式（无括号年份格式）

    续行保护（三层）：
    1. 前一行末尾是逗号、连字符、分号 → 续行
    2. 当前行主要由作者姓名缩写组成 → 续行
    3. 当前条目尚未出现"年份. 标题"完整结构 → 续行
    """
    # 预处理
    text = _strip_page_footers(text)
    text = _split_inline_entries(text)

    numbered_bracket = re.compile(r'^\[\d+\]')
    numbered_dot = re.compile(r'^\d{1,3}[.)]\s*[A-Z]')
    year_paren = re.compile(r'\(\d{4}[a-z]?\)')
    year_bare = re.compile(r'(?:19|20)\d{2}[,;.]')
    # 年份后跟句号且句号后有内容（标题已开始），即条目已包含"作者+年份+标题"
    entry_complete = re.compile(
        r'(?:19|20)\d{2}[a-z]?[.)]*\.\s+\S'
    )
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

        # 续行保护
        if is_new and current:
            prev_line = current[-1].rstrip()
            accumulated = ' '.join(current)
            is_complete = entry_complete.search(accumulated)

            # 第1层：前一行末尾是逗号/连字符/分号，句子未结束（始终生效）
            if prev_line and prev_line[-1] in (',', '-', ';'):
                is_new = False
            # 以下仅在条目尚未完整时生效
            elif not is_complete:
                # 第2层：当前行主要是作者姓名缩写
                if _is_author_continuation(line):
                    is_new = False
                # 第3层：条目尚未出现"年份. 标题"结构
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
    """添加参考文献（保持英文，Times New Roman 10pt，自动合并跨行条目）"""
    entries = merge_reference_lines(text)
    for entry in entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Cm(-0.74)  # 悬挂缩进2字符
        p.paragraph_format.left_indent = Cm(0.74)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(entry)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)


def clean_json_content(content):
    """清理JSON内容中的特殊字符，防止解析错误"""
    # 处理可能有问题的Unicode字符
    content = content.replace('\u2028', ' ')  # 行分隔符
    content = content.replace('\u2029', ' ')  # 段落分隔符
    return content


def fix_chinese_quotes_in_json(content):
    """修复JSON中未转义的中文引号，保留原始引号字符

    策略：逐字符扫描，区分JSON结构性引号和字符串值内部的中文引号，
    将值内部的中文双引号转义为 \\u201c / \\u201d，中文单引号转义为 \\u2018 / \\u2019。
    """
    result = []
    i = 0
    in_string = False
    n = len(content)

    while i < n:
        ch = content[i]

        if not in_string:
            # 不在字符串内：遇到ASCII双引号则进入字符串
            if ch == '"':
                in_string = True
                result.append(ch)
            elif ch == '\u201c':
                # 中文左引号在结构位置 → 当作字符串开始
                in_string = True
                result.append('"')
            elif ch == '\u201d':
                # 中文右引号在结构位置（不在字符串内）→ 忽略，不改变状态
                result.append('"')
            else:
                result.append(ch)
        else:
            # 在字符串内部
            if ch == '\\':
                # 转义序列，原样保留两个字符
                result.append(ch)
                if i + 1 < n:
                    i += 1
                    result.append(content[i])
            elif ch == '"':
                # ASCII双引号 = 字符串结束
                in_string = False
                result.append(ch)
            elif ch == '\u201c':
                result.append('\\u201c')
            elif ch == '\u201d':
                result.append('\\u201d')
            elif ch == '\u2018':
                result.append('\\u2018')
            elif ch == '\u2019':
                result.append('\\u2019')
            else:
                result.append(ch)
        i += 1

    return ''.join(result)


def load_json_safe(json_path):
    """安全加载JSON文件，自动修复中文引号等常见问题"""
    with open(json_path, 'r', encoding='utf-8') as f:
        content = f.read()
    content = clean_json_content(content)

    # 第一次尝试：直接解析
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"JSON解析失败({e})，尝试修复中文引号...")

    # 第二次尝试：修复中文引号后解析
    fixed = fix_chinese_quotes_in_json(content)
    try:
        return json.loads(fixed)
    except json.JSONDecodeError as e:
        print(f"修复后仍失败({e})，尝试暴力替换...")

    # 第三次尝试：暴力替换所有中文引号为无害字符
    content = content.replace('\u201c', '\u300c')  # " → 「
    content = content.replace('\u201d', '\u300d')  # " → 」
    content = content.replace('\u2018', '\u300e')  # ' → 『
    content = content.replace('\u2019', '\u300f')  # ' → 』
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"错误: JSON文件无法解析，请检查文件格式: {e}")
        sys.exit(1)


def generate_docx(json_path, fig_dir, output_path):
    """主函数：读取翻译 JSON，生成 DOCX"""
    elements = load_json_safe(json_path)

    doc = Document()
    setup_styles(doc)

    stats = {'title': 0, 'citation': 0, 'heading': 0, 'paragraph': 0, 'table': 0,
             'figure': 0, 'formula': 0, 'reference': 0}

    total = len(elements)
    for i, elem in enumerate(elements):
        elem_type = elem.get('type', 'paragraph')
        stats[elem_type] = stats.get(elem_type, 0) + 1

        if (i + 1) % 10 == 0 or i == total - 1:
            print(f"[{i+1}/{total}] 正在生成 DOCX...")

        if elem_type == 'title':
            # 论文标题（英文+中文）
            add_paper_title(doc, elem['text'])

        elif elem_type == 'citation':
            # 引用格式行
            add_citation(doc, elem['text'])

        elif elem_type == 'keywords':
            # 关键词行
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
                print(f"  警告: 第{i+1}个元素缺少 fig_id，跳过图片插入")
                continue
            add_figure(doc, fig_id,
                       elem.get('caption', ''),
                       fig_dir)

        elif elem_type == 'reference':
            add_references(doc, elem['text'])

    doc.save(output_path)
    size_kb = os.path.getsize(output_path) / 1024
    print(f"\n生成完成: {output_path} ({size_kb:.1f} KB)")
    print(f"统计: {stats}")
    return stats


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("用法: python generate_docx.py <翻译JSON> <图片目录> <输出DOCX>")
        sys.exit(1)
    generate_docx(sys.argv[1], sys.argv[2], sys.argv[3])
