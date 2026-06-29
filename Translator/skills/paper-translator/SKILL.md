---
name: paper-translator
description: 科研论文英译中翻译工具，将英文学术论文 PDF 翻译为格式规范的中文 Word 文档（DOCX），嵌入原文图片，保持学术规范。支持单个PDF翻译和批量并行翻译。适用于：翻译论文、论文翻译、translate paper、批量翻译。
user_invocable: true
trigger_phrases:
  - /paper-translator
  - 翻译论文
  - translate paper
  - 论文翻译
  - 翻译这篇论文
  - 帮我翻译论文
  - 批量翻译论文
  - 翻译这些PDF
  - 依次翻译
arguments:
  - name: pdf_path
    description: PDF 文件路径（单个文件路径，或多个文件路径用分号分隔，或文件夹路径）
    required: true
---

# 科研论文英译中翻译器

将英文学术论文 PDF 翻译为格式规范的中文 Word 文档（DOCX），嵌入原文图片。

## 输入

- `$ARGUMENTS` = PDF 文件路径

## 输出

- 同目录下生成 `【论文翻译】-英文题目中文题目.docx`

## 翻译者角色

你是一位精通英汉学术翻译的资深翻译专家，同时具备以下学科背景：
- 地理学家（自然地理、人文地理）
- 生态学家（植被生态、生态系统）
- 水文学家（水文过程、干旱研究）
- 遥感专家（卫星遥感、地理信息系统）
- 气候学家（气候变化、极端事件）
- 统计学家（时间序列分析、空间统计）

## 翻译严格规则（8条）

1. **全文翻译**：论文所有内容必须翻译，包括标题、摘要、正文、图表、结论、附录等，不遗漏任何部分
2. **参考文献不翻译但保留**：References / Bibliography 部分完全保留英文原文，但仍需导出到中文翻译文档的 docx 中
3. **引用编号保留**：文中引用格式 `[1]` 或 `(Author, Year)` 保持原样
4. **et al. 不翻译**：所有 "et al." 保持英文，永远不翻译为"等人"
5. **表格格式化**：翻译后的表格必须格式化为 Word 表格（表头加粗浅蓝底色）
6. **公式使用LaTeX格式**：数学公式统一使用LaTeX语法，如 `$E = mc^2$`（行内）或 `$$\frac{dy}{dx}$$`（独立公式）
7. **图片嵌入**：按图1到图n顺序插入翻译文档对应位置，包含图编号和翻译后的图名
8. **附录文档处理**：Supplementary Materials、Appendix、Supporting Information 等附录内容需翻译并嵌入图片，可能位于参考文献前后或独立文档
9. **引用格式行（citation）**：在英文标题和中文标题下方，必须添加一条标准的中文参考文献引用格式行，格式为：`作者. 文章英文标题[J]. 期刊名, 年份, 卷号(期号): 页码.`。作者姓名格式为姓全拼+名首字母大写，多位作者用逗号分隔。示例：`Wu Zhaoning, Wang Jiechen, Liu Yunzhi, Wang Zhenkang, Xu Ziyi. Global habitat hotspots and extinction vulnerability of terrestrial vertebrates[J]. Nature Sustainability, 2026, 9(3): 407-418.`。此信息从PDF首页的标题、作者、期刊名、年份、卷号、期号、页码中提取

## 翻译核心原则（4条）

### 1. 忠于原文
- **原汁原味**：翻译必须忠实于英文原文的含义和表达，不随意增删内容
- **语义完整**：保留原文的所有信息点，不遗漏任何关键内容
- **结构对应**：译文结构应与原文结构保持对应关系

### 2. 准确性
- **术语准确**：专业术语必须使用学科标准译法，参考 `references/terminology.md`
- **逻辑严谨**：保持原文的逻辑关系，因果、转折、递进等关系清晰
- **数据精确**：数字、单位、范围等必须与原文完全一致

### 3. 学术性
- **正式文体**：使用学术论文书面语，避免口语化、随意性表达
- **句式规范**：符合中文学术写作规范，不生搬硬套英文句式
- **表达专业**：使用领域内通用的专业表达方式

### 4. 一致性
- **术语统一**：同一术语全文使用统一译法，首次出现可标注英文原名
- **风格统一**：全文翻译风格保持一致，不前后矛盾
- **格式统一**：标点、空格、数字格式等保持全文一致

## 翻译风格要求

- 语言风格：学术论文中文写作规范，简洁准确，避免口语化
- 句式处理：长句适当拆分，保持原文语义完整，符合中文阅读习惯
- 被动语态：英文被动语态可转为中文主动语态或保留被动（视语境而定）
- 数字格式：保留原文数字格式和单位
- 缩写处理：首次出现时给出全称和缩写，如"归一化植被指数（NDVI）"，后续直接用缩写
- **标点符号规范**：
  - 中文环境使用中文标点符号（，。、；：""！？）
  - 英文环境使用英文标点符号（,. ;: ""!?）
  - 判断标准：句子主体为中文则用中文标点，主体为英文（如专有名词、公式、代码）则用英文标点
  - 示例：正确"研究区域位于内蒙古地区。" 错误"研究区域位于内蒙古地区."

## 不翻译的固定表达

以下内容在翻译时保持英文原文：
- `et al.`、`e.g.`、`i.e.`、`vs.`、`cf.`
- 数据集名称（如 MODIS、ERA5、CMIP6、CRU）
- 模型名称（如 CESM、WRF、CLM）
- 软件/工具名称（如 Python、R、MATLAB、ArcGIS、Google Earth Engine）
- 统计指标缩写（如 RMSE、R²、p-value、CI）
- **参考文献内容**：保持英文原文不翻译，但仍需包含在 Markdown 中并导出到 docx 文档

## 批量翻译模式（串行逐一处理）

### 触发条件

当检测到**超过1个PDF**需要翻译时，自动启用**串行逐一处理模式**。

### 处理原则

**重要**：每次只处理 **1个PDF**，完成翻译并导出 DOCX 后，再开始处理下一个。

```
PDF数量与处理方式：
├── 1个PDF → 直接执行单文件工作流（步骤1-5）
└── 多个PDF → 串行逐一处理，完成一个再开始下一个
```

### 为什么使用串行处理

Agent 并行处理模式存在以下问题：
1. **输出token限制**：后台Agent有输出token限制，学术论文翻译需要生成大量文本，容易超出限制导致任务失败
2. **上下文丢失**：Agent完成后结果汇总到主对话时，大量翻译内容可能被截断
3. **错误难以追踪**：并行任务失败时，难以定位具体是哪个PDF出了问题

串行处理优势：
- **避免token限制**：直接在主进程处理，每个PDF独立完成，不受Agent输出限制
- **实时反馈**：每个PDF的翻译进度和结果即时可见
- **稳定可靠**：一个PDF完成后保存DOCX，再处理下一个，不会因单个失败影响其他
- **易于调试**：出错时可以准确定位到具体的PDF和步骤

### 串行处理流程

**步骤 A：检测与分类**

首先分析用户输入，判断是单个PDF还是多个PDF：
```
输入类型判断：
├── 单个PDF路径 → 直接执行单文件工作流（步骤1-5）
├── 多个PDF路径（分号分隔或列表）→ 启用串行逐一处理模式
└── 文件夹路径 → 扫描文件夹下的PDF文件，若>1个则启用串行逐一处理模式
```

**步骤 B：串行逐一执行（核心机制）**

采用**串行逐一执行**模式，每次只处理一个PDF：

```
串行处理机制：
├── 当前任务 = 1个PDF
├── 等待队列 = 剩余待处理的PDF
└── 触发条件 = 当前PDF完成并导出DOCX后，取出下一个PDF开始处理

示例（5个PDF的执行过程）：
┌────────────────────────────────────────────────────────────────┐
│ 时间线                                                         │
├────────────────────────────────────────────────────────────────┤
│ T0: 开始处理 PDF[0]                                            │
│     ├── 步骤1：提取图片                                        │
│     ├── 步骤2：读取全文                                        │
│     ├── 步骤3：全文翻译（生成Markdown）                    │
│     ├── 步骤4：生成DOCX                                        │
│     └── 步骤5：清理与报告                                      │
│ T1: PDF[0]完成 ✅ → 开始处理 PDF[1]                            │
│     └── ... 重复步骤1-5 ...                                    │
│ T2: PDF[1]完成 ✅ → 开始处理 PDF[2]                            │
│     └── ... 重复步骤1-5 ...                                    │
│ T3: PDF[2]完成 ✅ → 开始处理 PDF[3]                            │
│     └── ... 重复步骤1-5 ...                                    │
│ T4: PDF[3]完成 ✅ → 开始处理 PDF[4]                            │
│     └── ... 重复步骤1-5 ...                                    │
│ T5: PDF[4]完成 ✅ → 全部结束，汇总报告                         │
└────────────────────────────────────────────────────────────────┘

关键特点：
✓ 任何时刻只处理1个PDF
✓ 完成一个立即保存DOCX，再开始下一个
✓ 每个PDF的翻译结果独立保存，不受其他影响
```

**步骤 C：具体执行操作**

1. **初始化**：
   - 将所有PDF按顺序放入处理队列
   - 显示任务列表和预计处理顺序

2. **循环处理**：
   - 取出队列中的第一个PDF
   - 执行完整的单文件工作流（步骤1-5）
   - 确认DOCX文件成功生成
   - 标记该PDF为"已完成"
   - 如果队列中还有待处理PDF，取出下一个继续处理

3. **持续处理**：
   - 重复循环处理，直到队列清空

**步骤 D：进度监控与报告**

| 阶段 | 操作 |
|------|------|
| 启动时 | 显示任务列表、处理顺序 |
| 处理中 | 显示当前PDF的处理进度（提取图片→读取全文→翻译→生成DOCX） |
| PDF完成 | 确认DOCX生成成功，显示输出路径，开始下一个PDF |
| 全部完成 | 汇总所有翻译结果，显示成功/失败统计 |

**状态报告格式**：
```
=== 批量翻译任务（共N个PDF，串行逐一处理）===

| 序号 | PDF文件 | 状态 |
|------|---------|------|
| 1 | xxx.pdf | ✅ 完成 → 【论文翻译】-xxx.docx |
| 2 | yyy.pdf | 🔄 处理中（步骤3/5：全文翻译） |
| 3 | zzz.pdf | ⏳ 等待中 |
| 4 | aaa.pdf | ⏳ 等待中 |
| 5 | bbb.pdf | ⏳ 等待中 |
...

当前：正在处理第 2/5 个PDF
进度：已完成 1/5，处理中 1/5，等待 3/5
```

### 串行处理优势

| 特性 | 说明 |
|------|------|
| **无token限制** | 直接在主进程处理，不受Agent输出token限制 |
| **结果完整** | 每个PDF翻译完成后立即保存DOCX，内容完整不丢失 |
| **实时反馈** | 每个步骤的进度和结果即时可见 |
| **稳定可靠** | 单个PDF失败不影响其他，已完成的DOCX已保存 |
| **易于调试** | 出错时可以准确定位到具体的PDF和处理步骤 |
| **资源友好** | 不会同时占用大量API资源 |

### 单文件 vs 多文件处理逻辑

```
用户输入
    │
    ▼
┌─────────────────────┐
│  解析输入参数        │
│  - 单个路径？        │
│  - 多个路径？        │
│  - 文件夹？          │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  PDF数量判断         │
│  count = ?          │
└─────────────────────┘
    │
    ├─── count = 1 ──────────────────▶ 执行单文件工作流（步骤1-5）
    │
    └─── count > 1 ──────────────────▶ 启用串行逐一处理模式
                                        │
                                        ▼
                                   ┌─────────────────────────────────────┐
                                   │ 串行逐一处理                         │
                                   │                                      │
                                   │  1. 初始化队列 = [所有PDF]            │
                                   │                                      │
                                   │  ┌──────────────────────────────┐   │
                                   │  │ 循环处理（直到队列空）         │   │
                                   │  │                              │   │
                                   │  │  取出队列第一个PDF            │   │
                                   │  │         │                    │   │
                                   │  │         ▼                    │   │
                                   │  │  执行单文件工作流（步骤1-5）   │   │
                                   │  │         │                    │   │
                                   │  │         ▼                    │   │
                                   │  │  确认DOCX生成成功             │   │
                                   │  │         │                    │   │
                                   │  │         ▼                    │   │
                                   │  │  标记完成，报告结果           │   │
                                   │  │         │                    │   │
                                   │  │         ▼                    │   │
                                   │  │  队列非空？──是──┐            │   │
                                   │  │         │         │           │   │
                                   │  │         否        │           │   │
                                   │  │         │         │           │   │
                                   │  │         ▼         │           │   │
                                   │  │  退出循环 ◀───────┘           │   │
                                   │  └──────────────────────────────┘   │
                                   └─────────────────────────────────────┘
                                        │
                                        ▼
                                   ┌─────────────────┐
                                   │ 全部完成        │
                                   │ 汇总报告        │
                                   └─────────────────┘
```

**关键执行要点**：
1. **逐一处理**：每次只处理一个PDF，完成后保存DOCX再开始下一个
2. **完整工作流**：每个PDF都执行完整的步骤1-5
3. **实时保存**：每个PDF翻译完成后立即生成DOCX文件
4. **进度可见**：每个PDF的处理进度和结果即时反馈

---

## 附录文档识别与处理

### 附录文档类型

常见的附录文档标识：
- Supplementary Materials / Supplementary Information
- Supporting Information
- Appendix / Appendices
- Supplementary Data
- Supplementary Figures / Supplementary Tables

### 附录位置判断

附录可能出现在以下位置：
1. **主文档内**：参考文献之前或之后的独立章节
2. **独立PDF**：单独的附录文档（如 `paper_SI.pdf`、`paper_supplement.pdf`）
3. **独立Word文档**：`.docx` 格式的附录文档

### 附录处理策略

**步骤 A：检测附录**

1. 检查 `prepare` 命令的输出，确认提取的图片中是否包含附录图片（fig_S1.jpg、fig_S2.jpg 等）
2. 检查同目录下是否有独立附录文档（文件名包含：supplement、SI、appendix、supporting）
3. 如检测到附录，询问用户是否需要翻译

**步骤 B：附录翻译**

- 附录内容按照主文档相同的翻译规则处理
- 附录图片与主文档图片存放在**同一** `<PDF名>_figures/` 目录（`prepare` 命令自动处理）
- 附录翻译文件命名为 `supp_chunk_0_translated.json`、`supp_chunk_1_translated.json` 等
- **关键**：`supp_chunk_*_translated.json` 必须放在**主 chunks 目录**（`<PDF名>_chunks/`），不要单独建子目录

**步骤 C：附录合并（自动）**

- `finish` 命令会**自动扫描并合并** chunks 目录下的所有 `supp_chunk_*_translated.json` 文件
- 附录内容自动插入在参考文献之后，格式与正文完全一致（字体、字号、行距、缩进等）
- 无需执行额外的合并命令，一个 `finish` 命令同时处理正文和附录

## 单文件执行工作流

当翻译**单个PDF**时，按以下步骤执行：

### 步骤 0：附录检测

**检测主文档是否包含附录章节：**

1. 检查 `prepare` 命令的输出，确认提取的图片中是否包含附录图片（fig_S1.jpg、fig_S2.jpg 等）
2. 检查同目录下是否有独立附录文档（文件名包含：supplement、SI、appendix、supporting）
3. 如检测到附录，询问用户是否需要翻译

**检测同目录下的附录文档：**

扫描主PDF同目录，查找文件名包含以下关键词的文档：
- `*supplement*.pdf` / `*supplement*.docx`
- `*SI.pdf` / `*SI.docx`
- `*appendix*.pdf` / `*appendix*.docx`
- `*supporting*.pdf` / `*supporting*.docx`

如检测到附录文档，询问用户：
```
检测到附录文档：
1. paper_supplement.pdf
2. paper_SI.pdf

是否需要翻译附录？(y/n)
```

### 步骤 1：本地预处理（提取图片 + 分割章节）

**主文档预处理：**

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\translate.py" prepare "$ARGUMENTS"
```

此命令会：
1. 提取 PDF 中的所有 Figure 图片到 `<PDF名>_figures/` 目录
2. 按章节分割全文到 `<PDF名>_chunks/` 目录
3. 生成 `chunk_0.txt` ~ `chunk_N.txt`、`refs.txt` 和 `manifest.json`

**附录图片说明：**
- `prepare` 命令会**自动提取附录图片**（Figure S1、Fig. A1 等格式），与主文档图片存放在**同一** `<PDF名>_figures/` 目录
- 附录图片命名为 `fig_S1.jpg`、`fig_S2.jpg`、`fig_A1.jpg` 等
- 无需单独执行附录预处理命令

### 步骤 2：串行翻译（API 调用）

**重要：采用串行翻译方式，逐个 chunk 处理，每完成一个立即显示进度。**

#### 步骤 2a：读取全文 + 术语预扫描（主文档）

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\read_pdf.py" "$ARGUMENTS"
```

1. 加载术语词典 `references/terminology.md`
2. 快速浏览全文，提取**不在 terminology.md 中的论文专属术语**
3. 确定统一译法，输出**论文专属术语表**（格式：`English term → 中文译法`）

#### 步骤 2b：串行翻译各 chunk

**逐个读取、翻译、写入，每完成一个立即显示进度：**

```
翻译进度：
├── [1/N] chunk_0.txt → chunk_0_translated.json ✓
├── [2/N] chunk_1.txt → chunk_1_translated.json ✓
├── [3/N] chunk_2.txt → chunk_2_translated.json ✓
├── ...
└── [N/N] refs.txt → refs_translated.json ✓（不翻译，直接包装）
```

**每个 chunk 的处理流程**：

1. 读取 `chunk_X.txt` 内容
2. 翻译为 JSON 格式
3. 使用 Write 工具写入 `chunk_X_translated.json`
4. 显示进度：`[X/N] chunk_X.txt → chunk_X_translated.json ✓`

**JSON 输出格式规范**（所有翻译步骤统一使用）：

每个翻译 chunk 输出一个 JSON 文件，结构如下：

```json
{
  "chunk_id": "chunk_0",
  "elements": [
    {
      "type": "title",
      "text": "English Title\n中文标题"
    },
    {
      "type": "citation",
      "text": "Wu Zhaoning, Wang Jiechen, Liu Yunzhi, Wang Zhenkang, Xu Ziyi. Global habitat hotspots and extinction vulnerability of terrestrial vertebrates[J]. Nature Sustainability, 2026, 9(3): 407-418."
    },
    {
      "type": "keywords",
      "text": "干旱；植被动态；遥感；生态系统稳定性"
    },
    {
      "type": "heading",
      "level": 1,
      "text": "摘要"
    },
    {
      "type": "paragraph",
      "text": "本研究利用遥感数据分析了..."
    },
    {
      "type": "heading",
      "level": 1,
      "text": "1. 引言"
    },
    {
      "type": "paragraph",
      "text": "全球气候变化背景下，极端干旱事件的频率和强度不断增加..."
    },
    {
      "type": "heading",
      "level": 2,
      "text": "1.1 研究背景"
    },
    {
      "type": "paragraph",
      "text": "近年来的研究表明..."
    },
    {
      "type": "table",
      "caption": "表1 数据来源",
      "headers": ["数据集", "时间范围", "分辨率"],
      "rows": [
        ["MODIS NDVI", "2000-2020", "500m"],
        ["ERA5", "1979-2020", "0.25°"]
      ]
    },
    {
      "type": "figure",
      "fig_id": 1,
      "caption": "图1 研究区域位置图。(a) 蒙古高原在中国和蒙古国的位置；(b) 研究区土地利用类型分布"
    },
    {
      "type": "formula",
      "text": "$NDVI = \\frac{NIR - Red}{NIR + Red}$"
    },
    {
      "type": "reference",
      "text": "[1] Author A, Author B. Title. Journal, 2020.\n[2] Author C et al. Title. Journal, 2021."
    }
  ]
}
```

**元素类型说明**：

| type | 必需字段 | 说明 |
|------|----------|------|
| `title` | `text` | 论文标题，英文+换行+中文 |
| `citation` | `text` | 中文参考文献引用格式行：`作者. 标题[J]. 期刊名, 年份, 卷号(期号): 页码.` |
| `keywords` | `text` | 关键词，分号分隔 |
| `heading` | `level`, `text` | 标题，level为1-4级 |
| `paragraph` | `text` | 正文段落 |
| `table` | `caption`, `headers`, `rows` | 表格 |
| `figure` | `fig_id`, `caption` | 图片占位符，fig_id为图编号（数字或字符串"S1"/"A1"等） |
| `formula` | `text` | 数学公式（LaTeX格式，行内用 `$...$`，独立用 `$$...$$`） |
| `reference` | `text` | 参考文献（不翻译，保持英文） |

**注意事项**：
- 正文段落不要包含 Markdown 标记（如 `**加粗**` 或 `*斜体*`）
- JSON 必须是有效的 UTF-8 编码
- 每个 chunk 输出一个独立的 .json 文件
- text 字段中的换行使用 `\n` 表示

**翻译规则**：
1. 全文翻译，不遗漏任何内容
2. 参考文献保留英文原文
3. 引用编号 [1] 或 (Author, Year) 保持原样
4. "et al." 不翻译
5. 表格用 `table` 类型，包含 caption、headers、rows
6. 公式用 `formula` 类型，使用LaTeX语法（行内公式用 `$...$`，独立公式用 `$$...$$`）
7. 图片用 `figure` 类型，fig_id 为数字（主文档）或字符串（附录，如"S1"、"A1"）
8. 使用学术论文书面语，避免口语化
9. 中文环境使用中文标点，英文环境使用英文标点
10. 术语首次出现标注英文原名，如"归一化植被指数（NDVI）"
11. 正文段落不要使用 Markdown 标记

#### 步骤 2c：参考文献处理

读取 `refs.txt`（如存在），直接包装为 JSON 格式（**不翻译**）：

```json
{
  "chunk_id": "refs",
  "elements": [
    {
      "type": "heading",
      "level": 1,
      "text": "参考文献"
    },
    {
      "type": "reference",
      "text": "[refs.txt 的原文内容，每条参考文献用 \\n 分隔]"
    }
  ]
}
```

使用 Write 工具写入 `refs_translated.json`。

#### 步骤 2d：附录翻译（如需要）

如果用户选择翻译附录，按照与主文档相同的流程处理附录 chunks：

**附录术语预扫描（如有独立附录PDF）：**
```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\read_pdf.py" "<附录PDF路径>"
```

**串行翻译附录各 chunk：**

```
附录翻译进度：
├── [1/M] supp_chunk_0.txt → supp_chunk_0_translated.json ✓
├── [2/M] supp_chunk_1.txt → supp_chunk_1_translated.json ✓
├── ...
└── [M/M] supp_chunk_N.txt → supp_chunk_N_translated.json ✓
```

**关键：目录规范**
- `supp_chunk_*_translated.json` 必须放在**主 chunks 目录**（`<PDF名>_chunks/`），不要单独建子目录
- 附录图片与主文档图片在同一 `<PDF名>_figures/` 目录
- `finish` 命令会自动扫描主 chunks 目录中的 `supp_chunk_*_translated.json` 并合并

**附录图片编号规范：**
- 附录图片通常编号为 Figure S1, Figure S2 或 Figure A1, Figure A2
- 在 JSON 中使用 `fig_id: "S1"` 或 `fig_id: "A1"` 表示
- 图注格式：`图S1 附录图名` 或 `图A1 附录图名`

### 步骤 3：本地后处理（合并 JSON + 生成 DOCX）

**所有 chunk 翻译完成后，执行本地后处理：**

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\translate.py" finish "<PDF名>_chunks" "<PDF名>_figures" "【论文翻译】-英文题目中文题目.docx"
```

此命令会：
1. 合并所有 `chunk_*_translated.json` 和 `refs_translated.json`
2. **自动扫描并合并** chunks 目录下的所有 `supp_chunk_*_translated.json`（如存在）
3. 执行质量验证（JSON格式检测、完整性检测）
4. 生成最终 DOCX 文件（附录内容格式与正文完全一致）

**无需单独执行附录合并命令**，一个 `finish` 命令同时处理正文、附录和参考文献。

输出文件名格式为：`【论文翻译】-英文题目中文题目.docx`（例如：`【论文翻译】-Drought Risk Assessment干旱风险评估.docx`）

---

## 合并已翻译文件（跳过翻译步骤）

当 chunks 目录下已有翻译好的 `*_translated.json` 文件时，可以直接合并生成 DOCX：

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\merge_to_docx.py" "<chunks目录>" "<图片目录>" "<输出docx>"
```

示例：
```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\merge_to_docx.py" "K:\...\Spatial Heterogeneity..._chunks" "K:\...\Spatial Heterogeneity..._figures" "test_output.docx"
```

---

## 查看翻译进度

```bash
python "C:\Users\nuanqituan\.claude\skills\paper-translator\scripts\translate.py" status "<chunks目录>"
```

显示每个 chunk 的翻译状态（已翻译/待翻译）。

---

## 清理与报告

翻译完成后，输出统计报告：
- 原文页数 / 总字数
- 翻译标题数 / 引用格式数 / 段落数 / 表格数 / 图片数 / 公式数 / 参考文献数
- 输出文件路径和大小

## 图片提取说明

### 主文档图片
- 自动识别 "Figure X" 或 "Fig. X" 格式的图注
- 过滤尺寸过小的图片（宽度<200px 或 高度<150px），避免提取图标或装饰元素
- 无图注时回退到内嵌图片提取模式

### 附录图片（自动提取）
- **自动识别附录图片格式**：
  - "Figure S1", "Fig. S1" (Supplementary)
  - "Figure A1", "Fig. A1" (Appendix)
- 附录图片命名：`fig_S1.jpg`, `fig_S2.jpg` 等
- 与主文档图片存放在同一 `<PDF名>_figures/` 目录

### 图片插入要求
- 按图1到图n顺序插入翻译文档对应位置
- 附录图片按图S1到图Sn顺序插入附录章节
- 每张图片下方必须有图注，格式为：`图X 翻译后的图名`
- 图名必须翻译为中文，保留原文含义
- 图注居中显示，宋体10pt

## 公式 JSON 格式说明（LaTeX语法）

```json
{
  "type": "formula",
  "text": "$E = mc^2$"
}
```

或独立公式：
```json
{
  "type": "formula",
  "text": "$$\\frac{dy}{dx} = \\lim_{\\Delta x \\to 0} \\frac{f(x+\\Delta x) - f(x)}{\\Delta x}$$"
}
```

**LaTeX公式规范**：
- **行内公式**：使用 `$...$` 包裹，如 `$E = mc^2$`、`$\\alpha + \\beta$`
- **独立公式**：使用 `$$...$$` 包裹，如 `$$\\sum_{i=1}^{n} x_i$$`
- **常用LaTeX符号**：
  - 上下标：`x^2`、`x_i`、`x_i^2`
  - 分数：`\\frac{分子}{分母}`
  - 根号：`\\sqrt{x}`、`\\sqrt[n]{x}`
  - 求和：`\\sum_{i=1}^{n}`
  - 积分：`\\int_{a}^{b}`
  - 希腊字母：`\\alpha`、`\\beta`、`\\gamma`、`\\theta`、`\\lambda`、`\\sigma`
  - 特殊符号：`\\infty`（无穷）、`\\partial`（偏导）、`\\nabla`（梯度）
  - 矩阵：`\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}`

## 图片 JSON 格式说明

**主文档图片：**

```json
{
  "type": "figure",
  "fig_id": 1,
  "caption": "图1 研究区域位置图。(a) 蒙古高原在中国和蒙古国的位置；(b) 研究区土地利用类型分布。"
}
```

**附录图片：**

```json
{
  "type": "figure",
  "fig_id": "S1",
  "caption": "图S1 补充数据分析结果。(a) 时间序列趋势；(b) 空间分布模式。"
}
```

或

```json
{
  "type": "figure",
  "fig_id": "A1",
  "caption": "图A1 附录分析图。详细的方法学验证结果。"
}
```

- `fig_id`：图片编号
  - 主文档：数字（1, 2, 3...）
  - 附录：字符串（"S1", "S2" 或 "A1", "A2"）
- `caption`：图注翻译
  - 主文档格式："图X 图名. 详细说明（如有）"
  - 附录格式："图SX 图名. 详细说明（如有）" 或 "图AX 图名. 详细说明（如有）"

## DOCX 格式规范

| 元素 | 字体 | 字号 | 其他 |
|------|------|------|------|
| 论文标题 | 宋体/Times New Roman | 四号(14pt) | 加粗，两端对齐，段前12磅，段后3磅 |
| 引用格式 | 宋体/Times New Roman | 小四(12pt) | 两端对齐 |
| 关键词 | 宋体/Times New Roman | 五号(10.5pt) | "关键词："加粗，无缩进，位于摘要后 |
| 一级标题 | 宋体/Times New Roman | 小四(12pt) | 加粗，两端对齐，段前12磅，段后6磅 |
| 二级标题 | 宋体/Times New Roman | 小四(12pt) | 加粗，两端对齐，段前6磅，段后3磅 |
| 三级标题 | 宋体/Times New Roman | 小四(12pt) | 加粗，两端对齐，段前3磅，段后3磅 |
| 四级标题 | 宋体/Times New Roman | 小四(12pt) | 加粗，两端对齐 |
| 正文 | 宋体/Times New Roman | 五号(10.5pt) | 首行缩进2字符，1.5倍行距 |
| 表头 | 宋体/Times New Roman | 11pt | 加粗，浅蓝底色 |
| 表格数据 | 宋体/Times New Roman | 11pt | |
| 图注 | 宋体/Times New Roman | 10pt | 居中 |
| 公式 | Cambria Math | 12pt | 居中 |
| 参考文献 | Times New Roman | 10pt | 两端对齐，不翻译 |
| 页面 | - | - | A4，上下2.54cm，左右3.17cm |

## 依赖

```
pip install pymupdf python-docx pillow lxml latex2mathml
```
