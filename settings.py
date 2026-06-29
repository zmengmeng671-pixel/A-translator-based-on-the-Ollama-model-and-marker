# 从 typing 模块导入 Optional 类型，用于声明可选配置项
from typing import Optional

# 导入 dotenv 的 find_dotenv 函数，用于自动查找 .env 配置文件
from dotenv import find_dotenv
# 导入 pydantic 的 computed_field 装饰器，用于定义动态计算属性
from pydantic import computed_field
# 导入 pydantic_settings 的 BaseSettings，用于创建配置类（支持环境变量覆盖）
from pydantic_settings import BaseSettings
# 导入 PyTorch，用于检测 GPU 可用性和设置数据类型
import torch
# 导入 os 模块，用于文件路径操作
import os


# 定义 Marker 的配置类，继承自 BaseSettings（自动从环境变量读取配置）
class Settings(BaseSettings):
    # ==================== 路径配置 ====================
    # Marker 包的根目录（settings.py 的上级目录）
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # PDF 转换结果的默认输出目录
    OUTPUT_DIR: str = os.path.join(BASE_DIR, "conversion_results")
    # 字体文件存放目录
    FONT_DIR: str = os.path.join(BASE_DIR, "static", "fonts")
    # 调试数据输出目录（开发调试用）
    DEBUG_DATA_FOLDER: str = os.path.join(BASE_DIR, "debug_data")
    # 模型下载的基础 URL（从 datalab 服务器下载预训练模型）
    ARTIFACT_URL: str = "https://models.datalab.to/artifacts"
    # 默认字体文件名（支持多语言的 GoNoto 字体）
    FONT_NAME: str = "GoNotoCurrent-Regular.ttf"
    # 默认字体的完整路径
    FONT_PATH: str = os.path.join(FONT_DIR, FONT_NAME)
    # 日志级别：DEBUG/INFO/WARNING/ERROR（INFO 只显示重要信息）
    LOGLEVEL: str = "INFO"

    # ==================== 通用配置 ====================
    # 输出文件编码格式（UTF-8 支持中文）
    OUTPUT_ENCODING: str = "utf-8"
    # 提取图片的保存格式（JPEG 比 PNG 体积小）
    OUTPUT_IMAGE_FORMAT: str = "JPEG"

    # ==================== LLM 配置 ====================
    # Google Gemini API 密钥（用于 LLM 增强模式，可选）
    GOOGLE_API_KEY: Optional[str] = ""

    # ==================== GPU/模型配置（关键修改区域） ====================
    # 强制指定 PyTorch 计算设备："cuda"=NVIDIA GPU, "mps"=Apple Silicon, "cpu"=CPU
    # 已修改为 "cuda" 强制使用 GPU（你已在环境变量中设置）
    TORCH_DEVICE: Optional[str] = "cuda"

    # 新增：批量处理倍数（控制显存占用和速度）
    # 1 = 保守模式（适合 8GB 显存），2 = 标准模式（16GB+），3+ = 快速模式（24GB+）
    BATCH_MULTIPLIER: int = 1

    # 新增：每个 PDF 任务的最大显存占用（GB）
    # 8GB 显存建议设为 3，这样最多同时处理 2 个任务（留余量给系统）
    VRAM_PER_TASK: int = 3

    # 新增：总推理显存上限（GB）
    # 设为你的 GPU 显存大小，Marker 会据此计算最大并行数
    INFERENCE_RAM: int = 8

    # 新增：OCR 引擎选择
    # "surya" = 高精度但慢（默认），"ocrmypdf" = 较快，None = 禁用 OCR（最快）
    # 如果你的 PDF 是可搜索文本（能复制文字），设为 None 可大幅加速
    OCR_ENGINE: Optional[str] = "surya"

    # 新增：是否强制对所有页面进行 OCR（即使 PDF 有嵌入文本）
    # False = 只在需要时 OCR（推荐），True = 强制 OCR 所有页面（慢但准）
    OCR_ALL_PAGES: bool = False

    # 新增：是否使用 LLM 增强（提高表格/公式精度，但消耗 API）
    # False = 纯本地处理（推荐批量处理），True = 调用 Gemini API
    USE_LLM: bool = False

    # ==================== 动态计算属性（不要修改） ====================
    # 计算属性：根据 TORCH_DEVICE 自动确定实际使用的设备
    @computed_field
    @property
    def TORCH_DEVICE_MODEL(self) -> str:
        # 如果用户显式指定了设备，直接使用
        if self.TORCH_DEVICE is not None:
            return self.TORCH_DEVICE
        # 自动检测：优先 CUDA，其次 MPS（Mac），最后 CPU
        if torch.cuda.is_available():
            return "cuda"
        if torch.backends.mps.is_available():
            return "mps"
        return "cpu"

    # 计算属性：根据设备类型自动选择模型精度
    # CUDA 使用 bfloat16（省显存且快），CPU 使用 float32（精度高）
    @computed_field
    @property
    def MODEL_DTYPE(self) -> torch.dtype:
        if self.TORCH_DEVICE_MODEL == "cuda":
            return torch.bfloat16
        else:
            return torch.float32

    # 计算属性：根据显存计算最大并行 worker 数
    @computed_field
    @property
    def MAX_WORKERS(self) -> int:
        # 最大并行数 = 总显存 // 每任务显存，至少为 1
        return max(1, self.INFERENCE_RAM // self.VRAM_PER_TASK)

    # 内部配置类：指定环境变量文件和额外参数处理策略
    class Config:
        # 自动查找项目根目录下的 local.env 文件（如存在则加载）
        env_file = find_dotenv("local.env")
        # 忽略未知配置项（防止环境变量中有不相关的变量时报错）
        extra = "ignore"


# 创建全局配置实例（单例模式，整个程序共用这一个配置对象）
settings = Settings()