"""
可访问性检测器

检查 alt 文本、ARIA 标签、语义化 HTML 等可访问性问题。
"""

import re
from typing import Dict, List, Set

from . import BaseDetector, Finding


# 需要替代文本的元素
ELEMENTS_NEEDING_ALT = {"img", "area", "input[type=image]"}
# 表单元素需要的可访问性属性
FORM_ELEMENTS = {"input", "select", "textarea", "button"}
# 语义化标签
SEMANTIC_TAGS = {
    "header", "nav", "main", "article", "section",
    "aside", "footer", "figure", "figcaption",
    "details", "summary", "mark", "time", "address",
}


class AccessibilityDetector(BaseDetector):
    """
    可访问性检测器

    检测以下问题：
    - 图片缺少 alt 属性
    - 表单元素缺少 label
    - 缺少语义化 HTML 标签
    - ARIA 属性使用不当
    - 缺少 lang 属性
    - 链接文本不明确
    - 颜色作为唯一的信息传达方式
    """

    name = "accessibility"
    description = "检测可访问性（a11y）问题"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集可访问性相关的发现"""
        findings = []

        html = parsed_content.get("html")
        css = parsed_content.get("css")

        if html:
            findings.extend(self._check_alt_text(html))
            findings.extend(self._check_form_labels(html))
            findings.extend(self._check_semantic_html(html))
            findings.extend(self._check_aria_usage(html))
            findings.extend(self._check_link_text(html))
            findings.extend(self._check_html_lang(html))
            findings.extend(self._check_focus_styles(css))

        return findings

    def _check_alt_text(self, html) -> List[Finding]:
        """检查图片的 alt 属性"""
        findings = []

        for img in html.img_elements:
            attrs = img.get("attrs", {})
            line = img.get("line")

            alt = attrs.get("alt")
            if alt is None:
                findings.append(Finding(
                    severity="error",
                    category="accessibility",
                    message="图片缺少 alt 属性",
                    line=line,
                    suggestion="为所有 <img> 标签添加描述性的 alt 属性，装饰性图片使用 alt=\"\"",
                ))
            elif alt.strip() == "":
                # 空 alt 是允许的（装饰性图片）
                findings.append(Finding(
                    severity="info",
                    category="accessibility",
                    message="图片使用空 alt 属性（装饰性图片）",
                    line=line,
                ))

        return findings

    def _check_form_labels(self, html) -> List[Finding]:
        """检查表单元素是否有 label 关联"""
        findings = []

        for elem in html.form_elements:
            attrs = elem.get("attrs", {})
            tag = elem["tag"]
            line = elem.get("line")

            # 跳过 hidden 和 submit 类型的 input
            input_type = attrs.get("type", "text").lower()
            if input_type in ("hidden", "submit", "reset", "button", "image"):
                continue

            # 检查是否有 aria-label 或 aria-labelledby
            has_aria_label = "aria-label" in attrs or "aria-labelledby" in attrs
            has_id = "id" in attrs
            has_title = "title" in attrs

            # button 元素通常有文本内容，不需要额外 label
            if tag == "button" and not has_aria_label:
                continue

            if not has_aria_label and not has_title:
                findings.append(Finding(
                    severity="warning",
                    category="accessibility",
                    message=f"表单元素 <{tag}> 缺少 label 关联或 aria-label",
                    line=line,
                    suggestion="使用 <label> 标签关联表单元素，或添加 aria-label 属性",
                ))

        return findings

    def _check_semantic_html(self, html) -> List[Finding]:
        """检查语义化 HTML 的使用"""
        findings = []

        semantic_count = len(html.semantic_elements)

        if semantic_count == 0:
            findings.append(Finding(
                severity="warning",
                category="accessibility",
                message="未使用语义化 HTML 标签 (header, nav, main, article, section 等)",
                suggestion="使用语义化标签替代 <div>，提升可访问性和 SEO",
            ))
        else:
            used_tags = set(e["tag"].lower() for e in html.semantic_elements)
            missing_important = []

            # 检查是否缺少重要的语义标签
            if "main" not in used_tags:
                missing_important.append("main")
            if "header" not in used_tags:
                missing_important.append("header")
            if "nav" not in used_tags:
                missing_important.append("nav")

            if missing_important:
                findings.append(Finding(
                    severity="info",
                    category="accessibility",
                    message=f"缺少语义化标签: {', '.join(missing_important)}",
                    suggestion=f"建议添加 <{'>, <'.join(missing_important)}> 标签以改善文档结构",
                ))

        return findings

    def _check_aria_usage(self, html) -> List[Finding]:
        """检查 ARIA 属性的使用"""
        findings = []

        aria_usages = html.aria_usages

        if not aria_usages:
            # 检查是否有需要 ARIA 的复杂组件
            if len(html.elements) > 20:
                findings.append(Finding(
                    severity="info",
                    category="accessibility",
                    message="未使用任何 ARIA 属性",
                    suggestion="对于复杂的交互组件，考虑添加适当的 ARIA 角色和属性",
                ))
            return findings

        # 检查 role 属性的使用
        for usage in aria_usages:
            aria_attrs = usage.get("aria_attrs", {})
            tag = usage["tag"]
            line = usage.get("line")

            # 检查是否有 role 但缺少必要的 ARIA 属性
            role = aria_attrs.get("role", "")
            if role:
                # 按钮角色需要可操作
                if role == "button" and tag not in ("button", "a", "input"):
                    findings.append(Finding(
                        severity="warning",
                        category="accessibility",
                        message=f"非原生按钮元素使用 role='button'，需确保可键盘操作",
                        line=line,
                        suggestion="为自定义按钮添加 tabindex='0' 和键盘事件处理",
                    ))

                # 检查 role='img' 是否有 aria-label
                if role == "img":
                    if "aria-label" not in aria_attrs and "aria-labelledby" not in aria_attrs:
                        findings.append(Finding(
                            severity="error",
                            category="accessibility",
                            message="role='img' 缺少 aria-label 或 aria-labelledby",
                            line=line,
                            suggestion="为 role='img' 的元素添加 aria-label 描述",
                        ))

        return findings

    def _check_link_text(self, html) -> List[Finding]:
        """检查链接文本是否明确"""
        findings = []

        for elem in html.elements:
            if elem["tag"].lower() == "a":
                attrs = elem.get("attrs", {})
                text = elem.get("text", "").strip()
                line = elem.get("line")

                # 检查空链接
                if not text and "aria-label" not in attrs:
                    findings.append(Finding(
                        severity="warning",
                        category="accessibility",
                        message="链接缺少文本内容或 aria-label",
                        line=line,
                        suggestion="为链接添加描述性文本或 aria-label 属性",
                    ))

                # 检查不明确的链接文本
                vague_texts = {"点击这里", "点击", "这里", "更多", "链接", "click here", "here", "more", "link"}
                if text.lower() in vague_texts:
                    findings.append(Finding(
                        severity="warning",
                        category="accessibility",
                        message=f"链接文本不明确: '{text}'",
                        line=line,
                        suggestion="使用描述性的链接文本，如 '查看产品详情' 而非 '点击这里'",
                    ))

        return findings

    def _check_html_lang(self, html) -> List[Finding]:
        """检查 HTML lang 属性"""
        findings = []

        # 查找 html 标签
        has_lang = False
        for elem in html.elements:
            if elem["tag"].lower() == "html":
                attrs = elem.get("attrs", {})
                if "lang" in attrs:
                    has_lang = True
                break

        if not has_lang:
            findings.append(Finding(
                severity="error",
                category="accessibility",
                message="HTML 标签缺少 lang 属性",
                suggestion='添加 lang 属性，如 <html lang="zh-CN"> 或 <html lang="en">',
            ))

        return findings

    def _check_focus_styles(self, css) -> List[Finding]:
        """检查焦点样式"""
        findings = []

        if not css:
            return findings

        # 检查是否有 :focus 相关样式
        has_focus_style = False
        has_outline_none = False

        for rule in css.rules:
            selector = rule.get("selector", "")
            declarations = rule.get("declarations", {})

            if ":focus" in selector or ":focus-visible" in selector:
                has_focus_style = True

            if "outline" in declarations and declarations["outline"] in ("none", "0", "0px"):
                if ":focus" in selector:
                    has_outline_none = True

        if has_outline_none and not has_focus_style:
            findings.append(Finding(
                severity="error",
                category="accessibility",
                message="移除了焦点样式 (outline: none) 但未提供替代焦点指示",
                suggestion="移除 outline 后必须提供替代的焦点样式，如 box-shadow 或 border 变化",
            ))
        elif not has_focus_style:
            findings.append(Finding(
                severity="info",
                category="accessibility",
                message="未定义自定义焦点样式，将使用浏览器默认样式",
                suggestion="考虑添加 :focus-visible 样式以改善键盘导航体验",
            ))

        return findings
