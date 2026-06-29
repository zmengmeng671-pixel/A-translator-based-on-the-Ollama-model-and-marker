#!/usr/bin/env python3
"""LaTeX 公式转 Word OMML（Office Math Markup Language）模块。

转换路线：LaTeX → MathML → OMML → 插入 docx XML

依赖：
    pip install latex2mathml lxml python-docx

用法：
    from latex_to_omml import add_formula_omml

    # 独立公式（居中显示）
    add_formula_omml(doc, "$$\\frac{dy}{dx} = \\lim_{\\Delta x \\to 0}$$")

    # 行内公式
    add_formula_omml(doc, "$E = mc^2$")
"""
import os
import re
import copy
from lxml import etree

from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ============================================================
# MML2OMML.XSL 查找与加载
# ============================================================

_XSLT_TRANSFORM = None  # 缓存 XSLT transform 对象


def _find_mml2omml_xsl():
    """查找 Microsoft Office 的 MML2OMML.XSL 文件。

    搜索顺序：
    1. 同目录下的 MML2OMML.XSL（手动放置的副本）
    2. Microsoft Office 安装目录
    """
    # 1. 同目录下
    script_dir = os.path.dirname(os.path.abspath(__file__))
    local_xsl = os.path.join(script_dir, "MML2OMML.XSL")
    if os.path.exists(local_xsl):
        return local_xsl

    # 2. Office 安装目录（Windows）
    office_paths = [
        r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL",
        r"C:\Program Files (x86)\Microsoft Office\root\Office16\MML2OMML.XSL",
        r"C:\Program Files\Microsoft Office\root\Office15\MML2OMML.XSL",
        r"C:\Program Files (x86)\Microsoft Office\root\Office15\MML2OMML.XSL",
    ]
    for p in office_paths:
        if os.path.exists(p):
            return p

    return None


def _get_xslt_transform():
    """获取 XSLT transform 对象（带缓存）。"""
    global _XSLT_TRANSFORM
    if _XSLT_TRANSFORM is not None:
        return _XSLT_TRANSFORM

    xsl_path = _find_mml2omml_xsl()
    if not xsl_path:
        print("警告: 未找到 MML2OMML.XSL，公式将使用 Unicode 文本回退方案")
        return None

    try:
        xslt_doc = etree.parse(xsl_path)
        _XSLT_TRANSFORM = etree.XSLT(xslt_doc)
        return _XSLT_TRANSFORM
    except Exception as e:
        print(f"警告: 加载 MML2OMML.XSL 失败 ({e})，公式将使用 Unicode 文本回退方案")
        return None


# ============================================================
# LaTeX → MathML → OMML 转换
# ============================================================

def _clean_latex(text):
    """清理 LaTeX 文本，移除 $ 分隔符。"""
    text = text.strip()
    # 移除 $$ 或 $
    if text.startswith('$$') and text.endswith('$$'):
        text = text[2:-2].strip()
    elif text.startswith('$') and text.endswith('$'):
        text = text[1:-1].strip()
    return text


def _latex_to_mathml(latex_str):
    """将 LaTeX 转换为 MathML 字符串。"""
    import latex2mathml.converter
    try:
        mathml = latex2mathml.converter.convert(latex_str)
        return mathml
    except Exception as e:
        print(f"  警告: LaTeX → MathML 转换失败: {e}")
        print(f"  LaTeX: {latex_str[:80]}...")
        return None


def _mathml_to_omml(mathml_str):
    """将 MathML 转换为 OMML (lxml Element)。"""
    transform = _get_xslt_transform()
    if transform is None:
        return None

    try:
        mathml_tree = etree.fromstring(mathml_str.encode('utf-8'))
        omml_tree = transform(mathml_tree)
        return omml_tree.getroot()
    except Exception as e:
        print(f"  警告: MathML → OMML 转换失败: {e}")
        return None


def latex_to_omml_element(latex_str):
    """将 LaTeX 公式转换为 OMML XML 元素。

    Args:
        latex_str: LaTeX 公式字符串（可带或不带 $ 分隔符）

    Returns:
        lxml.etree.Element: OMML 元素，失败返回 None
    """
    cleaned = _clean_latex(latex_str)
    if not cleaned:
        return None

    mathml = _latex_to_mathml(cleaned)
    if not mathml:
        return None

    omml = _mathml_to_omml(mathml)
    return omml


# ============================================================
# Unicode 回退方案（从 json_to_docx.py 沿用）
# ============================================================

LATEX_UNICODE_MAP = {
    r'\alpha': '\u03b1', r'\beta': '\u03b2', r'\gamma': '\u03b3',
    r'\delta': '\u03b4', r'\epsilon': '\u03b5', r'\zeta': '\u03b6',
    r'\eta': '\u03b7', r'\theta': '\u03b8', r'\lambda': '\u03bb',
    r'\mu': '\u03bc', r'\nu': '\u03bd', r'\pi': '\u03c0',
    r'\rho': '\u03c1', r'\sigma': '\u03c3', r'\tau': '\u03c4',
    r'\phi': '\u03c6', r'\chi': '\u03c7', r'\psi': '\u03c8',
    r'\omega': '\u03c9', r'\Delta': '\u0394', r'\Sigma': '\u03a3',
    r'\Omega': '\u03a9', r'\Phi': '\u03a6', r'\Psi': '\u03a8',
    r'\pm': '\u00b1', r'\times': '\u00d7', r'\div': '\u00f7',
    r'\leq': '\u2264', r'\geq': '\u2265', r'\neq': '\u2260',
    r'\approx': '\u2248', r'\infty': '\u221e', r'\sum': '\u2211',
    r'\prod': '\u220f', r'\int': '\u222b', r'\partial': '\u2202',
    r'\nabla': '\u2207', r'\sqrt': '\u221a', r'\cdot': '\u00b7',
    r'\rightarrow': '\u2192', r'\leftarrow': '\u2190',
    r'\Rightarrow': '\u21d2', r'\Leftarrow': '\u21d0',
    r'\in': '\u2208', r'\notin': '\u2209', r'\subset': '\u2282',
    r'\supset': '\u2283', r'\cup': '\u222a', r'\cap': '\u2229',
    r'\forall': '\u2200', r'\exists': '\u2203',
}


def _convert_formula_unicode(text):
    """Unicode 回退：将 LaTeX 公式转换为可读的数学符号文本。"""
    result = text
    result = result.replace('$$', '').replace('$', '')

    for latex, uni in LATEX_UNICODE_MAP.items():
        result = result.replace(latex, uni)

    # 处理 \frac{a}{b} -> a/b
    result = re.sub(r'\\frac\{([^}]*)\}\{([^}]*)\}',
                    lambda m: f"({m.group(1)})/({m.group(2)})", result)
    result = re.sub(r'\\sqrt\{([^}]*)\}', r'√(\1)', result)

    # 清理剩余 LaTeX 命令
    result = re.sub(r'\\(?:text|mathrm|mathbf|mathit|boldsymbol|left|right)\b', '', result)
    result = result.replace(r'\quad', ' ').replace(r'\qquad', '  ')
    result = result.replace('\\', '')

    # 上下标
    sup_map = str.maketrans('0123456789+-=()',
                            '\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079'
                            '\u207a\u207b\u207c\u207d\u207e')
    sub_map = str.maketrans('0123456789+-=()',
                            '\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089'
                            '\u208a\u208b\u208c\u208d\u208e')
    result = re.sub(r'\^\{([a-zA-Z0-9])\}', lambda m: m.group(1).translate(sup_map), result)
    result = re.sub(r'_\{([a-zA-Z0-9])\}', lambda m: m.group(1).translate(sub_map), result)

    result = result.replace('{', '').replace('}', '')
    result = ' '.join(result.split())
    return result


# ============================================================
# 公式插入 docx 段落（公开 API）
# ============================================================

def add_formula_omml(doc, text, is_inline=False):
    """在 docx 文档中添加公式段落（优先使用 OMML 原生公式，失败则回退到 Unicode 文本）。

    Args:
        doc: python-docx Document 对象
        text: LaTeX 公式文本（可含 $ 或 $$ 分隔符）
        is_inline: 是否为行内公式（暂未使用，预留）

    Returns:
        paragraph: 添加的段落对象
    """
    # 判断是否为独立公式
    stripped = text.strip()
    is_display = stripped.startswith('$$')

    # 尝试 OMML 转换
    omml_elem = latex_to_omml_element(text)

    if omml_elem is not None:
        # 成功：插入 OMML 原生公式
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)

        # 将 OMML 元素插入段落 XML
        # OMML 输出的根元素通常是 <m:oMathPara> 或 <m:oMath>
        _insert_omml_into_paragraph(p, omml_elem)
        return p
    else:
        # 回退：使用 Unicode 文本
        formula_text = _convert_formula_unicode(text)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(formula_text)
        run.font.name = 'Cambria Math'
        run.font.size = Pt(12)
        run.italic = True
        return p


def _insert_omml_into_paragraph(paragraph, omml_elem):
    """将 OMML 元素插入到段落的 XML 中。

    XSLT 转换输出的结构可能是：
    - <m:oMathPara> 包含 <m:oMath>（独立公式）
    - <m:oMath>（行内公式）
    - 或者直接包含多个 <m:oMath> 子元素
    """
    MATH_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'

    p_elem = paragraph._p

    # 遍历 OMML 元素，找到所有 oMath 或 oMathPara 元素
    tag = etree.QName(omml_elem.tag).localname if omml_elem.tag else ''

    if tag == 'oMathPara' or tag == 'oMath':
        # 直接插入
        p_elem.append(copy.deepcopy(omml_elem))
    else:
        # 查找子元素中的 oMathPara 或 oMath
        found = False
        for child in omml_elem:
            child_tag = etree.QName(child.tag).localname if child.tag else ''
            if child_tag in ('oMathPara', 'oMath'):
                p_elem.append(copy.deepcopy(child))
                found = True

        if not found:
            # 最后尝试：把整个元素插入
            p_elem.append(copy.deepcopy(omml_elem))


# ============================================================
# 便捷测试
# ============================================================

if __name__ == "__main__":
    import sys
    from docx import Document

    test_formulas = [
        "$E = mc^2$",
        r"$$\frac{dy}{dx} = \lim_{\Delta x \to 0} \frac{f(x+\Delta x) - f(x)}{\Delta x}$$",
        r"$$NDVI = \frac{NIR - Red}{NIR + Red}$$",
        r"$$\sum_{i=1}^{n} x_i = x_1 + x_2 + \cdots + x_n$$",
        r"$$R^2 = 1 - \frac{\sum_{i=1}^{n}(y_i - \hat{y}_i)^2}{\sum_{i=1}^{n}(y_i - \bar{y})^2}$$",
        r"$$\theta(f) = \frac{|S_{xy}|^2}{S_{xx} \cdot S_{yy}}$$",
        r"$\alpha + \beta = \gamma$",
        r"$$\int_{a}^{b} f(x) \, dx$$",
    ]

    doc = Document()
    for i, formula in enumerate(test_formulas):
        p = doc.add_paragraph(f"公式 {i+1}:")
        add_formula_omml(doc, formula)

    output = "test_latex_omml.docx"
    doc.save(output)
    print(f"\n测试文件已生成: {output}")
    print(f"共测试 {len(test_formulas)} 个公式")
