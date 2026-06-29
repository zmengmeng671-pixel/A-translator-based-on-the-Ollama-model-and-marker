Marker 批量 PDF 翻译工具 v7
基于 Marker + Ollama 的学术 PDF 批量翻译流水线，支持 GPU 加速、模型复用、幻觉清理。

📋 目录
•功能特性
•环境要求
•快速开始
•详细配置
•文件说明
•常见问题
•性能优化
•更新日志

✨ 功能特性
特性	说明
🚀 GPU 加速	自动检测 CUDA，支持 RTX 系列显卡
🔄 模型复用	PdfConverter 只初始化一次，批量处理提速 20x
🧹 幻觉清理	自动移除 Ollama 生成的额外 “摘要:”、“引言:” 前缀
📦 结构保护	保留 Markdown 标题、表格、公式、图片链接
🌐 术语支持	加载 terminology.md 术语库，确保专业词汇翻译一致
📄 DOCX 输出	支持 Pandoc 和 json_to_docx 两种 DOCX 生成方式
🖼️ 图片处理	图片保存到与 Markdown 同目录，相对路径有效
⚡ OCR 可选	支持禁用 OCR（数字 PDF）或切换 OCR 引擎

🔧 环境要求
硬件
组件	最低要求	推荐配置
GPU	NVIDIA GTX 1060 6GB	RTX 3060 12GB / RTX 5060 Ti 8GB
显存	4GB	8GB+
内存	8GB	16GB+
硬盘	10GB 可用空间	SSD 50GB+
软件
依赖	版本	安装命令
Python	3.10+	-
Conda	-	Miniconda
Marker	1.x	pip install marker-pdf
Ollama	0.3+	官网下载
PyTorch (CUDA)	2.4+	见下方
Pandoc	3.0+	官网下载
安装步骤
# 1. 创建 Conda 环境
conda create -n marker python=3.10
conda activate marker

# 2. 安装 Marker
pip install marker-pdf

# 3. 安装 GPU 版 PyTorch (CUDA 12.8)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# 4. 安装其他依赖
pip install requests

# 5. 安装 Ollama 并拉取模型
ollama pull qwen2.5:7b

# 6. 设置 HuggingFace 镜像 (国内用户)
$env:HF_ENDPOINT = "https://hf-mirror.com"

🚀 快速开始
1. 配置路径
编辑 batch_translate_v7.py 顶部的路径配置：
INPUT_DIR = r"E:\Translator\Input"          # PDF 输入目录
OUTPUT_DIR = r"E:\Translator\Output"        # 输出目录
PAPER_TRANSLATOR_DIR = r"E:\Translator\skills\paper-translator"  # 技能目录
REFERENCE_TEMPLATE = r"E:\Translator\reference_template.docx"      # DOCX 模板
2. 放置 PDF 文件
将需要翻译的 PDF 文件放入 Input 目录。
3. 运行脚本
conda activate marker
$env:HF_ENDPOINT = "https://hf-mirror.com"
python batch_translate_v7.py
4. 查看输出
Output/
├── 1.1/                          # 每个 PDF 一个文件夹
│   ├── 1.1_en.md                 # 英文原文
│   ├── 1.1.md                    # 中文翻译
│   ├── _page_0_Picture_5.jpeg    # 提取的图片
│   └── ...
├── Paper_Translation-1.1.docx    # Pandoc 生成的 DOCX
├── Paper_Translation-1.1_formatted.docx  # json_to_docx 生成的 DOCX
└── batch_report.json             # 处理报告

⚙️ 详细配置
翻译设置
ENABLE_TRANSLATION = True          # 是否启用翻译
TRANSLATION_BACKEND = "ollama"     # 翻译后端: "ollama" | "none"
OLLAMA_MODEL = "qwen2.5:7b"      # Ollama 模型名称
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
DOCX 生成设置
DOCX_GENERATOR = "pandoc"          # 选项: "pandoc" | "json_to_docx" | "both"
选项	说明
pandoc	使用 Pandoc 转换，速度快，格式简单
json_to_docx	使用 paper-translator 的 json_to_docx.py，学术格式
both	同时生成两种格式
Marker 设置
DISABLE_IMAGE_EXTRACTION = False   # True = 禁用图片提取（提速 30-50%）
FORCE_OCR = False                  # True = 强制 OCR（扫描版 PDF）
速度优化设置
# 脚本顶部添加（或设置环境变量）
import os
os.environ["OCR_ENGINE"] = "None"           # 禁用 OCR（仅数字 PDF）
os.environ["INFERENCE_RAM"] = "8"           # GPU 显存(GB)
os.environ["VRAM_PER_TASK"] = "4"           # 每任务 VRAM
os.environ["TORCH_DEVICE"] = "cuda"         # 强制使用 CUDA

📁 文件说明
项目根目录/
├── batch_translate_v7.py      # 主脚本（批量翻译流水线）
├── settings.py                 # Marker 配置文件（GPU 加速版）
├── README.md                   # 本文档
│
├── Input/                      # PDF 输入目录
│   └── *.pdf
│
├── Output/                     # 输出目录
│   ├── {pdf_name}/            # 每个 PDF 的子目录
│   │   ├── {pdf_name}_en.md  # 英文 Markdown
│   │   ├── {pdf_name}.md     # 中文翻译
│   │   └── *.jpeg/png        # 提取的图片
│   ├── Paper_Translation-*.docx
│   └── batch_report.json
│
└── skills/
    └── paper-translator/       # 论文翻译技能（可选）
        ├── references/
        │   └── terminology.md  # 术语库
        └── scripts/
            ├── extract_images.py
            └── json_to_docx.py
文件功能对照表
文件	功能	是否必须
batch_translate_v7.py	主脚本，批量处理 PDF → Markdown → DOCX	✅
settings.py	Marker 配置，启用 GPU、调整 batch size	✅
terminology.md	术语库，确保专业词汇翻译一致	❌
reference_template.docx	DOCX 参考模板	❌
extract_images.py	增强图片提取	❌
json_to_docx.py	学术格式 DOCX 生成	❌

🔥 性能优化
优化前后对比
指标	优化前 (v5)	优化后 (v7)	提升
模型加载	30-60s/PDF	30s/批次	99%
单 PDF 处理	2-5 分钟	5-15 秒	10x
100 个 PDF 总耗时	3-8 小时	10-30 分钟	20x
GPU 利用率	低（频繁加载）	高（持续计算）	显著提升
优化要点
1.模型复用：PdfConverter 只初始化一次，批量处理时无需重复加载
2.禁用 OCR：数字 PDF 不需要 OCR，速度提升 3-5x
3.禁用图片提取：不需要图片时关闭，节省 30-50% 时间
4.GPU 加速：CUDA 模式下处理速度是 CPU 的 5-10x
5.按标题分块：翻译时按 Markdown 标题分块，保持结构完整

❓ 常见问题
Q1: 翻译结果中出现大量 “摘要:”、“引言:” 前缀？
原因：Ollama 模型幻觉，自动添加了额外的结构标记。
解决：v7 已修复，通过以下方式： - 优化 Prompt，明确禁止添加额外前缀 - 降低 temperature 到 0.1 - 新增 clean_hallucinations() 后处理函数
Q2: 翻译后的 Markdown 结构错乱？
原因：分块翻译时上下文丢失，模型不知道当前块属于哪个章节。
解决：v7 已修复，通过 split_by_sections() 按标题分块，确保每个块包含完整的标题+内容。
Q3: 论文标题、作者、Keywords 丢失？
原因：Marker 提取的 Markdown 头部信息被截断或忽略。
解决：检查 Marker 版本，确保提取的 Markdown 包含完整头部。如问题持续，可手动在翻译后添加。
Q4: 显存溢出（OOM）？
解决： - 降低 BATCH_SIZE（settings.py 中） - 设置 DISABLE_IMAGE_EXTRACTION = True - 设置 WORKERS = 1 - 使用 nvidia-smi 监控显存使用
Q5: OCR 阶段卡住不动？
原因：扫描版 PDF 分辨率太高，或 OCR 引擎问题。
解决： - 数字 PDF：设置 FORCE_OCR = False 或 OCR_ENGINE = "None" - 扫描版：等待（可能需要几分钟），或更换 OCR 引擎为 ocrmypdf
Q6: 如何更换 OCR 引擎？
# 安装 ocrmypdf
pip install ocrmypdf

# 设置环境变量
$env:OCR_ENGINE = "ocrmypdf"
$env:OCR_LANGUAGE = "eng+chi_sim"  # 英文+中文
Tesseract 语言代码：
代码	语言	代码	语言
eng	英语	chi_sim	简体中文
fra	法语	chi_tra	繁体中文
deu	德语	jpn	日语
spa	西班牙语	kor	韩语
rus	俄语	ara	阿拉伯语
Q7: 如何只处理 PDF 的前几页？
config = {
    "page_range": "0-5"  # 只处理前 5 页
}

📝 更新日志
v7 (2026-06-29)
•✅ 修复 Ollama 幻觉：禁止添加额外的 “摘要:”、“引言:” 前缀
•✅ 按标题分块：split_by_sections() 保持 Markdown 结构完整
•✅ 清理幻觉内容：clean_hallucinations() 后处理函数
•✅ 缩短日志 Preview：中文约 10 字符，英文约 20 字符
•✅ 降低 Temperature：从 0.3 降到 0.1，减少幻觉
•✅ 模型复用：MarkerBatchProcessor 类封装，批量处理提速 20x
v6 (2026-06-29)
•✅ 保留 ABSTRACT/摘要标题
•✅ 修复图片路径（Ollama 翻译时保持原始路径）
•✅ 图片保存到与 Markdown 同目录
•✅ 更好的 Markdown 结构保留
v5 (2026-06-29)
•✅ 基础批量翻译功能
•✅ 支持 Ollama 本地模型
•✅ 术语库支持
•✅ DOCX 生成（Pandoc + json_to_docx）

🤝 贡献
欢迎提交 Issue 和 PR！
📄 许可证
MIT License

作者: Ming 日期: 2026-06-29 硬件平台: NVIDIA GeForce RTX 5060 Ti 8GB 软件版本: Marker 1.x + Ollama + PyTorch CUDA 12.8
