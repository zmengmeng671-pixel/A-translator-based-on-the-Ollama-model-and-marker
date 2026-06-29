# Paper Translator — 科研论文英译中翻译器

将英文学术论文 PDF 翻译为格式规范的中文 Word 文档（DOCX），自动嵌入原文图片，保持学术规范。支持单篇翻译与批量串行处理。

> 这是一个 [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) 的自定义 Skill（user-invocable skill）。翻译由 Claude 大模型完成，本地脚本负责 PDF 解析、章节切分、图片提取与 DOCX 生成。

---

## 功能特性

- **全文翻译**：标题、摘要、正文、表格、图注、附录全部翻译，参考文献保留英文
- **格式还原**：自动按 Word 学术规范排版（宋体/Times New Roman、字号字距、表头底色、图注居中）
- **图片嵌入**：提取 PDF 中的 Figure 1/2/... 与 Figure S1/A1（附录），按顺序插入译文对应位置
- **公式渲染**：LaTeX → OMML，Word 中显示为原生数学公式
- **批量串行**：支持多 PDF 串行翻译，每篇完成即保存 DOCX，单篇失败不影响其他
- **附录识别**：自动识别 Supplementary / SI / Appendix 等附录章节并合并到主译文
- **学科术语**：内置地理、生态、水文、遥感、气候、统计领域术语表（可扩展）

---

## 系统要求

| 项目 | 要求 |
|------|------|
| Claude Code | 已安装并可正常使用（Claude 模型由其管理） |
| Python | 3.8 及以上 |
| 操作系统 | Windows / macOS / Linux 均可 |

---

## 安装步骤

### 1. 放置 skill 文件

将 `paper-translator` 整个文件夹解压到 Claude Code 的 skills 目录：

- **Windows**：`C:\Users\<你的用户名>\.claude\skills\paper-translator\`
- **macOS / Linux**：`~/.claude/skills/paper-translator/`

放置完成后目录结构应为：

```
~/.claude/skills/paper-translator/
├── SKILL.md
├── README.md            ← 本文件
├── references/
│   └── terminology.md   ← 学科术语表
└── scripts/             ← 12 个 Python 脚本
    ├── extract_images.py
    ├── translate.py
    ├── read_pdf.py
    ├── markdown_to_docx.py
    ├── json_to_docx.py
    ├── latex_to_omml.py
    ├── merge_to_docx.py
    ├── merge_chunks.py
    ├── merge_json_chunks.py
    ├── split_sections.py
    ├── generate_docx.py
    └── validate_chunk.py
```

### 2. 安装 Python 依赖

```bash
pip install pymupdf python-docx pillow lxml latex2mathml
```

| 包 | 用途 |
|------|------|
| `pymupdf` | PDF 文本与图片提取 |
| `python-docx` | 生成 Word 文档 |
| `pillow` | 图片处理 |
| `lxml` | OOXML 解析 |
| `latex2mathml` | LaTeX 公式转 OMML |

### 3. ⚠️ 修改 SKILL.md 中的硬编码路径

**SKILL.md 内的脚本调用使用了原作者的绝对路径**，例如：

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\translate.py" prepare "$ARGUMENTS"
```

请用文本编辑器打开 `SKILL.md`，将所有出现的：

```
C:\Users\nuanqituan\.claude\skills\paper-translator\
```

**全文替换**为你自己的 skills 路径，例如：

- Windows：`C:\Users\你的用户名\.claude\skills\paper-translator\`
- macOS / Linux：`~/.claude/skills/paper-translator/`（路径中含反斜杠需改为正斜杠）

> 共需替换约 5 处。

### 4. 重启 Claude Code

让 Claude Code 重新加载 skill 配置。

---

## 使用方法

在 Claude Code 中直接用自然语言触发即可，无需手动调用脚本。

### 单篇翻译

```
翻译这篇论文 D:\papers\demo.pdf
```

或使用斜杠命令：

```
/paper-translator D:\papers\demo.pdf
```

### 批量翻译（多文件）

用分号分隔多个路径：

```
批量翻译这些PDF：D:\papers\a.pdf; D:\papers\b.pdf; D:\papers\c.pdf
```

### 批量翻译（整个文件夹）

```
翻译这个文件夹下所有PDF：D:\papers\
```

> 多个 PDF 会**串行逐一处理**：完成一篇并保存 DOCX 后，再开始下一篇，避免输出 token 限制和中间结果丢失。

---

## 输出说明

每篇 PDF 在其同目录下生成：

| 文件/目录 | 说明 |
|----------|------|
| `【论文翻译】-原英文题目中文题目.docx` | 最终翻译结果（主交付文件） |
| `<PDF名>_figures/` | 提取的原文图片（中间产物，可删除） |
| `<PDF名>_chunks/` | 章节切分与翻译 JSON（中间产物，可删除） |

---

## 排版规范（DOCX）

| 元素 | 字体 | 字号 | 备注 |
|------|------|------|------|
| 论文标题 | 宋体 / Times New Roman | 14pt | 加粗 |
| 一/二/三级标题 | 宋体 / Times New Roman | 12pt | 加粗 |
| 正文 | 宋体 / Times New Roman | 10.5pt | 首行缩进 2 字符，1.5 倍行距 |
| 表头 | 宋体 / Times New Roman | 11pt | 加粗，浅蓝底色 |
| 图注 | 宋体 / Times New Roman | 10pt | 居中 |
| 公式 | Cambria Math | 12pt | 居中（OMML 原生渲染） |
| 参考文献 | Times New Roman | 10pt | 保留英文原文 |
| 页面 | — | — | A4，上下 2.54cm，左右 3.17cm |

---

## 注意事项

1. **路径硬编码**：见安装步骤 3，必须修改。
2. **学科术语**：默认覆盖地理 / 生态 / 水文 / 遥感 / 气候 / 统计领域。其他学科建议自行扩展 `references/terminology.md`。
3. **参考文献**：始终保留英文原文，不翻译，但仍嵌入 DOCX。
4. **附录处理**：`Supplementary` / `SI` / `Appendix` 等关键词自动识别；附录图编号为 `S1` / `A1` 等。
5. **翻译质量**：本质上由 Claude 大模型完成，效果取决于所用模型（建议 Claude Opus 系列）。
6. **隐私**：所有 PDF 文本会通过 Claude Code 发送给 Anthropic 进行翻译，处理保密论文前请确认你的合规要求。

---

## 常见问题

**Q：报错 `ModuleNotFoundError: No module named 'fitz'`？**
A：`pymupdf` 未安装，执行 `pip install pymupdf`。

**Q：DOCX 中公式显示为乱码？**
A：检查 `latex2mathml` 是否正确安装；公式必须用 `$...$`（行内）或 `$$...$$`（独立）包裹。

**Q：图片没有插入到译文里？**
A：确认 `<PDF名>_figures/` 目录里有图片文件；若 PDF 没有 "Figure X" 字样的图注，可能识别不到。

**Q：批量翻译中途中断了怎么办？**
A：每篇 PDF 独立处理，已完成的 DOCX 已经保存。中断后直接对未完成的 PDF 重新发起翻译即可。

**Q：能跑在 Mac/Linux 上吗？**
A：可以。修改 SKILL.md 中的路径分隔符即可（Windows `\` → Unix `/`）。

---

## 目录结构总览

```
paper-translator/
├── SKILL.md                       # Skill 主配置，包含触发词、工作流、排版规范
├── README.md                      # 本文件
├── references/
│   └── terminology.md             # 地理/生态/水文/遥感/气候/统计学科术语表（~47KB）
└── scripts/
    ├── translate.py               # 主入口：prepare / finish / status 三种子命令
    ├── read_pdf.py                # 读取 PDF 全文 + 术语预扫描
    ├── extract_images.py          # 提取 Figure 图片（主文档 + 附录）
    ├── split_sections.py          # 按章节切分全文为 chunks
    ├── validate_chunk.py          # JSON chunk 格式与完整性校验
    ├── merge_chunks.py            # 合并 markdown chunks（旧版）
    ├── merge_json_chunks.py       # 合并 JSON chunks（当前版本）
    ├── merge_to_docx.py           # 已翻译 JSON → DOCX（独立合并入口）
    ├── markdown_to_docx.py        # Markdown → DOCX 转换器
    ├── json_to_docx.py            # JSON elements → DOCX 转换器
    ├── generate_docx.py           # DOCX 样式与排版底层
    └── latex_to_omml.py           # LaTeX 公式 → Word OMML
```

---

## 反馈与改进

如发现 bug、想扩展学科术语表，或希望适配其他学位规范，欢迎在分享者那边反馈。
