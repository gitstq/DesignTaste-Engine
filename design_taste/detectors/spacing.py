"""
间距一致性检测器

检测 margin/padding 模式的不一致性，识别硬编码的间距值。
"""

import re
from typing import Dict, List, Tuple
from collections import Counter

from . import BaseDetector, Finding


def parse_spacing_value(value: str) -> float:
    """
    解析间距值为像素数

    Args:
        value: 间距值字符串

    Returns:
        像素值，解析失败返回 -1
    """
    if not value:
        return -1

    value = value.strip().lower()

    # auto
    if value == "auto":
        return -2  # 特殊标记

    # px
    match = re.match(r'^(\d+(?:\.\d+)?)\s*px$', value)
    if match:
        return float(match.group(1))

    # em/rem (基于 16px)
    match = re.match(r'^(\d+(?:\.\d+)?)\s*(?:em|rem)$', value)
    if match:
        return float(match.group(1)) * 16

    # 百分比
    match = re.match(r'^(\d+(?:\.\d+)?)\s*%$', value)
    if match:
        return float(match.group(1))

    # 纯数字
    match = re.match(r'^(\d+(?:\.\d+)?)$', value)
    if match:
        return float(match.group(1))

    return -1


class SpacingDetector(BaseDetector):
    """
    间距一致性检测器

    检测以下问题：
    - 间距值不一致（如同时使用 8px, 10px, 12px 等不规则的间距）
    - 缺少间距规范（间距值种类过多）
    - 负 margin 的使用
    - 内联样式中的间距设置
    """

    name = "spacing"
    description = "检测间距一致性和规范性"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集间距相关的发现"""
        findings = []

        css = parsed_content.get("css")
        inline_styles = parsed_content.get("inline_styles", [])

        if css:
            findings.extend(self._check_spacing_consistency(css))
            findings.extend(self._check_negative_margins(css))
            findings.extend(self._check_shorthand_consistency(css))

        findings.extend(self._check_inline_spacing(inline_styles))

        return findings

    def _check_spacing_consistency(self, css) -> List[Finding]:
        """检查间距值的一致性"""
        findings = []
        spacing_data = css.get_spacing()

        if not spacing_data:
            findings.append(Finding(
                severity="info",
                category="spacing",
                message="未发现间距声明，将使用浏览器默认值",
                suggestion="建议显式设置间距以控制布局一致性",
            ))
            return findings

        # 收集所有间距值
        spacing_values = []
        for sp in spacing_data:
            px_val = parse_spacing_value(sp["value"])
            if px_val >= 0:
                spacing_values.append({
                    "property": sp["property"],
                    "value": sp["value"],
                    "px": px_val,
                    "selector": sp["selector"],
                })

        if not spacing_values:
            return findings

        # 分析间距值的分布
        px_values = [v["px"] for v in spacing_values]
        unique_values = sorted(set(px_values))

        # 检查间距值是否遵循基数规则（4px 或 8px 的倍数）
        base_4_count = sum(1 for v in px_values if v % 4 == 0)
        base_8_count = sum(1 for v in px_values if v % 8 == 0)

        total = len(px_values)
        if base_4_count / total < 0.7:
            findings.append(Finding(
                severity="warning",
                category="spacing",
                message=f"间距值不符合 4px 基数规则 ({base_4_count}/{total} 个值是 4 的倍数)",
                suggestion="建议使用 4px 或 8px 作为间距基数，所有间距值为基数的倍数",
            ))

        # 检查间距值种类数量
        if len(unique_values) > 10:
            findings.append(Finding(
                severity="warning",
                category="spacing",
                message=f"间距值种类过多 ({len(unique_values)} 种不同的间距值)",
                suggestion="建议使用间距系统（如 4, 8, 12, 16, 24, 32, 48, 64）减少间距种类",
            ))

        # 检查是否有非常接近但不相同的值（如 15px 和 16px）
        close_pairs = self._find_close_values(unique_values, threshold=2)
        if close_pairs:
            for pair in close_pairs:
                findings.append(Finding(
                    severity="warning",
                    category="spacing",
                    message=f"间距值过于接近: {pair[0]}px 和 {pair[1]}px，差异仅 {abs(pair[0] - pair[1])}px",
                    suggestion=f"统一为 {max(pair[0], pair[1])}px 以保持一致性",
                ))

        return findings

    def _check_negative_margins(self, css) -> List[Finding]:
        """检查负 margin 的使用"""
        findings = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            for prop, value in declarations.items():
                if prop.startswith("margin") and value.strip().startswith("-"):
                    findings.append(Finding(
                        severity="warning",
                        category="spacing",
                        message=f"使用负 margin: {prop}: {value} (选择器: {rule['selector']})",
                        suggestion="负 margin 可能导致布局问题，考虑使用 flexbox/grid 的 gap 或 transform 替代",
                    ))

        return findings

    def _check_shorthand_consistency(self, css) -> List[Finding]:
        """检查简写属性的使用一致性"""
        findings = []

        # 检查是否同时使用了简写和分写
        margin_shorthand = 0
        margin_longhand = 0
        padding_shorthand = 0
        padding_longhand = 0

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "margin" in declarations:
                margin_shorthand += 1
            for prop in declarations:
                if prop.startswith("margin-"):
                    margin_longhand += 1
                break
            if "padding" in declarations:
                padding_shorthand += 1
            for prop in declarations:
                if prop.startswith("padding-"):
                    padding_longhand += 1
                break

        if margin_shorthand > 0 and margin_longhand > 0:
            findings.append(Finding(
                severity="info",
                category="spacing",
                message="margin 同时使用了简写和分写形式，建议统一风格",
                suggestion="统一使用 margin 简写或分写形式，保持代码风格一致",
            ))

        if padding_shorthand > 0 and padding_longhand > 0:
            findings.append(Finding(
                severity="info",
                category="spacing",
                message="padding 同时使用了简写和分写形式，建议统一风格",
                suggestion="统一使用 padding 简写或分写形式，保持代码风格一致",
            ))

        return findings

    def _check_inline_spacing(self, inline_styles: List[Dict]) -> List[Finding]:
        """检查内联样式中的间距设置"""
        findings = []

        spacing_props = {
            "margin", "margin-top", "margin-bottom", "margin-left", "margin-right",
            "padding", "padding-top", "padding-bottom", "padding-left", "padding-right",
        }

        inline_spacing_count = 0
        for style_info in inline_styles:
            styles = style_info.get("styles", {})
            for prop in styles:
                if prop in spacing_props:
                    inline_spacing_count += 1

        if inline_spacing_count > 5:
            findings.append(Finding(
                severity="warning",
                category="spacing",
                message=f"发现 {inline_spacing_count} 处内联间距设置，建议使用 CSS 类统一管理",
                suggestion="将内联间距提取到 CSS 类中，使用间距工具类（如 m-4, p-8）统一管理",
            ))

        return findings

    @staticmethod
    def _find_close_values(values: List[float], threshold: float = 2) -> List[Tuple[float, float]]:
        """查找值列表中过于接近的值对"""
        close_pairs = []
        for i in range(len(values)):
            for j in range(i + 1, len(values)):
                diff = abs(values[i] - values[j])
                if 0 < diff <= threshold:
                    close_pairs.append((values[i], values[j]))
        return close_pairs
