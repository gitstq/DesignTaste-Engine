"""
DesignTaste-Engine - AI 驱动的代码设计品味检测与优化引擎

一个零外部依赖的 Python CLI 工具，用于检测和分析前端代码中的设计问题，
涵盖颜色对比度、排版层级、间距一致性、布局对称性、响应式适配、
可访问性、设计系统合规性和视觉权重平衡等 8 个维度。

仅使用 Python 标准库，无需安装任何第三方包。
"""

__version__ = "1.0.0"
__author__ = "DesignTaste-Engine Team"
__description__ = "AI-driven code design taste detection and optimization engine"

# 支持的检测维度
DETECTION_DIMENSIONS = [
    "color_contrast",
    "typography",
    "spacing",
    "layout",
    "responsive",
    "accessibility",
    "design_system",
    "visual_weight",
]

# 严重级别定义
SEVERITY_INFO = "info"
SEVERITY_WARNING = "warning"
SEVERITY_ERROR = "error"

# 评分等级
SCORE_EXCELLENT = 90  # 90-100: 优秀
SCORE_GOOD = 70       # 70-89: 良好
SCORE_FAIR = 50       # 50-69: 一般
SCORE_POOR = 30       # 30-49: 较差
SCORE_BAD = 0         # 0-29: 差
