"""
布局对称性检测器

检测布局对齐问题、容器宽度不一致、元素居中方式等。
"""

import re
from typing import Dict, List

from . import BaseDetector, Finding


class LayoutDetector(BaseDetector):
    """
    布局对称性检测器

    检测以下问题：
    - 对齐方式不一致
    - 容器宽度设置不规范
    - 元素居中方式不统一
    - 混合使用不同的布局方法
    - 固定宽度可能导致响应式问题
    """

    name = "layout"
    description = "检测布局对称性和对齐一致性问题"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集布局相关的发现"""
        findings = []

        css = parsed_content.get("css")
        inline_styles = parsed_content.get("inline_styles", [])

        if css:
            findings.extend(self._check_alignment_consistency(css))
            findings.extend(self._check_container_widths(css))
            findings.extend(self._check_centering_methods(css))
            findings.extend(self._check_fixed_widths(css))
            findings.extend(self._check_layout_methods(css))

        findings.extend(self._check_inline_layout(inline_styles))

        return findings

    def _check_alignment_consistency(self, css) -> List[Finding]:
        """检查对齐方式的一致性"""
        findings = []

        text_align_values = []
        justify_values = []
        align_items_values = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "text-align" in declarations:
                text_align_values.append({
                    "selector": rule["selector"],
                    "value": declarations["text-align"],
                })
            if "justify-content" in declarations:
                justify_values.append({
                    "selector": rule["selector"],
                    "value": declarations["justify-content"],
                })
            if "align-items" in declarations:
                align_items_values.append({
                    "selector": rule["selector"],
                    "value": declarations["align-items"],
                })

        # 检查 text-align 值的多样性
        if text_align_values:
            unique_aligns = set(v["value"] for v in text_align_values)
            if len(unique_aligns) > 4:
                findings.append(Finding(
                    severity="warning",
                    category="layout",
                    message=f"text-align 值种类过多 ({len(unique_aligns)} 种: {', '.join(unique_aligns)})",
                    suggestion="建议统一文本对齐方式，通常左对齐用于正文，居中用于标题",
                ))

        return findings

    def _check_container_widths(self, css) -> List[Finding]:
        """检查容器宽度设置"""
        findings = []

        container_widths = []
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "max-width" in declarations:
                container_widths.append({
                    "selector": rule["selector"],
                    "property": "max-width",
                    "value": declarations["max-width"],
                })
            elif "width" in declarations:
                container_widths.append({
                    "selector": rule["selector"],
                    "property": "width",
                    "value": declarations["width"],
                })

        if container_widths:
            # 检查是否使用了 max-width 而非固定 width
            fixed_width_count = sum(
                1 for w in container_widths if w["property"] == "width"
            )
            max_width_count = sum(
                1 for w in container_widths if w["property"] == "max-width"
            )

            if fixed_width_count > max_width_count:
                findings.append(Finding(
                    severity="warning",
                    category="layout",
                    message=f"更多使用固定 width ({fixed_width_count}) 而非 max-width ({max_width_count})",
                    suggestion="容器宽度建议使用 max-width 配合 width: 100%，以支持响应式布局",
                ))

            # 检查容器宽度值是否一致
            width_values = set(w["value"] for w in container_widths)
            if len(width_values) > 5:
                findings.append(Finding(
                    severity="info",
                    category="layout",
                    message=f"容器宽度值种类较多 ({len(width_values)} 种)，建议统一容器规范",
                    suggestion="使用统一的容器宽度系统（如 1200px, 960px, 720px）",
                ))

        return findings

    def _check_centering_methods(self, css) -> List[Finding]:
        """检查居中方式的一致性"""
        findings = []

        centering_methods = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            selector = rule["selector"]

            # margin: 0 auto
            margin = declarations.get("margin", "")
            if "auto" in margin:
                centering_methods.append({
                    "selector": selector,
                    "method": "margin: auto",
                })

            # flexbox 居中
            display = declarations.get("display", "")
            justify = declarations.get("justify-content", "")
            align = declarations.get("align-items", "")
            if display == "flex" and "center" in justify:
                centering_methods.append({
                    "selector": selector,
                    "method": "flexbox justify-content: center",
                })

            # grid 居中
            if display == "grid" and "center" in justify:
                centering_methods.append({
                    "selector": selector,
                    "method": "grid justify-content: center",
                })

            # text-align: center
            if declarations.get("text-align") == "center":
                centering_methods.append({
                    "selector": selector,
                    "method": "text-align: center",
                })

        if centering_methods:
            unique_methods = set(m["method"] for m in centering_methods)
            if len(unique_methods) > 3:
                findings.append(Finding(
                    severity="info",
                    category="layout",
                    message=f"使用了 {len(unique_methods)} 种不同的居中方式: {', '.join(unique_methods)}",
                    suggestion="建议统一居中方式，推荐使用 flexbox (display: flex; justify-content: center; align-items: center)",
                ))

        return findings

    def _check_fixed_widths(self, css) -> List[Finding]:
        """检查固定宽度可能导致的问题"""
        findings = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            width = declarations.get("width", "")
            if width:
                # 检查固定像素宽度
                match = re.match(r'^(\d+)px$', width.strip())
                if match:
                    px_val = int(match.group(1))
                    if px_val > 500:
                        findings.append(Finding(
                            severity="warning",
                            category="layout",
                            message=f"大固定宽度 {px_val}px (选择器: {rule['selector']}) 可能影响移动端显示",
                            suggestion=f"将 width: {px_val}px 改为 max-width: {px_val}px 配合 width: 100%",
                        ))

        return findings

    def _check_layout_methods(self, css) -> List[Finding]:
        """检查布局方法的使用"""
        findings = []

        display_values = []
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "display" in declarations:
                display_values.append(declarations["display"])

        if display_values:
            unique_displays = set(display_values)
            # 检查是否混合使用 float 和现代布局
            has_float = "inline-block" in unique_displays or any(
                "float" in d.get("declarations", {}).values()
                for d in [rule for rule in css.rules]
            )
            has_modern = "flex" in unique_displays or "grid" in unique_displays

            if has_float and has_modern:
                findings.append(Finding(
                    severity="warning",
                    category="layout",
                    message="混合使用了传统布局方式 (float/inline-block) 和现代布局 (flex/grid)",
                    suggestion="建议统一使用 flexbox 或 grid 布局，避免混用导致维护困难",
                ))

        # 检查 float 使用
        float_count = 0
        for rule in css.rules:
            declarations = rule.get("declarations", {})
            if "float" in declarations and declarations["float"] != "none":
                float_count += 1

        if float_count > 3:
            findings.append(Finding(
                severity="warning",
                category="layout",
                message=f"大量使用 float ({float_count} 处)，建议迁移到 flexbox/grid",
                suggestion="使用 flexbox 或 grid 替代 float 布局，更易维护和理解",
            ))

        return findings

    def _check_inline_layout(self, inline_styles: List[Dict]) -> List[Finding]:
        """检查内联样式中的布局设置"""
        findings = []

        layout_props = {
            "display", "position", "float", "clear",
            "width", "height", "max-width", "max-height",
            "flex", "flex-direction", "justify-content", "align-items",
        }

        inline_layout_count = 0
        for style_info in inline_styles:
            styles = style_info.get("styles", {})
            for prop in styles:
                if prop in layout_props:
                    inline_layout_count += 1

        if inline_layout_count > 5:
            findings.append(Finding(
                severity="warning",
                category="layout",
                message=f"发现 {inline_layout_count} 处内联布局属性，建议使用 CSS 类统一管理",
                suggestion="将内联布局属性提取到 CSS 类中，便于维护和响应式调整",
            ))

        return findings
