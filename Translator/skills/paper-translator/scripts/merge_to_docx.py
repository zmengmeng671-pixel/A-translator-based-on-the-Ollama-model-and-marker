#!/usr/bin/env python3
"""合并已翻译的 JSON chunk 文件，直接生成 DOCX。

用途：当 chunks 目录下已有翻译好的 *_translated.json 文件时，
      跳过翻译步骤，直接合并生成最终 docx。

用法:
    python merge_to_docx.py <chunks目录> [图片目录] [输出docx文件名]

示例:
    python merge_to_docx.py "K:\\paper_chunks" "K:\\paper_figures" "output.docx"
    python merge_to_docx.py "./paper_chunks"  # 使用默认图片目录和输出文件名

输出:
    - 合并后的 JSON 文件（临时）
    - 最终 DOCX 文件
"""
import sys
import os
import json
import tempfile

# 导入同目录下的模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from merge_json_chunks import merge_json_chunks
from json_to_docx import generate_docx_from_elements


from markdown_to_docx import generate_docx_from_markdown


def find_chunks_dir(path):
    """查找 chunks 目录，支持直接传入或自动查找"""
    if os.path.isdir(path):
        # 检查是否包含 manifest.json
        if os.path.exists(os.path.join(path, "manifest.json")):
            return path
        # 检查子目录
        for sub in os.listdir(path):
            sub_path = os.path.join(path, sub)
            if os.path.isdir(sub_path) and sub.endswith("_chunks"):
                if os.path.exists(os.path.join(sub_path, "manifest.json")):
                    return sub_path
    return path


def find_figures_dir(chunks_dir, figures_arg=None):
    """查找图片目录"""
    if figures_arg and os.path.isdir(figures_arg):
        return figures_arg

    # 尝试从 chunks 目录推断
    parent = os.path.dirname(chunks_dir)
    chunks_name = os.path.basename(chunks_dir)

    # 移除 _chunks 后缀，添加 _figures
    if chunks_name.endswith("_chunks"):
        base_name = chunks_name[:-7]  # 移除 "_chunks"
        figures_dir = os.path.join(parent, f"{base_name}_figures")
        if os.path.isdir(figures_dir):
            return figures_dir

    # 检查同级目录
    for candidate in ["figures", "images", "_figures"]:
        fig_path = os.path.join(parent, candidate)
        if os.path.isdir(fig_path):
            return fig_path

    return figures_arg or os.path.join(parent, "figures")


def check_translated_files(chunks_dir):
    """检查是否存在翻译好的文件（JSON 或 Markdown）"""
    manifest_path = os.path.join(chunks_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print(f"错误: manifest.json 不存在: {manifest_path}")
        return False, []

    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    chunks = manifest.get("chunks", [])
    missing = []
    available = []

    for chunk_info in chunks:
        chunk_base = chunk_info["file"].replace(".txt", "_translated")
        # 优先检查 JSON 格式
        chunk_json = os.path.join(chunks_dir, chunk_base + ".json")
        chunk_md = os.path.join(chunks_dir, chunk_base + ".md")

        if os.path.exists(chunk_json):
            available.append(chunk_json)
        elif os.path.exists(chunk_md):
            available.append(chunk_md)
        else:
            missing.append(chunk_info["file"])

    # 检查参考文献
    refs_json = os.path.join(chunks_dir, "refs_translated.json")
    refs_md = os.path.join(chunks_dir, "refs_translated.md")
    refs_txt = os.path.join(chunks_dir, "refs.txt")
    has_refs = os.path.exists(refs_json) or os.path.exists(refs_md) or os.path.exists(refs_txt)

    return True, missing


def merge_to_docx(chunks_dir, figures_dir=None, output_docx=None):
    """合并已翻译文件并生成 DOCX。

    Args:
        chunks_dir: chunks 目录路径
        figures_dir: 图片目录路径（可选）
        output_docx: 输出 DOCX 文件路径（可选）

        use_json: 是否优先使用 JSON 格式（默认 True）

    Returns:
        str: 生成的 DOCX 文件路径，失败返回 None
    """
    # 查找并验证目录
    chunks_dir = find_chunks_dir(chunks_dir)
    if not os.path.isdir(chunks_dir):
        print(f"错误: chunks 目录不存在: {chunks_dir}")
        return None

    figures_dir = find_figures_dir(chunks_dir, figures_dir)
    if not os.path.isdir(figures_dir):
        print(f"警告: 图片目录不存在: {figures_dir}，图片将无法嵌入")

    # 检查翻译文件
    ok, missing = check_translated_files(chunks_dir)
    if not ok:
        return None

    if missing:
        print(f"警告: 以下 chunk 缺少翻译文件: {missing}")
        print("  将跳过这些 chunk，继续合并...")

    # 确定输出文件名
    if not output_docx:
        # 从 manifest 获取 PDF 名称
        manifest_path = os.path.join(chunks_dir, "manifest.json")
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)

        pdf_path = manifest.get("pdf", "")
        if pdf_path:
            base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        else:
            base_name = os.path.basename(chunks_dir).replace("_chunks", "")

        output_docx = os.path.join(os.path.dirname(chunks_dir), f"【论文翻译】-{base_name}.docx")

    print(f"\n=== 开始合并翻译文件 ===")
    print(f"  chunks 目录: {chunks_dir}")
    print(f"  图片目录: {figures_dir}")
    print(f"  输出文件: {output_docx}")
    print()

    # 步骤1: 合并 JSON 文件
    print("[步骤 1/2] 合并 JSON chunks...")
    all_elements, failed_chunks = merge_json_chunks(chunks_dir)

    if failed_chunks:
        print(f"\n警告: {len(failed_chunks)} 个 chunk 合并失败")
        # 继续执行，只是警告

    if not all_elements:
        print("错误: 没有有效的翻译内容")
        return None

    # 步骤2: 生成 DOCX
    print(f"\n[步骤 2/2] 生成 DOCX ({len(all_elements)} 个元素)...")
    try:
        generate_docx_from_elements(all_elements, figures_dir, output_docx)
    except Exception as e:
        print(f"错误: 生成 DOCX 失败: {e}")
        import traceback
        return None

    # 完成
    if os.path.exists(output_docx):
        size_kb = os.path.getsize(output_docx) / 1024
        print(f"\n=== 合并完成 ===")
        print(f"  输出文件: {output_docx}")
        print(f"  文件大小: {size_kb:.1f} KB")
        return output_docx
    else:
        print("错误: DOCX 文件未生成")
        return None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\n用法: python merge_to_docx.py <chunks目录> [图片目录] [输出docx]")
        sys.exit(1)

    chunks_dir = sys.argv[1]
    figures_dir = sys.argv[2] if len(sys.argv) > 2 else None
    output_docx = sys.argv[3] if len(sys.argv) > 3 else None

    result = merge_to_docx(chunks_dir, figures_dir, output_docx)
    sys.exit(0 if result else 1)
