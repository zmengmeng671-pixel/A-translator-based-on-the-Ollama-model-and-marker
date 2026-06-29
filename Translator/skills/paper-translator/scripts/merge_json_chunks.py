#!/usr/bin/env python3
"""合并分块翻译的 JSON 文件，返回合并后的元素列表。

用法:
    python merge_json_chunks.py <chunks目录>

读取 manifest.json，按 chunk 顺序合并所有 chunk_*_translated.json，
加上 refs_translated.json（如存在），输出合并后的元素列表。
合并前对每个 chunk 执行 JSON 格式验证，失败的 chunk 不合并。
"""
import sys
import os
import json


def _is_cjk(char):
    """判断字符是否为 CJK 字符（中文、日文、韩文等）。"""
    cp = ord(char)
    # CJK Unified Ideographs 及常见 CJK 区段
    return (0x4E00 <= cp <= 0x9FFF or   # CJK Unified Ideographs
            0x3400 <= cp <= 0x4DBF or   # CJK Unified Ideographs Extension A
            0x3000 <= cp <= 0x303F or   # CJK Symbols and Punctuation
            0xFF00 <= cp <= 0xFFEF or   # Halfwidth and Fullwidth Forms
            0x2E80 <= cp <= 0x2FDF or   # CJK Radicals Supplement
            0xF900 <= cp <= 0xFAFF or   # CJK Compatibility Ideographs
            0x2F00 <= cp <= 0x2FDF or   # Kangxi Radicals
            0x3040 <= cp <= 0x309F or   # Hiragana
            0x30A0 <= cp <= 0x30FF or   # Katakana
            0xAC00 <= cp <= 0xD7AF)     # Hangul Syllables


def sanitize_json_text(raw_text):
    """清理 JSON 文本中字符串值内的裸 ASCII 双引号。

    LLM 翻译时可能用 ASCII 双引号 "（U+0022）包裹中文词语（如"链接"），
    这会被 JSON 解析器误认为字符串边界，导致解析失败。
    本函数将 JSON 字符串值内部的裸双引号替换为 「」。

    策略：逐字符扫描，跟踪是否在 JSON 字符串内部，
    如果在字符串内部发现 "xxx" 模式（双引号之间全为 CJK 字符或常见标点），
    则替换为 「xxx」。
    """
    if raw_text.count('"') <= 10:
        # 引号太少不太可能有问题，快速检查
        try:
            json.loads(raw_text)
            return raw_text  # 已经是合法 JSON，无需处理
        except json.JSONDecodeError:
            pass

    result = []
    i = 0
    length = len(raw_text)
    in_string = False

    while i < length:
        ch = raw_text[i]

        if not in_string:
            result.append(ch)
            if ch == '"':
                # 检查前面是否是转义反斜杠
                # 计算前面连续反斜杠数
                num_backslashes = 0
                j = len(result) - 2
                while j >= 0 and result[j] == '\\':
                    num_backslashes += 1
                    j -= 1
                if num_backslashes % 2 == 0:
                    in_string = True
            i += 1
        else:
            # 在字符串内部
            if ch == '\\':
                # 转义字符，直接保留
                result.append(ch)
                i += 1
                if i < length:
                    result.append(raw_text[i])
                    i += 1
                continue

            if ch == '"':
                # 可能是字符串结束，也可能是内部的裸双引号
                # 向后看：如果 " 后面紧跟 CJK 字符，说明这是内部引号
                # 检查是否为 "中文内容..." 模式
                # 向前看：检查前一个字符是否为 CJK
                prev_char = result[-1] if result else ''
                next_idx = i + 1

                # 判断这是否是字符串结束的双引号
                # 字符串结束的标志：后面紧跟 , } ] : 或空白
                is_string_end = False
                if next_idx < length:
                    next_char = raw_text[next_idx]
                    if next_char in (',', '}', ']', ':', '\n', '\r', ' ', '\t'):
                        is_string_end = True
                else:
                    is_string_end = True

                if is_string_end:
                    # 这是字符串结束的双引号
                    result.append(ch)
                    in_string = False
                    i += 1
                else:
                    # 这是字符串内部的裸双引号，需要替换
                    # 向前找匹配的开始引号，向后找匹配的结束引号
                    # 模式："CJK内容"CJK 或 CJK"CJK内容"CJK
                    # 替换为 「CJK内容」

                    # 先检查这个引号和下一个引号之间的内容
                    end_quote_idx = -1
                    for k in range(next_idx, length):
                        if raw_text[k] == '"':
                            end_quote_idx = k
                            break

                    if end_quote_idx > 0:
                        # 检查两个引号之间的内容
                        inner = raw_text[next_idx:end_quote_idx]
                        # 检查内部内容是否主要为 CJK 字符/中文标点/短字符串
                        inner_is_cjk_content = len(inner) > 0 and len(inner) <= 20
                        if inner_is_cjk_content:
                            non_cjk_count = sum(1 for c in inner if not _is_cjk(c) and c not in '（）。，、：；！？—…·')
                            inner_is_cjk_content = (non_cjk_count / len(inner)) < 0.5

                        if inner_is_cjk_content:
                            # 替换为 「inner」
                            result.append('「')
                            i = next_idx
                            # 继续处理内部内容
                            while i < end_quote_idx:
                                result.append(raw_text[i])
                                i += 1
                            result.append('」')
                            i = end_quote_idx + 1  # 跳过结束引号
                        else:
                            # 不是 CJK 模式，可能是其他问题，保留原始引号但转义
                            result.append('\\"')
                            i += 1
                    else:
                        # 找不到配对引号，转义保留
                        result.append('\\"')
                        i += 1
            else:
                result.append(ch)
                i += 1

    return ''.join(result)


def load_json_safe(json_path):
    """安全加载 JSON 文件，自动修复字符串值中的裸 ASCII 双引号。

    Returns:
        (data, messages): data 为解析后的对象，messages 为修复消息列表
    """
    messages = []
    with open(json_path, 'r', encoding='utf-8') as f:
        raw_text = f.read()

    # 第一次尝试直接解析
    try:
        data = json.loads(raw_text)
        return data, messages
    except json.JSONDecodeError:
        pass

    # 直接解析失败，尝试清理后解析
    messages.append("  JSON 解析失败，尝试修复字符串中的裸双引号...")
    cleaned_text = sanitize_json_text(raw_text)
    try:
        data = json.loads(cleaned_text)
        # 修复成功，将修复后的内容写回文件
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        messages.append("  ✓ 已自动修复并保存")
        return data, messages
    except json.JSONDecodeError as e:
        messages.append(f"  修复后仍然失败: {e}")
        raise


def validate_json_chunk(json_path):
    """验证 JSON chunk 文件格式是否正确。

    Returns:
        (exit_code, messages, data): exit_code 0=正常, 1=警告, 2=错误;
                                     messages 为消息列表; data 为解析后的数据
    """
    messages = []

    try:
        data, load_msgs = load_json_safe(json_path)
        messages.extend(load_msgs)
    except json.JSONDecodeError as e:
        return 2, [f"JSON 解析错误: {e}"], None
    except Exception as e:
        return 2, [f"读取文件错误: {e}"], None

    if not isinstance(data, dict):
        return 2, ["JSON 根节点必须是对象"], None

    if 'elements' not in data:
        return 2, ["缺少 'elements' 字段"], None

    if not isinstance(data['elements'], list):
        return 2, ["'elements' 必须是数组"], None

    # 检查每个元素
    valid_types = {'title', 'citation', 'keywords', 'heading', 'paragraph',
                   'table', 'figure', 'formula', 'reference'}

    for i, elem in enumerate(data['elements']):
        if not isinstance(elem, dict):
            messages.append(f"元素 {i}: 不是对象")
            continue

        elem_type = elem.get('type')
        if not elem_type:
            messages.append(f"元素 {i}: 缺少 'type' 字段")
            continue

        if elem_type not in valid_types:
            messages.append(f"元素 {i}: 未知类型 '{elem_type}'")

        # 检查必需字段
        if elem_type == 'heading' and 'level' not in elem:
            messages.append(f"元素 {i}: heading 缺少 'level'")
        if elem_type == 'figure' and 'fig_id' not in elem:
            messages.append(f"元素 {i}: figure 缺少 'fig_id'")
        if elem_type == 'table':
            if 'headers' not in elem or 'rows' not in elem:
                messages.append(f"元素 {i}: table 缺少 'headers' 或 'rows'")

    # 如果有错误消息，返回警告级别
    if messages:
        return 1, messages, data

    return 0, [f"验证通过: {len(data['elements'])} 个元素"], data


def merge_json_chunks(chunks_dir):
    """合并所有翻译 JSON chunk 为元素列表。

    Args:
        chunks_dir: chunks 目录路径

    Returns:
        (all_elements, failed_chunks): 合并后的元素列表和失败的chunk列表
    """
    manifest_path = os.path.join(chunks_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print(f"错误: manifest.json 不存在: {manifest_path}")
        sys.exit(1)

    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)

    all_elements = []
    chunks = manifest.get("chunks", [])
    failed_chunks = []

    for i, chunk_info in enumerate(chunks):
        # 支持 JSON 格式
        chunk_base = chunk_info["file"].replace(".txt", "_translated")
        chunk_json = os.path.join(chunks_dir, chunk_base + ".json")

        if not os.path.exists(chunk_json):
            # 尝试回退到 Markdown 格式
            chunk_md = os.path.join(chunks_dir, chunk_base + ".md")
            if os.path.exists(chunk_md):
                print(f"  [{i}/{len(chunks)-1}] {chunk_base}: 使用旧格式 Markdown（建议重新翻译为 JSON）")
                # 这里可以添加 Markdown 转 JSON 的逻辑，暂时跳过
                failed_chunks.append(chunk_base + ".md (旧格式)")
                continue
            else:
                print(f"  警告: 翻译文件不存在: {chunk_json}")
                failed_chunks.append(chunk_base + ".json")
                continue

        # JSON 格式验证（同时解析数据）
        exit_code, msgs, data = validate_json_chunk(chunk_json)
        for m in msgs:
            print(f"    {m}")

        if exit_code >= 2:
            print(f"  [{i}/{len(chunks)-1}] {os.path.basename(chunk_json)}: ❌ JSON 验证失败，跳过")
            failed_chunks.append(os.path.basename(chunk_json))
            continue

        elements = data.get('elements', [])
        if not elements:
            print(f"  警告: {os.path.basename(chunk_json)} 元素列表为空")
            failed_chunks.append(os.path.basename(chunk_json))
            continue

        all_elements.extend(elements)
        print(f"  [{i}/{len(chunks)-1}] {os.path.basename(chunk_json)}: ✓ ({len(elements)} 个元素)")

    # 合并附录 chunk（supp_chunk_*_translated.json）
    import glob as _glob
    supp_files = sorted(_glob.glob(os.path.join(chunks_dir, "supp_chunk_*_translated.json")))
    if supp_files:
        for j, supp_json in enumerate(supp_files):
            try:
                data, load_msgs = load_json_safe(supp_json)
                for m in load_msgs:
                    print(f"    {m}")
            except json.JSONDecodeError as e:
                print(f"  警告: {os.path.basename(supp_json)} 解析失败: {e}")
                failed_chunks.append(os.path.basename(supp_json))
                continue
            supp_elements = data.get('elements', [])
            if supp_elements:
                all_elements.extend(supp_elements)
                print(f"  附录 [{j}/{len(supp_files)-1}] {os.path.basename(supp_json)}: ✓ ({len(supp_elements)} 个元素)")

    # 合并参考文献
    refs_json = os.path.join(chunks_dir, "refs_translated.json")
    refs_md = os.path.join(chunks_dir, "refs_translated.md")

    if os.path.exists(refs_json):
        try:
            data, load_msgs = load_json_safe(refs_json)
            for m in load_msgs:
                print(f"    {m}")
        except json.JSONDecodeError as e:
            print(f"  警告: refs_translated.json 解析失败: {e}")
            failed_chunks.append("refs_translated.json")
            data = {'elements': []}
        refs_elements = data.get('elements', [])
        if refs_elements:
            all_elements.extend(refs_elements)
            print(f"  参考文献: ✓ ({len(refs_elements)} 个元素)")
    elif os.path.exists(refs_md):
        print(f"  警告: refs_translated.md 为旧格式，建议重新翻译为 JSON")
        failed_chunks.append("refs_translated.md (旧格式)")

    print(f"\n合并完成: 共 {len(all_elements)} 个元素, 来自 {len(chunks)} 个 chunk")

    if failed_chunks:
        print(f"  ❌ 失败 chunk: {failed_chunks}")

    return all_elements, failed_chunks


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python merge_json_chunks.py <chunks目录>")
        sys.exit(1)

    elements, failed = merge_json_chunks(sys.argv[1])
    if failed:
        sys.exit(1)
    else:
        print(f"\n成功合并 {len(elements)} 个元素")
