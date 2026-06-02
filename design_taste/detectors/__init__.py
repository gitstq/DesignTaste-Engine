"""
检测器基类模块

定义所有检测器共享的数据结构和抽象基类。
"""

from dataclasses import dataclass, field
from typing import List, Optional
from abc import ABC, abstractmethod


@dataclass
class Finding:
    """
    单个检测发现

    Attributes:
        severity: 严重级别 (info/warning/error)
        category: 问题分类
        message: 问题描述
        line: 所在行号（可选）
        column: 所在列号（可选）
        suggestion: 修复建议（可选）
    """
    severity: str
    category: str
    message: str
    line: Optional[int] = None
    column: Optional[int] = None
    suggestion: Optional[str] = None

    def __str__(self) -> str:
        """格式化输出发现信息"""
        location = ""
        if self.line is not None:
            location = f" (行 {self.line}"
            if self.column is not None:
                location += f", 列 {self.column}"
            location += ")"

        result = f"[{self.severity.upper()}] {self.category}: {self.message}{location}"
        if self.suggestion:
            result += f"\n  建议: {self.suggestion}"
        return result


@dataclass
class DetectionResult:
    """
    检测结果

    Attributes:
        score: 评分 (0-100)
        findings: 发现的问题列表
        summary: 结果摘要
        detector_name: 检测器名称
    """
    score: float = 100.0
    findings: List[Finding] = field(default_factory=list)
    summary: str = ""
    detector_name: str = ""

    def get_findings_by_severity(self, severity: str) -> List[Finding]:
        """按严重级别筛选发现"""
        return [f for f in self.findings if f.severity == severity]

    def get_error_count(self) -> int:
        """获取错误数量"""
        return len(self.get_findings_by_severity("error"))

    def get_warning_count(self) -> int:
        """获取警告数量"""
        return len(self.get_findings_by_severity("warning"))

    def get_info_count(self) -> int:
        """获取信息数量"""
        return len(self.get_findings_by_severity("info"))

    def get_score_label(self) -> str:
        """获取评分等级标签"""
        if self.score >= 90:
            return "优秀"
        elif self.score >= 70:
            return "良好"
        elif self.score >= 50:
            return "一般"
        elif self.score >= 30:
            return "较差"
        else:
            return "差"


class BaseDetector(ABC):
    """
    检测器抽象基类

    所有具体检测器必须继承此类并实现 detect() 方法。
    """

    # 检测器名称（子类必须覆盖）
    name: str = "base"
    # 检测器描述（子类必须覆盖）
    description: str = "基础检测器"

    def detect(self, parsed_content: dict) -> DetectionResult:
        """
        执行检测并返回结果

        Args:
            parsed_content: 由 parsers.parse_content() 返回的解析结果字典，
                           包含 "html", "css", "inline_styles", "framework" 键

        Returns:
            DetectionResult 检测结果
        """
        findings = self._collect_findings(parsed_content)
        score = self._calculate_score(findings)
        summary = self._generate_summary(score, findings)

        return DetectionResult(
            score=score,
            findings=findings,
            summary=summary,
            detector_name=self.name,
        )

    @abstractmethod
    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """
        收集检测发现（子类必须实现）

        Args:
            parsed_content: 解析后的内容

        Returns:
            发现的问题列表
        """
        pass

    def _calculate_score(self, findings: List[Finding]) -> float:
        """
        根据发现计算 0-100 评分

        评分规则：
        - 每个错误扣 10 分
        - 每个警告扣 5 分
        - 每个信息扣 1 分
        - 最低 0 分

        Args:
            findings: 发现的问题列表

        Returns:
            0-100 的评分
        """
        score = 100.0
        for finding in findings:
            if finding.severity == "error":
                score -= 10
            elif finding.severity == "warning":
                score -= 5
            elif finding.severity == "info":
                score -= 1

        return max(0.0, min(100.0, score))

    def _generate_summary(self, score: float, findings: List[Finding]) -> str:
        """
        生成检测结果摘要

        Args:
            score: 评分
            findings: 发现的问题列表

        Returns:
            摘要字符串
        """
        errors = sum(1 for f in findings if f.severity == "error")
        warnings = sum(1 for f in findings if f.severity == "warning")
        infos = sum(1 for f in findings if f.severity == "info")

        label = DetectionResult(score=score).get_score_label()

        parts = [f"{self.name} 检测完成，评分: {score:.1f} ({label})"]
        if errors:
            parts.append(f"{errors} 个错误")
        if warnings:
            parts.append(f"{warnings} 个警告")
        if infos:
            parts.append(f"{infos} 个提示")

        return "，".join(parts) + "。"
