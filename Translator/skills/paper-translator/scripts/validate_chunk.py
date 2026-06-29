#!/usr/bin/env python3
"""验证翻译 chunk 的内容质量。

用法:
    python validate_chunk.py <chunk文件.md> [--strict]

退出码: 0=通过, 1=警告, 2=严重错误
"""
import sys
import os
import re


def validate_chunk(filepath, strict=False):
    """验证单个 chunk 文件质量。

    Returns:
        (exit_code, messages): 0=通过, 1=警告, 2=错误
    """
    messages = []

    if not os.path.exists(filepath):
        return 2, [f"错误: 文件不存在: {filepath}"]

    size = os.path.getsize(filepath)
    if size < 100:
        return 2, [f"错误: 文件过小 ({size} 字节): {filepath}"]

    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    exit_code = 0

    # --- 重复检测 ---
    sentences = re.split(r'[。！？\n]', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    if sentences:
        from collections import Counter
        counts = Counter(sentences)
        repeated = {s: c for s, c in counts.items() if c >= 3}

        if repeated:
            total = len(sentences)
            repeat_count = sum(c - 1 for c in repeated.values())
            ratio = repeat_count / total if total > 0 else 0

            for s, c in list(repeated.items())[:3]:
                messages.append(f"警告: 句子重复{c}次: {s[:50]}...")

            if ratio > 0.3:
                messages.append(f"错误: 重复占比 {ratio:.0%} > 30%")
                exit_code = 2
            elif exit_code < 1:
                exit_code = 1

    # --- 乱码检测 ---
    # 连续非中英文、非标点、非数字字符 > 20 个
    garbled = re.findall(r'[^\u4e00-\u9fff\u3000-\u303fa-zA-Z0-9\s.,;:!?，。；：！？、""''（）()\[\]{}<>《》\-+=/\\@#$%^&*~`|_\n\r\t]{20,}', text)
    if garbled:
        for g in garbled[:2]:
            messages.append(f"错误: 疑似乱码: {g[:40]}...")
        exit_code = 2

    # --- 基本完整性 ---
    char_count = len(text)
    cn_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    if cn_chars < 10 and char_count > 200:
        messages.append(f"警告: 中文字符极少 ({cn_chars})，可能未翻译")
        if exit_code < 1:
            exit_code = 1

    if not messages:
        messages.append("通过: 质量检查正常")

    return exit_code, messages


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python validate_chunk.py <chunk文件> [--strict]")
        sys.exit(1)

    filepath = sys.argv[1]
    strict = "--strict" in sys.argv
    code, msgs = validate_chunk(filepath, strict)

    for m in msgs:
        print(f"  {m}")

    sys.exit(code)
