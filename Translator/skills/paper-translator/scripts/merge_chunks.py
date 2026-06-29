#!/usr/bin/env python3
"""合并分块翻译的 Markdown 文件为一个完整的 Markdown 文件。

用法:
    python merge_chunks.py <chunks目录> <输出Markdown>

读取 manifest.json，按 chunk 顺序合并所有 chunk_*_translated.md，
加上 refs_translated.md（如存在），输出完整的翻译 Markdown 文件。
合并前对每个 chunk 执行质量验证，失败的 chunk 不合并。
"""
import sys
import os
import json

# 导入同目录下的 validate_chunk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_chunk import validate_chunk


def merge_chunks(chunks_dir, output_path):
    """合并所有翻译 Markdown chunk 为一个完整文件。

    Args:
        chunks_dir: chunks 目录路径
        output_path: 输出 Markdown 文件路径

    Returns:
        (merged_text, failed_chunks): 合并文本和失败的chunk列表
    """
    manifest_path = os.path.join(chunks_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print(f"错误: manifest.json 不存在: {manifest_path}")
        sys.exit(1)

    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    all_parts = []
    chunks = manifest.get("chunks", [])
    failed_chunks = []

    for i, chunk_info in enumerate(chunks):
        # 支持新格式 .md 和旧格式 .json 回退
        chunk_base = chunk_info["file"].replace(".txt", "_translated")
        chunk_md = os.path.join(chunks_dir, chunk_base + ".md")
        chunk_json = os.path.join(chunks_dir, chunk_base + ".json")

        # 优先 .md，回退 .json
        if os.path.exists(chunk_md):
            chunk_path = chunk_md
        elif os.path.exists(chunk_json):
            print(f"  [{i}/{len(chunks)-1}] {chunk_base}: 使用旧格式 JSON（建议重新翻译）")
            chunk_path = chunk_json
        else:
            print(f"  警告: 翻译文件不存在: {chunk_md}")
            failed_chunks.append(chunk_base + ".md")
            continue

        # 质量验证
        exit_code, msgs = validate_chunk(chunk_path)
        for m in msgs:
            print(f"    {m}")

        if exit_code >= 2:
            print(f"  [{i}/{len(chunks)-1}] {os.path.basename(chunk_path)}: ❌ 质量验证失败，跳过")
            failed_chunks.append(os.path.basename(chunk_path))
            continue

        with open(chunk_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()

        if not content:
            print(f"  警告: {os.path.basename(chunk_path)} 内容为空")
            failed_chunks.append(os.path.basename(chunk_path))
            continue

        all_parts.append(content)
        print(f"  [{i}/{len(chunks)-1}] {os.path.basename(chunk_path)}: ✓ ({len(content)} 字符)")

    # 合并参考文献
    refs_md = os.path.join(chunks_dir, "refs_translated.md")
    refs_json = os.path.join(chunks_dir, "refs_translated.json")

    for refs_path in [refs_md, refs_json]:
        if os.path.exists(refs_path):
            with open(refs_path, 'r', encoding='utf-8') as f:
                refs_content = f.read().strip()
            if refs_content:
                all_parts.append(refs_content)
                print(f"  参考文献: ✓ ({len(refs_content)} 字符)")
            break

    # 写出合并后的 Markdown
    merged = '\n\n'.join(all_parts)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(merged)

    print(f"\n合并完成: {output_path}")
    print(f"  共 {len(merged)} 字符, {len(all_parts)} 个部分")

    if failed_chunks:
        print(f"  ❌ 失败 chunk: {failed_chunks}")

    return merged, failed_chunks


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python merge_chunks.py <chunks目录> <输出Markdown>")
        sys.exit(1)
    text, failed = merge_chunks(sys.argv[1], sys.argv[2])
    if failed:
        sys.exit(1)
