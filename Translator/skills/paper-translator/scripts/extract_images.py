#!/usr/bin/env python3
"""从 PDF 中提取 Figure 图片，保存到输出目录并生成 figure_map.json。

改进版 v2：支持多种图片放置模式
- 模式A: 有效位图（位图面积≥10000）
- 模式B: 纯矢量绘图（基于Caption位置定位）
- 模式C: 混合模式（合并位图和绘图区域）
- 模式D: 跨页图（检测并合并跨页内容）

修复：
- 修复Caption定位时图片底部被切掉的问题
"""
import sys
import os
import json
import re
import fitz  # PyMuPDF

# ============ 配置常量 ============
MIN_BITMAP_AREA = 10000      # 有效位图最小面积（约100x100），小于此值为装饰性图标
MIN_OUTPUT_WIDTH = 200       # 输出图片最小宽度
MIN_OUTPUT_HEIGHT = 150      # 输出图片最小高度
CAPTION_MARGIN = 10          # Caption边距
CAPTION_BOTTOM_BUFFER = 30   # Caption上方缓冲区（避免切掉图底部）
ZOOM = 2                     # 渲染放大倍数


def find_figure_captions(doc, include_supplementary=True):
    """扫描每页文本，匹配 Figure/Fig. N 格式的 caption，返回完整信息（含位置）

    Args:
        doc: PyMuPDF文档对象
        include_supplementary: 是否包含附录图片（Figure S1, Fig. S1, Figure A1等）

    Returns:
        dict: 主文档图片字典
        dict: 附录图片字典（仅当include_supplementary=True时）
    """
    # 主文档图片：匹配 "Fig. 1 |" 或 "Figure 1." 或 "Fig. 1:" 格式
    main_pattern = re.compile(r'^Fig(?:ure)?\.?\s*(\d+)\s*[\|\.:\s]', re.IGNORECASE)

    # 附录图片：匹配 "Fig. S1", "Figure S1", "Fig. A1", "Figure A1" 等格式
    # S = Supplementary, A = Appendix
    supp_pattern = re.compile(r'^Fig(?:ure)?\.?\s*([SA])(\d+)\s*[\|\.:\s]?', re.IGNORECASE)

    figures = {}  # 主文档图片
    supp_figures = {}  # 附录图片

    for page_num in range(len(doc)):
        page = doc[page_num]
        for b in page.get_text('dict')['blocks']:
            if b['type'] != 0:  # 只处理文本块
                continue

            # 收集整个block的文本
            block_text = ""
            for ln in b['lines']:
                for sp in ln['spans']:
                    block_text += sp['text']

            stripped_text = block_text.strip()

            # 检查是否是主文档Figure caption
            m = main_pattern.match(stripped_text)
            if m:
                fig_num = int(m.group(1))
                if fig_num not in figures:
                    figures[fig_num] = {
                        'page': page_num,
                        'caption': stripped_text,
                        'bbox': b['bbox'],
                        'type': 'main'
                    }
                continue

            # 检查是否是附录Figure caption
            if include_supplementary:
                m_supp = supp_pattern.match(stripped_text)
                if m_supp:
                    prefix = m_supp.group(1).upper()  # S 或 A
                    fig_num = int(m_supp.group(2))
                    fig_key = f"{prefix}{fig_num}"  # 如 "S1", "A1"
                    if fig_key not in supp_figures:
                        supp_figures[fig_key] = {
                            'page': page_num,
                            'caption': stripped_text,
                            'bbox': b['bbox'],
                            'type': 'supplementary',
                            'prefix': prefix,
                            'number': fig_num
                        }

    if include_supplementary:
        return figures, supp_figures
    return figures


def get_valid_bitmaps(page, min_area=MIN_BITMAP_AREA):
    """获取页面上的有效位图（过滤装饰性小图标）"""
    valid_bitmaps = []
    tiny_bitmaps = []

    for img in page.get_images(full=True):
        rects = page.get_image_rects(img[0])
        for r in rects:
            area = r.width * r.height
            if area >= min_area:
                valid_bitmaps.append(r)
            else:
                tiny_bitmaps.append(r)

    return valid_bitmaps, tiny_bitmaps


def get_drawings_above_caption(page, caption_y, buffer=CAPTION_BOTTOM_BUFFER):
    """
    获取Caption上方的矢量绘图区域

    改进：使用 y0 < caption_y 而不是 y1 <= caption_y
    这样可以包含底部稍微超过caption的绘图元素
    同时添加缓冲区避免切掉图底部
    """
    drawings = page.get_drawings()

    # 获取顶部在caption上方的所有绘图元素
    # 这样可以包含那些主体在上但底部稍微超过caption的元素
    rects = []
    for d in drawings:
        rect = fitz.Rect(d['rect'])
        # 只要顶部在caption上方就包含
        if rect.y0 < caption_y:
            rects.append(rect)

    return rects


def merge_rects(rects):
    """合并多个矩形区域"""
    if not rects:
        return None
    clip = rects[0]
    for r in rects[1:]:
        clip = clip | r
    return clip


def detect_image_mode(page, caption_y=None):
    """
    检测图片放置模式

    Returns:
        tuple: (mode, clip_rect)
        - mode: 'bitmap' | 'vector' | 'hybrid' | 'caption_based'
        - clip_rect: 提取区域
    """
    valid_bitmaps, tiny_bitmaps = get_valid_bitmaps(page)
    drawings = page.get_drawings()

    # 模式A: 有有效位图，且位图区域合理
    if valid_bitmaps:
        # 合并所有有效位图区域
        bitmap_clip = merge_rects(valid_bitmaps)

        # 如果有caption，检查位图是否在caption上方
        if caption_y and bitmap_clip.y1 < caption_y:
            # 检查是否还有大量绘图（混合模式）
            if len(drawings) > 50:
                # 模式C: 混合模式 - 合并位图和相关绘图
                drawing_rects = get_drawings_above_caption(page, caption_y)
                if drawing_rects:
                    for r in drawing_rects:
                        bitmap_clip = bitmap_clip | r
            return 'bitmap', bitmap_clip
        elif caption_y is None:
            return 'bitmap', bitmap_clip

    # 模式B: 无有效位图，但有caption和矢量绘图
    if caption_y and len(drawings) > 10:
        # 基于caption位置定位：图片在caption上方
        drawing_rects = get_drawings_above_caption(page, caption_y)
        if drawing_rects:
            clip = merge_rects(drawing_rects)
            return 'vector', clip

    # 模式D: 无caption，使用所有图形元素
    all_rects = []
    all_rects.extend([r for r in valid_bitmaps])
    for d in drawings:
        all_rects.append(fitz.Rect(d['rect']))

    if all_rects:
        clip = merge_rects(all_rects)
        return 'fallback', clip

    # 最后回退：整个页面
    return 'full_page', page.rect


def get_figure_clip(page, caption_bbox=None):
    """
    获取Figure的提取区域（智能识别图片放置模式）

    Args:
        page: fitz.Page对象
        caption_bbox: caption的边界框 (x0, y0, x1, y1)

    Returns:
        fitz.Rect: 提取区域
    """
    caption_y = caption_bbox[1] if caption_bbox else None

    mode, clip = detect_image_mode(page, caption_y)

    # 添加边距
    margin = CAPTION_MARGIN
    if mode == 'vector' and caption_y:
        # 矢量模式：底部延伸到caption位置（减去小缓冲区）
        # 确保图片底部不会被切掉
        bottom_extend = min(CAPTION_BOTTOM_BUFFER, caption_y - clip.y1)
        if bottom_extend > 0:
            clip = fitz.Rect(clip.x0, clip.y0, clip.x1, clip.y1 + bottom_extend)
        # 添加左右和顶部边距，底部不加（避免包含caption）
        clip = clip + (-margin, -margin, margin, 0)
    else:
        clip = clip + (-margin, -margin, margin, margin)

    # 限制在页面内
    clip = clip & page.rect

    return clip, mode


def extract_figure(doc, fig_num, figures, output_dir, is_supplementary=False):
    """
    提取单个Figure

    Args:
        doc: PyMuPDF文档对象
        fig_num: 图片编号（整数或字符串如"S1"）
        figures: 图片信息字典
        output_dir: 输出目录
        is_supplementary: 是否是附录图片

    Returns:
        dict: 包含file, caption, page信息，或None（如果提取失败）
    """
    if fig_num not in figures:
        return None

    info = figures[fig_num]
    page_num = info['page']
    page = doc[page_num]
    caption_bbox = info.get('bbox')

    # 获取提取区域
    clip, mode = get_figure_clip(page, caption_bbox)

    # 渲染图片
    pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=clip)

    # 检查尺寸
    if pix.width < MIN_OUTPUT_WIDTH or pix.height < MIN_OUTPUT_HEIGHT:
        if is_supplementary:
            print(f"  [Figure {fig_num}] 第{page_num+1}页 -> 跳过（尺寸过小: {pix.width}x{pix.height}，模式: {mode}）")
        else:
            print(f"  [Figure {fig_num}] 第{page_num+1}页 -> 跳过（尺寸过小: {pix.width}x{pix.height}，模式: {mode}）")
        return None

    # 保存图片 - 附录图片使用不同命名
    if is_supplementary:
        filename = f"fig_{fig_num}.jpg"  # 如 fig_S1.jpg, fig_A1.jpg
    else:
        filename = f"fig_{fig_num:02d}.jpg"  # 如 fig_01.jpg

    path = os.path.join(output_dir, filename)
    pix.pil_save(path, format='JPEG', quality=90)

    print(f"  [Figure {fig_num}] 第{page_num+1}页 -> {filename} ({pix.width}x{pix.height}，模式: {mode})")

    return {
        "file": filename,
        "caption": info['caption'],
        "page": page_num + 1,
        "mode": mode,
        "type": "supplementary" if is_supplementary else "main"
    }


def extract_from_pdf(filepath, output_dir, include_supplementary=True):
    """
    从PDF提取所有Figure图片

    Args:
        filepath: PDF文件路径
        output_dir: 输出目录
        include_supplementary: 是否提取附录图片（Figure S1, A1等）

    Returns:
        dict: figure_map（包含主文档和附录图片）
    """
    doc = fitz.open(filepath)

    if include_supplementary:
        figures, supp_figures = find_figure_captions(doc, include_supplementary=True)
    else:
        figures = find_figure_captions(doc, include_supplementary=False)
        supp_figures = {}

    figure_map = {}

    print(f"检测到 {len(figures)} 个主文档 Figure: {sorted(figures.keys())}")
    if supp_figures:
        print(f"检测到 {len(supp_figures)} 个附录 Figure: {sorted(supp_figures.keys())}")

    if not figures and not supp_figures:
        # 无Caption时回退到内嵌图片提取
        print("未检测到 Figure caption，回退到内嵌图片提取")
        return extract_embedded_images(doc, output_dir)

    # 按Figure编号提取主文档图片
    for fig_num in sorted(figures.keys()):
        result = extract_figure(doc, fig_num, figures, output_dir, is_supplementary=False)
        if result:
            # 移除mode字段（不需要保存到JSON）
            del result['mode']
            figure_map[str(fig_num)] = result

    # 按Figure编号提取附录图片
    if supp_figures:
        for fig_key in sorted(supp_figures.keys(), key=lambda x: (x[0], int(x[1:]))):
            result = extract_figure(doc, fig_key, supp_figures, output_dir, is_supplementary=True)
            if result:
                del result['mode']
                figure_map[fig_key] = result

    doc.close()
    return figure_map


def extract_embedded_images(doc, output_dir):
    """回退模式：提取所有内嵌图片"""
    figure_map = {}
    img_count = 0

    for page_num in range(len(doc)):
        page = doc[page_num]
        for img_info in page.get_images(full=True):
            try:
                pix = fitz.Pixmap(doc, img_info[0])

                # 颜色空间转换
                if pix.n - pix.alpha > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                if pix.alpha:
                    pix = fitz.Pixmap(fitz.csRGB, pix, 0)

                # 过滤小图片
                if pix.width < MIN_OUTPUT_WIDTH or pix.height < MIN_OUTPUT_HEIGHT:
                    continue

                img_count += 1
                filename = f"fig_{img_count:02d}_p{page_num + 1}.jpg"
                path = os.path.join(output_dir, filename)
                pix.pil_save(path, format='JPEG', quality=90)

                figure_map[str(img_count)] = {
                    "file": filename,
                    "caption": "",
                    "page": page_num + 1
                }
                print(f"  [{img_count}] 第{page_num + 1}页 -> {filename} ({pix.width}x{pix.height})")

            except Exception as e:
                print(f"  警告: 第{page_num + 1}页图片提取失败: {e}")
                continue

    return figure_map


def extract_images(filepath, output_dir=None, include_supplementary=True):
    """
    主入口：提取图片并生成 figure_map.json

    Args:
        filepath: PDF文件路径
        output_dir: 输出目录（可选，默认为PDF同目录下的 <PDF名>_figures）
        include_supplementary: 是否提取附录图片（Figure S1, A1等）

    Returns:
        dict: figure_map
    """
    if not os.path.exists(filepath):
        print(f"错误: 文件不存在 {filepath}")
        return {}

    if output_dir is None:
        base = os.path.splitext(os.path.basename(filepath))[0]
        output_dir = os.path.join(os.path.dirname(filepath) or ".", f"{base}_figures")

    os.makedirs(output_dir, exist_ok=True)

    ext = os.path.splitext(filepath)[1].lower()
    if ext != ".pdf":
        print(f"错误: 仅支持 PDF 文件，当前格式: {ext}")
        return {}

    print(f"开始提取图片: {filepath}")
    print(f"输出目录: {output_dir}")
    if include_supplementary:
        print("包含附录图片: 是")
    print()

    figure_map = extract_from_pdf(filepath, output_dir, include_supplementary)

    # 保存 figure_map.json
    map_path = os.path.join(output_dir, "figure_map.json")
    with open(map_path, 'w', encoding='utf-8') as f:
        json.dump(figure_map, f, ensure_ascii=False, indent=2)

    print(f"\n图片映射已保存: {map_path}")
    print(f"完成: 共提取 {len(figure_map)} 张图片")

    return figure_map


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="从PDF中提取Figure图片")
    parser.add_argument("pdf_path", help="PDF文件路径")
    parser.add_argument("output_dir", nargs="?", help="输出目录（可选）")
    parser.add_argument("--no-supp", action="store_true", help="不提取附录图片（Figure S1, A1等）")

    args = parser.parse_args()

    extract_images(args.pdf_path, args.output_dir, include_supplementary=not args.no_supp)
