#!/usr/bin/env python3
"""使用 PyMuPDF 读取 PDF 内容。

用法:
    python read_pdf.py <pdf路径> [起始页-结束页]
    python read_pdf.py paper.pdf          # 读取全部
    python read_pdf.py paper.pdf 1-10     # 读取第1-10页
    python read_pdf.py paper.pdf 5        # 读取第5页
"""
import sys
import os
import fitz  # PyMuPDF


def read_pdf(filepath, start_page=0, end_page=None):
    """读取 PDF 文本内容"""
    if not os.path.exists(filepath):
        print(f"错误: 文件不存在 {filepath}")
        return ""

    try:
        doc = fitz.open(filepath)
    except Exception as e:
        print(f"错误: 无法打开PDF文件 {filepath}: {e}")
        return ""
    total_pages = len(doc)

    if end_page is None:
        end_page = total_pages - 1
    end_page = min(end_page, total_pages - 1)

    if start_page < 0:
        start_page = 0

    content_parts = []

    for page_num in range(start_page, end_page + 1):
        page = doc[page_num]
        text = page.get_text("text")
        content_parts.append(f"\n{'='*60}\n第 {page_num + 1} 页\n{'='*60}\n")
        content_parts.append(text)

    doc.close()
    return "".join(content_parts)


def get_pdf_info(filepath):
    """获取 PDF 基本信息"""
    if not os.path.exists(filepath):
        return None

    try:
        doc = fitz.open(filepath)
    except Exception as e:
        print(f"错误: 无法打开PDF文件 {filepath}: {e}")
        return None
    info = {
        "总页数": len(doc),
        "元数据": doc.metadata,
        "目录": doc.get_toc()
    }
    doc.close()
    return info


def main():
    if len(sys.argv) < 2:
        print("用法: python read_pdf.py <pdf路径> [起始页-结束页]")
        sys.exit(1)

    filepath = sys.argv[1]

    if len(sys.argv) > 2 and sys.argv[2] == "info":
        info = get_pdf_info(filepath)
        if info:
            print(f"总页数: {info['总页数']}")
            print(f"\n元数据:")
            for k, v in info['元数据'].items():
                if v:
                    print(f"  {k}: {v}")
            if info['目录']:
                print(f"\n目录:")
                for item in info['目录']:
                    level, title, page = item
                    indent = "  " * (level - 1)
                    print(f"{indent}{title} ... 第{page}页")
        sys.exit(0)

    start_page = 0
    end_page = None

    if len(sys.argv) > 2:
        page_arg = sys.argv[2]
        if "-" in page_arg:
            parts = page_arg.split("-")
            start_page = int(parts[0]) - 1
            if parts[1]:
                end_page = int(parts[1]) - 1
        else:
            start_page = int(page_arg) - 1
            end_page = start_page

    content = read_pdf(filepath, start_page, end_page)
    print(content)


if __name__ == "__main__":
    main()
