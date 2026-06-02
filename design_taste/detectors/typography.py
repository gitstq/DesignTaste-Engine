"""
排版层级检测器

检测字体大小不一致、标题层级违规等排版问题。
"""

import re
from typing import Dict, List

from . import BaseDetector, Finding


# 标准标题层级顺序
HEADING_LEVELS = ["h1", "h2", "h3", "h4", "h5", "h6"]

# 推荐的字体大小比例（基于模块化缩放）
RECOMMENDED_SCALE_RATIOS = [1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]


def parse_font_size(value: str) -> float:
    """
    解析字体大小值为像素数

    支持格式：
    - px: 16px -> 16
    - em: 1.5em (基于 16px 默认) -> 24
    - rem: 1.5rem (基于 16px 默认) -> 24
    - pt: 12pt -> 16
    - %: 150% (基于 16px 默认) -> 24

    Args:
        value: 字体大小字符串

    Returns:
        像素值，解析失败返回 -1
    """
    if not value:
        return -1

    value = value.strip().lower()

    # px
    match = re.match(r'^(\d+(?:\.\d+)?)\s*px$', value)
    if match:
        return float(match.group(1))

    # em/rem (假设基准为 16px)
    match = re.match(r'^(\d+(?:\.\d+)?)\s*(?:em|rem)$', value)
    if match:
        return float(match.group(1)) * 16

    # pt (1pt = 1.333px)
    match = re.match(r'^(\d+(?:\.\d+)?)\s*pt$', value)
    if match:
        return float(match.group(1)) * 1.333

    # 百分比 (基于 16px 默认)
    match = re.match(r'^(\d+(?:\.\d+)?)\s*%$', value)
    if match:
        return float(match.group(1)) / 100 * 16

    # 纯数字（CSS 中视为 px）
    match = re.match(r'^(\d+(?:\.\d+)?)$', value)
    if match:
        return float(match.group(1))

    # 关键字大小
    keyword_sizes = {
        "xx-small": 9, "x-small": 10, "small": 13,
        "medium": 16, "large": 18, "x-large": 24,
        "xx-large": 32, "xxx-large": 48,
        "smaller": 14, "larger": 18,
    }
    if value in keyword_sizes:
        return keyword_sizes[value]

    return -1


def is_relative_unit(value: str) -> bool:
    """检查是否为相对单位"""
    relative_units = ["em", "rem", "%", "vw", "vh", "vmin", "vmax"]
    value = value.strip().lower()
    for unit in relative_units:
        if value.endswith(unit):
            return True
    return False


class TypographyDetector(BaseDetector):
    """
    排版层级检测器

    检测以下问题：
    - 标题层级跳跃（如 h1 直接跳到 h3）
    - 字体大小不一致
    - 缺少字体大小声明
    - 使用绝对单位而非相对单位
    - 行高设置不当
    """

    name = "typography"
    description = "检测排版层级和字体大小一致性问题"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集排版相关的发现"""
        findings = []

        html = parsed_content.get("html")
        css = parsed_content.get("css")
        inline_styles = parsed_content.get("inline_styles", [])

        # 检查标题层级
        if html:
            findings.extend(self._check_heading_hierarchy(html))

        # 检查 CSS 中的字体大小
        if css:
            findings.extend(self._check_font_sizes(css))

        # 检查内联样式中的字体大小
        findings.extend(self._check_inline_font_sizes(inline_styles))

        # 检查行高
        if css:
            findings.extend(self._check_line_heights(css))

        return findings

    def _check_heading_hierarchy(self, html) -> List[Finding]:
        """检查标题层级是否合理"""
        findings = []
        headings = html.heading_elements

        if not headings:
            findings.append(Finding(
                severity="info",
                category="typography",
                message="未发现标题标签，建议使用 h1-h6 建立内容层级",
                suggestion="使用语义化标题标签（h1-h6）来组织页面内容结构",
            ))
            return findings

        # 检查标题层级跳跃
        prev_level = 0
        for heading in headings:
            tag = heading["tag"].lower()
            level = int(tag[1])
            line = heading.get("line")

            # 检查是否跳级（允许 h1 开始，或只降一级）
            if prev_level > 0 and level > prev_level + 1:
                findings.append(Finding(
                    severity="error",
                    category="typography",
                    message=f"标题层级跳跃: {heading['tag']} 出现在 h{prev_level} 之后，应使用 h{prev_level + 1}",
                    line=line,
                    suggestion=f"将 {tag} 改为 h{prev_level + 1} 以保持标题层级连续性",
                ))

            prev_level = level

        # 检查是否有多个 h1
        h1_count = sum(1 for h in headings if h["tag"].lower() == "h1")
        if h1_count > 1:
            findings.append(Finding(
                severity="warning",
                category="typography",
                message=f"页面包含 {h1_count} 个 h1 标签，建议每页只使用一个 h1",
                suggestion="每页应只有一个 h1 标签作为主标题，其余标题使用 h2-h6",
            ))

        return findings

    def _check_font_sizes(self, css) -> List[Finding]:
        """检查 CSS 中的字体大小一致性"""
        findings = []
        font_sizes = css.get_font_sizes()

        if not font_sizes:
            findings.append(Finding(
                severity="info",
                category="typography",
                message="CSS 中未定义 font-size，将使用浏览器默认值",
                suggestion="建议显式设置基础 font-size（推荐使用 rem 单位）",
            ))
            return findings

        # 检查是否使用了绝对单位
        absolute_unit_count = 0
        relative_unit_count = 0

        for fs in font_sizes:
            value = fs["value"]
            px_size = parse_font_size(value)

            if px_size < 0:
                # 无法解析的值
                findings.append(Finding(
                    severity="warning",
                    category="typography",
                    message=f"无法解析的字体大小值: '{value}' (选择器: {fs['selector']})",
                    suggestion="使用标准 CSS 字体大小单位（px, em, rem, %）",
                ))
                continue

            if is_relative_unit(value):
                relative_unit_count += 1
            elif value.endswith("px") or value.endswith("pt"):
                absolute_unit_count += 1

        # 建议使用相对单位
        if absolute_unit_count > relative_unit_count and absolute_unit_count > 0:
            findings.append(Finding(
                severity="warning",
                category="typography",
                message=f"字体大小主要使用绝对单位 ({absolute_unit_count} 处)，建议使用相对单位 (em/rem)",
                suggestion="使用 rem 或 em 单位代替 px，以支持用户字体大小偏好和响应式设计",
            ))

        # 检查字体大小种类是否过多
        unique_sizes = set(fs["value"] for fs in font_sizes)
        if len(unique_sizes) > 8:
            findings.append(Finding(
                severity="warning",
                category="typography",
                message=f"字体大小种类过多 ({len(unique_sizes)} 种)，建议使用设计系统的排版规范",
                suggestion="将字体大小精简到 5-8 种，使用模块化缩放比例",
            ))

        return findings

    def _check_inline_font_sizes(self, inline_styles: List[Dict]) -> List[Finding]:
        """检查内联样式中的字体大小"""
        findings = []

        inline_font_count = 0
        for style_info in inline_styles:
            styles = style_info.get("styles", {})
            if "font-size" in styles:
                inline_font_count += 1

        if inline_font_count > 3:
            findings.append(Finding(
                severity="warning",
                category="typography",
                message=f"发现 {inline_font_count} 处内联 font-size，建议使用 CSS 类统一管理",
                suggestion="将内联字体大小提取到 CSS 类中，便于维护和一致性管理",
            ))

        return findings

    def _check_line_heights(self, css) -> List[Finding]:
        """检查行高设置"""
        findings = []
        line_heights = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "line-height" in declarations:
                lh_value = declarations["line-height"]
                line_heights.append({
                    "selector": rule["selector"],
                    "value": lh_value,
                })

        if not line_heights:
            findings.append(Finding(
                severity="info",
                category="typography",
                message="未显式设置 line-height，将使用浏览器默认值 (约 1.2)",
                suggestion="建议设置合适的行高（正文推荐 1.5-1.8，标题推荐 1.1-1.3）",
            ))
        else:
            # 检查行高值是否合理
            for lh in line_heights:
                value = lh["value"].strip()
                try:
                    # 纯数字（无单位）是最佳实践
                    num_val = float(value)
                    if num_val < 1.0:
                        findings.append(Finding(
                            severity="warning",
                            category="typography",
                            message=f"行高过小: {value} (选择器: {lh['selector']})",
                            suggestion="行高建议不低于 1.0，正文推荐 1.5-1.8",
                        ))
                    elif num_val > 3.0:
                        findings.append(Finding(
                            severity="info",
                            category="typography",
                            message=f"行高较大: {value} (选择器: {lh['selector']})",
                            suggestion="过大的行高可能影响阅读体验，建议正文不超过 2.0",
                        ))
                except ValueError:
                    # 非纯数字值
                    pass

        return findings
