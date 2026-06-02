"""
设计系统合规性检测器

检测硬编码值与设计令牌的使用情况，评估设计系统的合规程度。
"""

import re
from typing import Dict, List, Set

from . import BaseDetector, Finding


# 硬编码值模式
HARDCODED_PATTERNS = {
    "color": re.compile(r'#[0-9a-fA-F]{3,8}\b'),
    "rgb": re.compile(r'rgb\s*\('),
    "font_size": re.compile(r'font-size\s*:\s*\d+px'),
    "spacing": re.compile(
        r'(?:margin|padding)\s*:\s*\d+px'
    ),
    "border_radius": re.compile(r'border-radius\s*:\s*\d+px'),
    "shadow": re.compile(r'box-shadow\s*:'),
    "z_index": re.compile(r'z-index\s*:\s*-?\d+'),
}


class DesignSystemDetector(BaseDetector):
    """
    设计系统合规性检测器

    检测以下问题：
    - 硬编码颜色值而非使用 CSS 变量
    - 硬编码字体大小
    - 硬编码间距值
    - 缺少 CSS 自定义属性（设计令牌）
    - 魔法数字（无注释的硬编码值）
    - 不一致的命名约定
    """

    name = "design_system"
    description = "检测设计系统合规性和设计令牌使用情况"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集设计系统相关的发现"""
        findings = []

        css = parsed_content.get("css")
        inline_styles = parsed_content.get("inline_styles", [])

        if css:
            findings.extend(self._check_css_variables(css))
            findings.extend(self._check_hardcoded_values(css))
            findings.extend(self._check_design_tokens(css))
            findings.extend(self._check_naming_conventions(css))

        findings.extend(self._check_inline_hardcoded(inline_styles))

        return findings

    def _check_css_variables(self, css) -> List[Finding]:
        """检查 CSS 自定义属性的使用"""
        findings = []

        variables = css.css_variables

        if not variables:
            findings.append(Finding(
                severity="warning",
                category="design_system",
                message="未使用 CSS 自定义属性（设计令牌）",
                suggestion="定义 CSS 变量（如 --color-primary, --spacing-md）来管理设计令牌",
            ))
        else:
            # 检查变量命名规范
            well_named = 0
            poorly_named = 0

            for var_name in variables:
                # 好的命名：有语义的分类前缀
                good_prefixes = [
                    "color", "bg", "text", "font", "spacing", "space",
                    "size", "radius", "shadow", "border", "z",
                    "breakpoint", "transition", "opacity",
                ]
                if any(var_name.startswith(f"--{p}") or var_name.startswith(f"--{p}-")
                       for p in good_prefixes):
                    well_named += 1
                else:
                    poorly_named += 1

            if poorly_named > well_named:
                findings.append(Finding(
                    severity="info",
                    category="design_system",
                    message=f"CSS 变量命名不够规范 ({poorly_named} 个变量缺少语义化前缀)",
                    suggestion="使用语义化前缀命名变量，如 --color-primary, --spacing-md, --font-size-base",
                ))

            findings.append(Finding(
                severity="info",
                category="design_system",
                message=f"定义了 {len(variables)} 个 CSS 自定义属性",
            ))

        return findings

    def _check_hardcoded_values(self, css) -> List[Finding]:
        """检查硬编码值的使用情况"""
        findings = []

        hardcoded_counts = {
            "color": 0,
            "font_size": 0,
            "spacing": 0,
            "border_radius": 0,
            "shadow": 0,
            "z_index": 0,
        }

        total_declarations = 0

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            for prop, value in declarations.items():
                total_declarations += 1
                decl_str = f"{prop}: {value}"

                if HARDCODED_PATTERNS["color"].search(value):
                    # 检查是否使用了 CSS 变量引用
                    if not value.strip().startswith("var("):
                        hardcoded_counts["color"] += 1

                if HARDCODED_PATTERNS["font_size"].search(decl_str):
                    hardcoded_counts["font_size"] += 1

                if HARDCODED_PATTERNS["spacing"].search(decl_str):
                    hardcoded_counts["spacing"] += 1

                if HARDCODED_PATTERNS["border_radius"].search(decl_str):
                    hardcoded_counts["border_radius"] += 1

                if HARDCODED_PATTERNS["shadow"].search(decl_str):
                    hardcoded_counts["shadow"] += 1

                if HARDCODED_PATTERNS["z_index"].search(decl_str):
                    hardcoded_counts["z_index"] += 1

        total_hardcoded = sum(hardcoded_counts.values())

        if total_hardcoded > 0:
            # 计算硬编码比例
            ratio = total_hardcoded / max(total_declarations, 1)

            if ratio > 0.5:
                findings.append(Finding(
                    severity="error",
                    category="design_system",
                    message=f"硬编码值比例过高 ({ratio:.0%})，共 {total_hardcoded} 处硬编码值",
                    suggestion="将硬编码值提取为 CSS 变量（设计令牌），提高可维护性和一致性",
                ))
            elif ratio > 0.3:
                findings.append(Finding(
                    severity="warning",
                    category="design_system",
                    message=f"较多硬编码值 ({ratio:.0%})，共 {total_hardcoded} 处",
                    suggestion="逐步将硬编码值迁移到 CSS 变量中",
                ))

            # 详细报告各类硬编码
            details = []
            for category, count in hardcoded_counts.items():
                if count > 0:
                    details.append(f"{category}: {count} 处")

            if len(details) > 1:
                findings.append(Finding(
                    severity="info",
                    category="design_system",
                    message=f"硬编码值分布: {', '.join(details)}",
                ))

        return findings

    def _check_design_tokens(self, css) -> List[Finding]:
        """检查设计令牌的完整性"""
        findings = []

        variables = css.css_variables

        if not variables:
            return findings

        # 检查常见的设计令牌类别
        token_categories = {
            "颜色": ["color", "bg"],
            "间距": ["spacing", "space", "gap"],
            "字体": ["font", "text"],
            "圆角": ["radius", "rounded"],
            "阴影": ["shadow"],
            "断点": ["breakpoint", "screen"],
            "过渡": ["transition", "duration", "easing"],
        }

        found_categories = set()
        for var_name in variables:
            for category, prefixes in token_categories.items():
                if any(var_name.startswith(f"--{p}") or var_name.startswith(f"--{p}-")
                       for p in prefixes):
                    found_categories.add(category)

        missing_categories = set(token_categories.keys()) - found_categories

        if missing_categories:
            findings.append(Finding(
                severity="info",
                category="design_system",
                message=f"设计令牌缺少以下类别: {', '.join(missing_categories)}",
                suggestion=f"补充缺失的设计令牌类别，建立完整的设计系统基础",
            ))

        return findings

    def _check_naming_conventions(self, css) -> List[Finding]:
        """检查 CSS 命名规范"""
        findings = []

        # 检查选择器命名
        selector_patterns = {
            "BEM": 0,        # .block__element--modifier
            "utility": 0,    # .text-center, .mt-4
            "id_selector": 0,  # #id
            "camelCase": 0,
            "kebab-case": 0,
        }

        for rule in css.rules:
            selector = rule["selector"]

            # 去掉伪类和伪元素
            selector_clean = re.sub(r'[:\[\]>+~]', ' ', selector).strip()

            if selector.startswith("#"):
                selector_patterns["id_selector"] += 1

            if "__" in selector and "--" in selector:
                selector_patterns["BEM"] += 1

            # 工具类模式
            if re.match(r'^\.[a-z]+-\d+$', selector_clean.split()[0] if selector_clean.startswith(".") else ""):
                selector_patterns["utility"] += 1

            # camelCase 检测
            if re.search(r'[a-z][A-Z]', selector):
                selector_patterns["camelCase"] += 1

            # kebab-case 检测
            if re.search(r'[a-z]-[a-z]', selector):
                selector_patterns["kebab-case"] += 1

        if selector_patterns["id_selector"] > 5:
            findings.append(Finding(
                severity="warning",
                category="design_system",
                message=f"过多使用 ID 选择器 ({selector_patterns['id_selector']} 个)，建议使用类选择器",
                suggestion="ID 选择器特异性过高，不利于样式复用和覆盖，建议改用类选择器",
            ))

        if selector_patterns["camelCase"] > selector_patterns["kebab-case"] and selector_patterns["camelCase"] > 3:
            findings.append(Finding(
                severity="info",
                category="design_system",
                message="CSS 类名使用 camelCase 命名，建议使用 kebab-case",
                suggestion="CSS 类名推荐使用 kebab-case 命名（如 .my-component 而非 .myComponent）",
            ))

        return findings

    def _check_inline_hardcoded(self, inline_styles: List[Dict]) -> List[Finding]:
        """检查内联样式中的硬编码值"""
        findings = []

        inline_count = len(inline_styles)

        if inline_count > 10:
            findings.append(Finding(
                severity="error",
                category="design_system",
                message=f"内联样式过多 ({inline_count} 处)，严重违反设计系统原则",
                suggestion="将内联样式提取到 CSS 类中，使用设计令牌统一管理",
            ))
        elif inline_count > 5:
            findings.append(Finding(
                severity="warning",
                category="design_system",
                message=f"内联样式较多 ({inline_count} 处)，建议减少内联样式使用",
                suggestion="将内联样式提取到 CSS 类中，便于维护和复用",
            ))

        return findings
