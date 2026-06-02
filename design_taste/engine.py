"""
DesignTaste-Engine 核心检测引擎

整合所有检测器，提供统一的检测接口和结果报告。
"""

import json
import os
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

from . import __version__, DETECTION_DIMENSIONS
from .parsers import parse_content
from .detectors import BaseDetector, DetectionResult, Finding
from .detectors.color_contrast import ColorContrastDetector
from .detectors.typography import TypographyDetector
from .detectors.spacing import SpacingDetector
from .detectors.layout import LayoutDetector
from .detectors.responsive import ResponsiveDetector
from .detectors.accessibility import AccessibilityDetector
from .detectors.design_system import DesignSystemDetector
from .detectors.visual_weight import VisualWeightDetector


@dataclass
class DimensionResult:
    """
    单个维度的检测结果

    Attributes:
        name: 维度名称
        score: 评分 (0-100)
        findings: 发现的问题列表
        summary: 结果摘要
    """
    name: str
    score: float = 100.0
    findings: List[Finding] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "name": self.name,
            "score": round(self.score, 1),
            "findings_count": len(self.findings),
            "errors": sum(1 for f in self.findings if f.severity == "error"),
            "warnings": sum(1 for f in self.findings if f.severity == "warning"),
            "infos": sum(1 for f in self.findings if f.severity == "info"),
            "summary": self.summary,
            "findings": [
                {
                    "severity": f.severity,
                    "category": f.category,
                    "message": f.message,
                    "line": f.line,
                    "column": f.column,
                    "suggestion": f.suggestion,
                }
                for f in self.findings
            ],
        }


@dataclass
class OverallReport:
    """
    整体检测报告

    Attributes:
        overall_score: 总评分 (0-100)
        dimensions: 各维度结果
        total_findings: 总发现数
        source: 检测来源
        version: 引擎版本
    """
    overall_score: float = 100.0
    dimensions: List[DimensionResult] = field(default_factory=list)
    total_findings: int = 0
    source: str = ""
    version: str = __version__

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "overall_score": round(self.overall_score, 1),
            "grade": self._get_grade(),
            "dimensions": [d.to_dict() for d in self.dimensions],
            "total_findings": self.total_findings,
            "total_errors": sum(d.to_dict()["errors"] for d in self.dimensions),
            "total_warnings": sum(d.to_dict()["warnings"] for d in self.dimensions),
            "total_infos": sum(d.to_dict()["infos"] for d in self.dimensions),
            "source": self.source,
            "version": self.version,
            "recommendations": self._generate_recommendations(),
        }

    def _get_grade(self) -> str:
        """获取总评分等级"""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        else:
            return "F"

    def _generate_recommendations(self) -> List[str]:
        """根据检测结果生成改进建议"""
        recommendations = []

        # 找出评分最低的维度
        sorted_dims = sorted(self.dimensions, key=lambda d: d.score)
        for dim in sorted_dims[:3]:
            if dim.score < 70:
                recommendations.append(
                    f"[{dim.name}] 评分 {dim.score:.0f}/100，需要重点改进"
                )

        # 检查是否有错误级别的发现
        for dim in self.dimensions:
            errors = [f for f in dim.findings if f.severity == "error"]
            if errors:
                recommendations.append(
                    f"[{dim.name}] 存在 {len(errors)} 个错误需要立即修复"
                )

        return recommendations

    def to_json(self, indent: int = 2) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_text(self) -> str:
        """生成文本格式报告"""
        lines = []
        lines.append("=" * 60)
        lines.append("  DesignTaste-Engine 检测报告")
        lines.append(f"  版本: {self.version}")
        lines.append(f"  来源: {self.source}")
        lines.append("=" * 60)
        lines.append("")

        # 总评分
        grade = self._get_grade()
        lines.append(f"  总评分: {self.overall_score:.1f}/100 (等级: {grade})")
        lines.append("")

        # 各维度评分
        lines.append("-" * 60)
        lines.append("  各维度评分:")
        lines.append("-" * 60)

        for dim in self.dimensions:
            score_bar = self._render_score_bar(dim.score)
            lines.append(f"  {dim.name:<20} {dim.score:>5.1f}/100 {score_bar}")

        lines.append("")

        # 问题统计
        lines.append("-" * 60)
        lines.append("  问题统计:")
        lines.append("-" * 60)
        total_errors = sum(1 for d in self.dimensions for f in d.findings if f.severity == "error")
        total_warnings = sum(1 for d in self.dimensions for f in d.findings if f.severity == "warning")
        total_infos = sum(1 for d in self.dimensions for f in d.findings if f.severity == "info")

        lines.append(f"  错误: {total_errors}")
        lines.append(f"  警告: {total_warnings}")
        lines.append(f"  提示: {total_infos}")
        lines.append(f"  总计: {total_errors + total_warnings + total_infos}")
        lines.append("")

        # 各维度详情
        lines.append("-" * 60)
        lines.append("  详细发现:")
        lines.append("-" * 60)

        for dim in self.dimensions:
            if dim.findings:
                lines.append(f"")
                lines.append(f"  [{dim.name}] {dim.summary}")
                lines.append("")

                # 按严重级别排序
                severity_order = {"error": 0, "warning": 1, "info": 2}
                sorted_findings = sorted(
                    dim.findings,
                    key=lambda f: severity_order.get(f.severity, 3)
                )

                for finding in sorted_findings:
                    lines.append(f"    {finding}")

        # 改进建议
        recommendations = self._generate_recommendations()
        if recommendations:
            lines.append("")
            lines.append("-" * 60)
            lines.append("  改进建议:")
            lines.append("-" * 60)
            for i, rec in enumerate(recommendations, 1):
                lines.append(f"  {i}. {rec}")

        lines.append("")
        lines.append("=" * 60)
        lines.append("  报告结束")
        lines.append("=" * 60)

        return "\n".join(lines)

    @staticmethod
    def _render_score_bar(score: float, width: int = 20) -> str:
        """渲染评分条"""
        filled = int(score / 100 * width)
        empty = width - filled

        if score >= 90:
            char = "="
        elif score >= 70:
            char = "-"
        elif score >= 50:
            char = "~"
        else:
            char = "."

        return f"[{char * filled}{(' ' * empty)}]"


class DesignTasteEngine:
    """
    DesignTaste-Engine 核心引擎

    整合所有检测器，对输入内容执行全面的设计品味检测。

    用法示例:
        engine = DesignTasteEngine()
        report = engine.analyze_file("path/to/file.html")
        print(report.to_text())

        # 或直接分析内容
        report = engine.analyze_content("<html>...</html>")
        print(report.to_json())
    """

    def __init__(self, enabled_dimensions: Optional[List[str]] = None):
        """
        初始化引擎

        Args:
            enabled_dimensions: 启用的检测维度列表，None 表示全部启用
        """
        # 注册所有检测器
        self._all_detectors: Dict[str, BaseDetector] = {
            "color_contrast": ColorContrastDetector(),
            "typography": TypographyDetector(),
            "spacing": SpacingDetector(),
            "layout": LayoutDetector(),
            "responsive": ResponsiveDetector(),
            "accessibility": AccessibilityDetector(),
            "design_system": DesignSystemDetector(),
            "visual_weight": VisualWeightDetector(),
        }

        # 筛选启用的检测器
        if enabled_dimensions:
            self._detectors = {
                name: self._all_detectors[name]
                for name in enabled_dimensions
                if name in self._all_detectors
            }
        else:
            self._detectors = dict(self._all_detectors)

    @property
    def available_dimensions(self) -> List[str]:
        """获取所有可用的检测维度"""
        return list(self._all_detectors.keys())

    @property
    def enabled_dimensions(self) -> List[str]:
        """获取已启用的检测维度"""
        return list(self._detectors.keys())

    def analyze_file(self, file_path: str) -> OverallReport:
        """
        分析文件

        Args:
            file_path: 文件路径（支持 .html, .css, .jsx, .tsx, .vue, .svelte）

        Returns:
            OverallReport 检测报告
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        parsed = parse_content(file_path)
        return self._run_detection(parsed, source=file_path)

    def analyze_content(self, content: str) -> OverallReport:
        """
        分析内容字符串

        Args:
            content: HTML/CSS 内容字符串

        Returns:
            OverallReport 检测报告
        """
        parsed = parse_content(content)
        return self._run_detection(parsed, source="<content>")

    def analyze_files(self, file_paths: List[str]) -> Dict[str, OverallReport]:
        """
        批量分析多个文件

        Args:
            file_paths: 文件路径列表

        Returns:
            文件路径到检测报告的映射
        """
        results = {}
        for path in file_paths:
            try:
                results[path] = self.analyze_file(path)
            except FileNotFoundError as e:
                # 跳过不存在的文件
                print(f"警告: {e}", file=sys.stderr)
        return results

    def _run_detection(self, parsed_content: dict, source: str = "") -> OverallReport:
        """
        执行检测

        Args:
            parsed_content: 解析后的内容
            source: 来源标识

        Returns:
            OverallReport 检测报告
        """
        dimension_results = []
        total_findings = 0
        total_score = 0.0

        for name, detector in self._detectors.items():
            result = detector.detect(parsed_content)

            dim_result = DimensionResult(
                name=name,
                score=result.score,
                findings=result.findings,
                summary=result.summary,
            )
            dimension_results.append(dim_result)

            total_findings += len(result.findings)
            total_score += result.score

        # 计算总评分（各维度平均分）
        overall_score = total_score / len(self._detectors) if self._detectors else 100.0

        return OverallReport(
            overall_score=overall_score,
            dimensions=dimension_results,
            total_findings=total_findings,
            source=source,
        )


def quick_analyze(source: str) -> OverallReport:
    """
    快速分析入口

    Args:
        source: 文件路径或内容字符串

    Returns:
        OverallReport 检测报告
    """
    engine = DesignTasteEngine()
    if os.path.isfile(source):
        return engine.analyze_file(source)
    return engine.analyze_content(source)
