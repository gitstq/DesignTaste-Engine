"""
视觉权重平衡检测器

检测视觉层级问题，包括元素大小对比、颜色权重、间距节奏等。
"""

import re
from typing import Dict, List, Tuple
from collections import Counter

from . import BaseDetector, Finding
from .color_contrast import parse_color, relative_luminance


def estimate_visual_weight(styles: Dict[str, str]) -> float:
    """
    估算元素的视觉权重

    基于以下因素：
    - 字体大小（权重 +size/16）
    - 字体粗细（权重 +weight/100）
    - 颜色对比度（暗色权重更高）
    - 背景色面积（大面积背景增加权重）

    Args:
        styles: CSS 属性字典

    Returns:
        估算的视觉权重值（越大越醒目）
    """
    weight = 0.0

    # 字体大小贡献
    font_size = styles.get("font-size", "16px")
    try:
        size_match = re.match(r'(\d+(?:\.\d+)?)', font_size)
        if size_match:
            weight += float(size_match.group(1)) / 16.0
    except (ValueError, AttributeError):
        pass

    # 字体粗细贡献
    font_weight = styles.get("font-weight", "400")
    try:
        weight += int(font_weight) / 200.0
    except ValueError:
        if font_weight == "bold":
            weight += 0.5
        elif font_weight == "normal":
            weight += 0.2

    # 颜色贡献（暗色文字视觉权重更高）
    color = styles.get("color", "")
    if color:
        rgb = parse_color(color)
        if rgb:
            lum = relative_luminance(rgb)
            # 亮度越低（越暗），权重越高
            weight += (1.0 - lum) * 2

    # 文字装饰
    text_decoration = styles.get("text-decoration", "")
    if "underline" in text_decoration:
        weight += 0.3

    # 文字变换
    text_transform = styles.get("text-transform", "")
    if text_transform == "uppercase":
        weight += 0.2

    return weight


class VisualWeightDetector(BaseDetector):
    """
    视觉权重平衡检测器

    检测以下问题：
    - 视觉层级不清晰（元素权重过于接近）
    - 主次内容权重倒置
    - 颜色权重分配不合理
    - 间距节奏不均匀
    - 元素大小对比不足
    """

    name = "visual_weight"
    description = "检测视觉权重平衡和层级清晰度"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集视觉权重相关的发现"""
        findings = []

        css = parsed_content.get("css")
        html = parsed_content.get("html")
        inline_styles = parsed_content.get("inline_styles", [])

        if css:
            findings.extend(self._check_heading_weights(css))
            findings.extend(self._check_color_weights(css))
            findings.extend(self._check_size_contrast(css))
            findings.extend(self._check_spacing_rhythm(css))

        if html:
            findings.extend(self._check_element_hierarchy(html, inline_styles))

        return findings

    def _check_heading_weights(self, css) -> List[Finding]:
        """检查标题的视觉权重是否形成合理层级"""
        findings = []

        heading_rules = {}
        for rule in css.rules:
            selector = rule["selector"].strip()
            for level in range(1, 7):
                if selector == f"h{level}" or selector.startswith(f"h{level} ") or f".h{level}" in selector:
                    declarations = rule.get("declarations", {})
                    weight = estimate_visual_weight(declarations)
                    if f"h{level}" not in heading_rules or weight > heading_rules[f"h{level}"]:
                        heading_rules[f"h{level}"] = weight

        if heading_rules:
            # 检查标题权重是否递减
            levels = sorted(heading_rules.keys())
            for i in range(len(levels) - 1):
                current = heading_rules[levels[i]]
                next_level = heading_rules[levels[i + 1]]

                if current <= next_level:
                    findings.append(Finding(
                        severity="warning",
                        category="visual_weight",
                        message=f"标题视觉权重未递减: {levels[i]} ({current:.1f}) <= {levels[i+1]} ({next_level:.1f})",
                        suggestion=f"确保 {levels[i]} 的视觉权重大于 {levels[i+1]}，通过字体大小和粗细区分层级",
                    ))

        return findings

    def _check_color_weights(self, css) -> List[Finding]:
        """检查颜色权重的分配"""
        findings = []

        # 收集所有文本颜色
        text_colors = []
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "color" in declarations:
                color_str = declarations["color"]
                rgb = parse_color(color_str)
                if rgb:
                    lum = relative_luminance(rgb)
                    text_colors.append({
                        "selector": rule["selector"],
                        "color": color_str,
                        "luminance": lum,
                    })

        if text_colors:
            # 检查是否有足够的颜色对比层级
            luminances = [c["luminance"] for c in text_colors]
            unique_lums = len(set(round(l, 2) for l in luminances))

            if len(text_colors) > 5 and unique_lums < 3:
                findings.append(Finding(
                    severity="warning",
                    category="visual_weight",
                    message=f"文本颜色亮度层级不足 ({unique_lums} 种)，难以建立视觉层级",
                    suggestion="使用至少 3 种不同亮度的文本颜色（主文本、次文本、辅助文本）",
                ))

            # 检查是否有非常接近的颜色
            for i in range(len(luminances)):
                for j in range(i + 1, len(luminances)):
                    diff = abs(luminances[i] - luminances[j])
                    if 0 < diff < 0.05:
                        findings.append(Finding(
                            severity="info",
                            category="visual_weight",
                            message=f"文本颜色过于接近: '{text_colors[i]['color']}' 和 '{text_colors[j]['color']}'",
                            suggestion="合并过于接近的文本颜色，减少颜色种类",
                        ))

        return findings

    def _check_size_contrast(self, css) -> List[Finding]:
        """检查元素大小对比"""
        findings = []

        # 收集字体大小
        font_sizes = []
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "font-size" in declarations:
                value = declarations["font-size"]
                match = re.match(r'(\d+(?:\.\d+)?)', value)
                if match:
                    font_sizes.append(float(match.group(1)))

        if font_sizes:
            max_size = max(font_sizes)
            min_size = min(font_sizes)

            if max_size > 0:
                ratio = max_size / min_size
                if ratio < 1.5:
                    findings.append(Finding(
                        severity="warning",
                        category="visual_weight",
                        message=f"字体大小对比不足 (最大/最小 = {ratio:.1f})",
                        suggestion="增大标题与正文的字体大小差异，建议比例至少 1.5:1",
                    ))

        return findings

    def _check_spacing_rhythm(self, css) -> List[Finding]:
        """检查间距节奏（垂直韵律）"""
        findings = []

        # 收集垂直间距
        vertical_spacings = []
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            for prop in ["margin-top", "margin-bottom", "padding-top", "padding-bottom"]:
                if prop in declarations:
                    value = declarations[prop]
                    match = re.match(r'(\d+(?:\.\d+)?)', value)
                    if match:
                        vertical_spacings.append(float(match.group(1)))

        if vertical_spacings:
            # 检查间距是否遵循某种节奏
            unique_spacings = sorted(set(vertical_spacings))

            if len(unique_spacings) > 1:
                # 计算间距之间的比值
                ratios = []
                for i in range(1, len(unique_spacings)):
                    if unique_spacings[i - 1] > 0:
                        ratios.append(unique_spacings[i] / unique_spacings[i - 1])

                # 检查比值是否接近整数或常见比例
                irregular_count = 0
                for r in ratios:
                    # 检查是否接近 1, 1.5, 2, 3, 4 等常见比例
                    common_ratios = [1, 1.5, 2, 2.5, 3, 4]
                    is_close = any(abs(r - cr) < 0.3 for cr in common_ratios)
                    if not is_close:
                        irregular_count += 1

                if irregular_count > len(ratios) * 0.5 and len(ratios) > 2:
                    findings.append(Finding(
                        severity="info",
                        category="visual_weight",
                        message="间距值之间缺乏清晰的节奏关系",
                        suggestion="使用一致的间距比例（如 1:2:4 或基于 8px 的倍数）建立垂直韵律",
                    ))

        return findings

    def _check_element_hierarchy(self, html, inline_styles: List[Dict]) -> List[Finding]:
        """检查元素层级的视觉表达"""
        findings = []

        # 检查是否有足够的内容层级
        headings = html.heading_elements
        paragraphs = [e for e in html.elements if e["tag"].lower() in ("p", "span", "div")]
        links = [e for e in html.elements if e["tag"].lower() == "a"]

        if not headings and len(paragraphs) > 5:
            findings.append(Finding(
                severity="warning",
                category="visual_weight",
                message="页面有较多段落但缺少标题层级，视觉层级不清晰",
                suggestion="添加标题标签（h1-h6）来建立清晰的视觉层级",
            ))

        # 检查链接与正文的大小对比
        if links and inline_styles:
            link_sizes = []
            text_sizes = []
            for style_info in inline_styles:
                styles = style_info.get("styles", {})
                if style_info.get("tag") == "a" and "font-size" in styles:
                    link_sizes.append(styles["font-size"])
                elif style_info.get("tag") in ("p", "span") and "font-size" in styles:
                    text_sizes.append(styles["font-size"])

            if link_sizes and text_sizes:
                # 链接应该与正文大小相同或略大
                findings.append(Finding(
                    severity="info",
                    category="visual_weight",
                    message=f"链接字体大小: {set(link_sizes)}, 正文字体大小: {set(text_sizes)}",
                    suggestion="链接字体大小应与正文保持一致，通过颜色和下划线区分",
                ))

        return findings
