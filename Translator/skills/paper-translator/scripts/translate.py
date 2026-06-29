#!/usr/bin/env python3
"""论文翻译统一入口脚本。

整合所有本地预处理和后处理步骤，提供简洁的命令行接口。

用法:
    # 完整预处理（提取图片+分割章节）
    python translate.py prepare <PDF路径> [输出目录]

    # 后处理（合并+生成docx）
    python translate.py finish <chunks目录> [图片目录] [输出docx]

    # 合并已翻译文件（跳过翻译步骤）
    python translate.py merge <chunks目录> [图片目录] [输出docx]

    # 自动处理参考文献（清理+生成JSON）
    python translate.py fix-refs <chunks目录>

示例:
    # 步骤1: 预处理
    python translate.py prepare "K:\\paper.pdf"

    # 步骤2: (API翻译 - 由 Claude 执行)

    # 步骤3: 后处理
    python translate.py finish "K:\\paper_chunks" "K:\\paper_figures" "output.docx"

    # 或者直接合并已翻译的文件
    python translate.py merge "K:\\paper_chunks"

    # 自动处理参考文献
    python translate.py fix-refs "K:\\paper_chunks"
"""
import sys
import os
import argparse
import json
import re

# 脚本目录
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def run_prepare(pdf_path, output_dir=None):
    """执行预处理：提取图片 + 分割章节

    Args:
        pdf_path: PDF 文件路径
        output_dir: 输出目录（可选）

    Returns:
        tuple: (chunks_dir, figures_dir) 或 None
    """
    print("\n" + "="*60)
    print(" 论文翻译预处理")
    print("="*60 + "\n")

    if not os.path.exists(pdf_path):
        print(f"错误: PDF 文件不存在: {pdf_path}")
        return None

    pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
    pdf_dir = os.path.dirname(pdf_path) or "."

    if not output_dir:
        output_dir = pdf_dir

    # 确定输出目录
    chunks_dir = os.path.join(output_dir, f"{pdf_name}_chunks")
    figures_dir = os.path.join(output_dir, f"{pdf_name}_figures")

    # 步骤1: 提取图片
    print("[步骤 1/2] 提取图片...")
    print("-" * 40)

    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "extract_images",
        os.path.join(SCRIPTS_DIR, "extract_images.py")
    )
    extract_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extract_module)

    figure_map = extract_module.extract_images(pdf_path, figures_dir)

    if not figure_map:
        print("警告: 未提取到任何图片")

    # 步骤2: 分割章节
    print("\n[步骤 2/2] 分割章节...")
    print("-" * 40)

    spec = importlib.util.spec_from_file_location(
        "split_sections",
        os.path.join(SCRIPTS_DIR, "split_sections.py")
    )
    split_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split_module)

    manifest = split_module.split_sections(pdf_path, chunks_dir)

    if not manifest:
        print("错误: 章节分割失败")
        return None

    # 输出总结
    print("\n" + "="*60)
    print(" 预处理完成")
    print("="*60)
    print(f"  chunks 目录: {chunks_dir}")
    print(f"  图片目录: {figures_dir}")
    print(f"  chunk 数量: {len(manifest.get('chunks', []))}")
    print(f"  图片数量: {len(figure_map)}")
    print()
    print("下一步: 使用 Claude 翻译各 chunk 文件")
    print("  1. 读取 chunk_0.txt -> 翻译 -> 写入 chunk_0_translated.md")
    print("  2. 读取 chunk_1.txt -> 翻译 -> 写入 chunk_1_translated.md")
    print("  ...")
    print(f"  N. 读取 refs.txt -> 写入 refs_translated.md（不翻译）")
    print()

    return chunks_dir, figures_dir


def run_finish(chunks_dir, figures_dir=None, output_docx=None):
    """执行后处理：合并 chunks + 生成 DOCX

    Args:
        chunks_dir: chunks 目录
        figures_dir: 图片目录（可选）
        output_docx: 输出 DOCX 路径（可选）

    Returns:
        str: 生成的 DOCX 路径，失败返回 None
    """
    print("\n" + "="*60)
    print(" 论文翻译后处理")
    print("="*60 + "\n")

    # 导入 merge_to_docx 模块
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "merge_to_docx",
        os.path.join(SCRIPTS_DIR, "merge_to_docx.py")
    )
    merge_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merge_module)

    result = merge_module.merge_to_docx(chunks_dir, figures_dir, output_docx)

    if result:
        print("\n后处理完成！")
        return result
    else:
        print("\n后处理失败")
        return None


def run_merge(chunks_dir, figures_dir=None, output_docx=None):
    """合并已翻译文件（finish 的别名）"""
    return run_finish(chunks_dir, figures_dir, output_docx)


def fix_refs(chunks_dir):
    """自动处理参考文献：清理无关内容并生成规范的JSON文件。

    Args:
        chunks_dir: chunks 目录路径

    Returns:
        bool: 成功返回 True，失败返回 False
    """
    print("\n" + "="*60)
    print(" 参考文献自动处理")
    print("="*60 + "\n")

    refs_txt = os.path.join(chunks_dir, "refs.txt")
    refs_json = os.path.join(chunks_dir, "refs_translated.json")

    if not os.path.exists(refs_txt):
        print(f"错误: refs.txt 不存在: {refs_txt}")
        return False

    print(f"读取: {refs_txt}")

    with open(refs_txt, 'r', encoding='utf-8') as f:
        refs_content = f.read()

    # 清理参考文献内容
    lines = refs_content.strip().split('\n')
    cleaned_lines = []

    # 常见的需要过滤的行模式
    skip_patterns = [
        r'^References?\s*$',           # "References" 或 "Reference"
        r'^\d+\s*$',                    # 纯数字（页码）
        r'^\d+\s*$',                    # 纯页码
        r'Environ\.\s*Res\.\s*Lett\.',  # 期刊名
        r'J\.\s*Hydrol\.',              # 期刊名
        r'Nature\s+Climate\s+Change',   # 期刊名
        r'Science\s+of\s+the\s+Total',  # 期刊名
        r'©\s*\d{4}',                   # 版权声明
        r'https?://doi\.org/',          # DOI链接行（单独的）
    ]

    # 作者名模式（用于检测是否是参考文献正文）
    author_pattern = r'^[A-Z][a-z]+\s+[A-Z]?\s*[A-Z][a-z]+|^[A-Z]{2,}'

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 检查是否应该跳过
        should_skip = False
        for pattern in skip_patterns:
            if re.search(pattern, line, re.IGNORECASE):
                # 检查是否是长参考文献行中的期刊名（不跳过）
                if len(line) > 50:
                    continue
                should_skip = True
                break

        # 跳过单独的作者名行（如 "M Huang and P Zhai"）
        if re.match(r'^[A-Z]\s+[A-Z][a-z]+\s+and\s+[A-Z]\s+[A-Z][a-z]+\s*$', line):
            should_skip = True

        # 跳过纯数字行（页码）
        if line.isdigit():
            should_skip = True

        if not should_skip:
            cleaned_lines.append(line)

    refs_text = '\n'.join(cleaned_lines)

    # 构建JSON结构
    refs_data = {
        "chunk_id": "refs",
        "elements": [
            {"type": "heading", "level": 1, "text": "参考文献"},
            {"type": "reference", "text": refs_text}
        ]
    }

    # 使用 json.dump 确保正确转义
    with open(refs_json, 'w', encoding='utf-8') as f:
        json.dump(refs_data, f, ensure_ascii=False, indent=2)

    print(f"输出: {refs_json}")
    print(f"  原始行数: {len(lines)}")
    print(f"  清理后行数: {len(cleaned_lines)}")
    print(f"  参考文献字符数: {len(refs_text)}")
    print("\n✓ 参考文献处理完成")

    return True


def show_status(chunks_dir):
    """显示翻译状态"""
    import json
    import glob

    manifest_path = os.path.join(chunks_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print(f"错误: manifest.json 不存在: {chunks_dir}")
        return

    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    chunks = manifest.get("chunks", [])

    print(f"\n翻译状态: {chunks_dir}")
    print("-" * 60)

    total = len(chunks)
    translated = 0
    pending = []

    for i, chunk_info in enumerate(chunks):
        chunk_file = chunk_info["file"]
        chunk_base = chunk_file.replace(".txt", "_translated")
        chunk_md = os.path.join(chunks_dir, chunk_base + ".md")

        if os.path.exists(chunk_md):
            translated += 1
            status = "✓ 已翻译"
        else:
            status = "○ 待翻译"
            pending.append(chunk_file)

        title = chunk_info.get("title", "")[:40]
        print(f"  [{i}] {chunk_file}: {status} ({title})")

    # 参考文献状态
    refs_md = os.path.join(chunks_dir, "refs_translated.md")
    refs_txt = os.path.join(chunks_dir, "refs.txt")

    if os.path.exists(refs_md):
        refs_status = "✓ 已处理"
    elif os.path.exists(refs_txt):
        refs_status = "○ 待处理"
    else:
        refs_status = "- 无"

    print(f"  [refs] refs.txt: {refs_status}")
    print("-" * 60)
    print(f"进度: {translated}/{total} chunks 已翻译 ({translated/total*100:.0f}%)")

    if pending:
        print(f"\n待翻译: {pending}")


def main():
    parser = argparse.ArgumentParser(
        description="论文翻译统一入口脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # prepare 命令
    prep_parser = subparsers.add_parser("prepare", help="预处理：提取图片+分割章节")
    prep_parser.add_argument("pdf_path", help="PDF 文件路径")
    prep_parser.add_argument("output_dir", nargs="?", help="输出目录（可选）")

    # finish 命令
    finish_parser = subparsers.add_parser("finish", help="后处理：合并+生成docx")
    finish_parser.add_argument("chunks_dir", help="chunks 目录")
    finish_parser.add_argument("figures_dir", nargs="?", help="图片目录（可选）")
    finish_parser.add_argument("output_docx", nargs="?", help="输出 DOCX 文件（可选）")

    # merge 命令
    merge_parser = subparsers.add_parser("merge", help="合并已翻译文件（同 finish）")
    merge_parser.add_argument("chunks_dir", help="chunks 目录")
    merge_parser.add_argument("figures_dir", nargs="?", help="图片目录（可选）")
    merge_parser.add_argument("output_docx", nargs="?", help="输出 DOCX 文件（可选）")

    # status 命令
    status_parser = subparsers.add_parser("status", help="显示翻译状态")
    status_parser.add_argument("chunks_dir", help="chunks 目录")

    # fix-refs 命令
    fixrefs_parser = subparsers.add_parser("fix-refs", help="自动处理参考文献")
    fixrefs_parser.add_argument("chunks_dir", help="chunks 目录")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "prepare":
        result = run_prepare(args.pdf_path, args.output_dir)
        sys.exit(0 if result else 1)

    elif args.command == "finish":
        result = run_finish(args.chunks_dir, args.figures_dir, args.output_docx)
        sys.exit(0 if result else 1)

    elif args.command == "merge":
        result = run_merge(args.chunks_dir, args.figures_dir, args.output_docx)
        sys.exit(0 if result else 1)

    elif args.command == "status":
        show_status(args.chunks_dir)
        sys.exit(0)

    elif args.command == "fix-refs":
        result = fix_refs(args.chunks_dir)
        sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
