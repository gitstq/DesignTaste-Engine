"""
响应式适配检测器

检查 viewport meta 标签、媒体查询使用、响应式单位等。
"""

import re
from typing import Dict, List

from . import BaseDetector, Finding


class ResponsiveDetector(BaseDetector):
    """
    响应式适配检测器

    检测以下问题：
    - 缺少 viewport meta 标签
    - 缺少媒体查询
    - 使用固定像素单位而非响应式单位
    - 图片缺少响应式处理
    - 缺少断点系统
    """

    name = "responsive"
    description = "检测响应式适配和移动端兼容性"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集响应式相关的发现"""
        findings = []

        html = parsed_content.get("html")
        css = parsed_content.get("css")

        if html:
            findings.extend(self._check_viewport(html))
            findings.extend(self._check_responsive_images(html))

        if css:
            findings.extend(self._check_media_queries(css))
            findings.extend(self._check_responsive_units(css))
            findings.extend(self._check_breakpoints(css))

        return findings

    def _check_viewport(self, html) -> List[Finding]:
        """检查 viewport meta 标签"""
        findings = []

        if not html.has_viewport_meta:
            findings.append(Finding(
                severity="error",
                category="responsive",
                message="缺少 viewport meta 标签，移动端显示可能异常",
                suggestion='添加 <meta name="viewport" content="width=device-width, initial-scale=1.0">',
            ))
        else:
            findings.append(Finding(
                severity="info",
                category="responsive",
                message="已设置 viewport meta 标签",
            ))

        return findings

    def _check_responsive_images(self, html) -> List[Finding]:
        """检查图片的响应式处理"""
        findings = []

        for img in html.img_elements:
            attrs = img.get("attrs", {})
            line = img.get("line")
            has_width = "width" in attrs
            has_height = "height" in attrs
            has_max_width_style = False

            # 检查是否有 max-width: 100% 的内联样式
            style = attrs.get("style", "")
            if "max-width" in style and "100%" in style:
                has_max_width_style = True

            # 检查是否设置了固定宽度但没有响应式处理
            if has_width and not has_max_width_style:
                width_val = attrs.get("width", "")
                # 如果是像素值
                if re.match(r'^\d+px$', str(width_val)):
                    findings.append(Finding(
                        severity="warning",
                        category="responsive",
                        message=f"图片设置了固定宽度 ({width_val})，可能导致移动端溢出",
                        line=line,
                        suggestion="为图片添加 max-width: 100% 和 height: auto 以支持响应式",
                    ))

        return findings

    def _check_media_queries(self, css) -> List[Finding]:
        """检查媒体查询的使用"""
        findings = []

        media_queries = css.media_queries

        if not media_queries:
            findings.append(Finding(
                severity="error",
                category="responsive",
                message="未使用媒体查询，页面可能无法适配不同屏幕尺寸",
                suggestion="添加媒体查询以适配移动端、平板和桌面端",
            ))
        else:
            # 检查媒体查询是否覆盖了常见断点
            breakpoints_found = set()
            for mq in media_queries:
                condition = mq["condition"].lower()
                # 提取断点值
                max_matches = re.findall(r'max-width\s*:\s*(\d+)px', condition)
                min_matches = re.findall(r'min-width\s*:\s*(\d+)px', condition)
                for val in max_matches + min_matches:
                    breakpoints_found.add(int(val))

            # 常见断点
            common_breakpoints = {
                320: "移动端 (320px)",
                480: "小屏移动端 (480px)",
                576: "小屏 (576px)",
                640: "中屏移动端 (640px)",
                768: "平板 (768px)",
                992: "中屏桌面 (992px)",
                1024: "平板横屏 (1024px)",
                1200: "大屏桌面 (1200px)",
                1440: "超大屏 (1440px)",
            }

            covered = set()
            for bp, label in common_breakpoints.items():
                for found_bp in breakpoints_found:
                    if abs(bp - found_bp) <= 32:  # 允许 32px 误差
                        covered.add(bp)

            missing = common_breakpoints.keys() - covered

            if len(breakpoints_found) < 2:
                findings.append(Finding(
                    severity="warning",
                    category="responsive",
                    message=f"媒体查询断点较少 ({len(breakpoints_found)} 个)，建议覆盖更多设备尺寸",
                    suggestion="建议至少包含移动端 (<768px) 和桌面端 (>768px) 两个断点",
                ))

            findings.append(Finding(
                severity="info",
                category="responsive",
                message=f"发现 {len(media_queries)} 个媒体查询，断点: {sorted(breakpoints_found)}px",
            ))

        return findings

    def _check_responsive_units(self, css) -> List[Finding]:
        """检查是否使用了响应式单位"""
        findings = []

        # 统计单位使用情况
        unit_counts = {
            "px": 0,
            "em": 0,
            "rem": 0,
            "%": 0,
            "vw": 0,
            "vh": 0,
            "vmin": 0,
            "vmax": 0,
        }

        responsive_units = {"em", "rem", "%", "vw", "vh", "vmin", "vmax"}

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            for prop, value in declarations.items():
                value = value.strip().lower()
                for unit in unit_counts:
                    if value.endswith(unit):
                        unit_counts[unit] += 1

        total = sum(unit_counts.values())
        if total > 0:
            responsive_count = sum(unit_counts[u] for u in responsive_units)
            px_count = unit_counts["px"]

            if px_count > responsive_count * 3 and px_count > 10:
                findings.append(Finding(
                    severity="warning",
                    category="responsive",
                    message=f"大量使用 px 单位 ({px_count} 处)，响应式单位仅 {responsive_count} 处",
                    suggestion="在字体大小和间距中使用 rem/em 单位，在容器宽度中使用 %/vw 单位",
                ))

        return findings

    def _check_breakpoints(self, css) -> List[Finding]:
        """检查断点系统"""
        findings = []

        media_queries = css.media_queries
        if not media_queries:
            return findings

        # 检查是否有 mobile-first 的写法（min-width）
        min_width_count = 0
        max_width_count = 0

        for mq in media_queries:
            condition = mq["condition"].lower()
            if "min-width" in condition:
                min_width_count += 1
            if "max-width" in condition:
                max_width_count += 1

        if max_width_count > min_width_count and max_width_count > 0:
            findings.append(Finding(
                severity="info",
                category="responsive",
                message="使用 desktop-first 媒体查询策略 (max-width)，建议考虑 mobile-first (min-width)",
                suggestion="Mobile-first 策略使用 min-width，代码更简洁且更符合渐进增强原则",
            ))

        return findings
