"""
HTML/CSS 解析器模块

仅使用 Python 标准库实现以下功能：
- 基于 HTMLParser 的 HTML 解析
- CSS 属性提取（style 标签、内联样式、外部 CSS 文件）
- 支持 React/Vue/Svelte 组件文件解析（提取 HTML/CSS 部分）
"""

import os
import re
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple


class HTMLDocumentParser(HTMLParser):
    """
    基于 HTMLParser 的 HTML 文档解析器

    解析 HTML 内容并提取：
    - 标签及其属性
    - 内联样式
    - style 标签中的 CSS 内容
    - 文本内容
    - 文档结构信息
    """

    def __init__(self):
        super().__init__()
        # 存储所有解析到的元素
        self.elements: List[Dict] = []
        # 当前解析路径（标签栈）
        self._tag_stack: List[Dict] = []
        # 从 <style> 标签提取的 CSS 内容
        self.style_content: str = ""
        # 当前是否在 style 标签内
        self._in_style: bool = False
        # 当前 style 标签内容缓冲
        self._style_buffer: str = ""
        # 是否包含 viewport meta 标签
        self.has_viewport_meta: bool = False
        # 所有提取到的内联样式
        self.inline_styles: List[Dict] = []
        # 所有 img 标签
        self.img_elements: List[Dict] = []
        # 所有标题标签
        self.heading_elements: List[Dict] = []
        # 所有表单元素
        self.form_elements: List[Dict] = []
        # 所有 ARIA 属性使用情况
        self.aria_usages: List[Dict] = []
        # 语义化标签使用情况
        self.semantic_elements: List[Dict] = []
        # link 标签（外部资源引用）
        self.link_elements: List[Dict] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        """处理开始标签"""
        attrs_dict = dict(attrs)
        line = self.getpos()[0]

        element = {
            "tag": tag,
            "attrs": attrs_dict,
            "line": line,
            "children": [],
            "parent": self._tag_stack[-1] if self._tag_stack else None,
        }

        # 检查是否为 style 标签
        if tag.lower() == "style":
            self._in_style = True
            self._style_buffer = ""

        # 检查 viewport meta 标签
        if tag.lower() == "meta":
            content = attrs_dict.get("content", "") or ""
            name = attrs_dict.get("name", "") or ""
            if "viewport" in name.lower():
                self.has_viewport_meta = True

        # 收集 img 标签
        if tag.lower() == "img":
            self.img_elements.append(element)

        # 收集标题标签
        if tag.lower() in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.heading_elements.append(element)

        # 收集表单元素
        if tag.lower() in ("input", "select", "textarea", "button"):
            self.form_elements.append(element)

        # 收集 link 标签
        if tag.lower() == "link":
            self.link_elements.append(element)

        # 检查 ARIA 属性
        aria_attrs = {
            k: v for k, v in attrs_dict.items()
            if k.startswith("aria-") or k == "role"
        }
        if aria_attrs:
            self.aria_usages.append({
                "tag": tag,
                "aria_attrs": aria_attrs,
                "line": line,
            })

        # 检查语义化标签
        semantic_tags = {
            "header", "nav", "main", "article", "section",
            "aside", "footer", "figure", "figcaption",
            "details", "summary", "mark", "time",
        }
        if tag.lower() in semantic_tags:
            self.semantic_elements.append(element)

        # 收集内联样式
        style_str = attrs_dict.get("style", "")
        if style_str:
            parsed_styles = parse_inline_style(style_str)
            self.inline_styles.append({
                "tag": tag,
                "styles": parsed_styles,
                "line": line,
            })

        # 加入标签栈
        self._tag_stack.append(element)
        self.elements.append(element)

    def handle_endtag(self, tag: str):
        """处理结束标签"""
        if tag.lower() == "style" and self._in_style:
            self._in_style = False
            self.style_content += self._style_buffer + "\n"
            self._style_buffer = ""

        if self._tag_stack:
            self._tag_stack.pop()

    def handle_data(self, data: str):
        """处理文本数据"""
        if self._in_style:
            self._style_buffer += data

        # 将文本附加到当前元素
        if self._tag_stack:
            self._tag_stack[-1]["text"] = (
                self._tag_stack[-1].get("text", "") + data
            )


def parse_inline_style(style_str: str) -> Dict[str, str]:
    """
    解析内联样式字符串为字典

    Args:
        style_str: CSS 内联样式字符串，如 "color: red; font-size: 16px;"

    Returns:
        属性名到属性值的字典，如 {"color": "red", "font-size": "16px"}
    """
    styles = {}
    if not style_str:
        return styles

    # 按分号分割，然后按冒号分割
    declarations = style_str.split(";")
    for decl in declarations:
        decl = decl.strip()
        if not decl:
            continue
        if ":" in decl:
            prop, _, value = decl.partition(":")
            prop = prop.strip().lower()
            value = value.strip()
            if prop and value:
                styles[prop] = value

    return styles


class CSSParser:
    """
    CSS 解析器

    从 CSS 文本中提取：
    - 选择器及其规则
    - 媒体查询
    - CSS 变量（自定义属性）
    - 各属性的值
    """

    def __init__(self, css_text: str = ""):
        self.css_text = css_text
        self.rules: List[Dict] = []
        self.media_queries: List[Dict] = []
        self.css_variables: Dict[str, str] = {}
        self._parse()

    def _parse(self):
        """解析 CSS 文本"""
        if not self.css_text:
            return

        # 移除注释
        cleaned = self._remove_comments(self.css_text)

        # 提取媒体查询
        self._extract_media_queries(cleaned)

        # 提取 CSS 变量（:root 或其他选择器中的自定义属性）
        self._extract_variables(cleaned)

        # 提取规则
        self._extract_rules(cleaned)

    @staticmethod
    def _remove_comments(css: str) -> str:
        """移除 CSS 注释"""
        return re.sub(r'/\*.*?\*/', '', css, flags=re.DOTALL)

    def _extract_media_queries(self, css: str):
        """提取媒体查询块"""
        # 匹配 @media 查询
        pattern = r'@media\s*([^{]+)\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'
        matches = re.finditer(pattern, css, re.DOTALL)
        for match in matches:
            condition = match.group(1).strip()
            body = match.group(2).strip()
            self.media_queries.append({
                "condition": condition,
                "body": body,
                "rules": self._parse_rules_from_body(body),
            })

    def _extract_variables(self, css: str):
        """提取 CSS 自定义属性（变量）"""
        # 匹配 --variable-name: value;
        pattern = r'(--[\w-]+)\s*:\s*([^;]+);'
        matches = re.finditer(pattern, css)
        for match in matches:
            var_name = match.group(1).strip()
            var_value = match.group(2).strip()
            self.css_variables[var_name] = var_value

    def _extract_rules(self, css: str):
        """提取所有 CSS 规则"""
        self.rules = self._parse_rules_from_body(css)

    @staticmethod
    def _parse_rules_from_body(body: str) -> List[Dict]:
        """从 CSS 文本中解析规则列表"""
        rules = []
        # 简单的规则匹配：选择器 { 属性 }
        pattern = r'([^{}@][^{]*)\{([^{}]+)\}'
        matches = re.finditer(pattern, body)
        for match in matches:
            selector = match.group(1).strip()
            declarations_str = match.group(2).strip()

            declarations = {}
            for decl in declarations_str.split(";"):
                decl = decl.strip()
                if ":" in decl:
                    prop, _, value = decl.partition(":")
                    prop = prop.strip().lower()
                    value = value.strip()
                    if prop and value:
                        declarations[prop] = value

            if selector and declarations:
                rules.append({
                    "selector": selector,
                    "declarations": declarations,
                })

        return rules

    def get_all_properties(self) -> Dict[str, List[str]]:
        """
        获取所有 CSS 属性及其出现过的值

        Returns:
            属性名到值列表的映射
        """
        props: Dict[str, List[str]] = {}
        for rule in self.rules:
            for prop, value in rule["declarations"].items():
                if prop not in props:
                    props[prop] = []
                if value not in props[prop]:
                    props[prop].append(value)
        return props

    def get_font_sizes(self) -> List[Dict]:
        """获取所有 font-size 声明"""
        result = []
        for rule in self.rules:
            if "font-size" in rule["declarations"]:
                result.append({
                    "selector": rule["selector"],
                    "value": rule["declarations"]["font-size"],
                })
        return result

    def get_colors(self) -> List[Dict]:
        """获取所有颜色相关声明"""
        color_props = [
            "color", "background-color", "background",
            "border-color", "border-top-color", "border-bottom-color",
            "border-left-color", "border-right-color",
        ]
        result = []
        for rule in self.rules:
            for prop in color_props:
                if prop in rule["declarations"]:
                    result.append({
                        "selector": rule["selector"],
                        "property": prop,
                        "value": rule["declarations"][prop],
                    })
        return result

    def get_spacing(self) -> List[Dict]:
        """获取所有间距相关声明"""
        spacing_props = [
            "margin", "margin-top", "margin-bottom",
            "margin-left", "margin-right",
            "padding", "padding-top", "padding-bottom",
            "padding-left", "padding-right",
            "gap", "row-gap", "column-gap",
        ]
        result = []
        for rule in self.rules:
            for prop in spacing_props:
                if prop in rule["declarations"]:
                    result.append({
                        "selector": rule["selector"],
                        "property": prop,
                        "value": rule["declarations"][prop],
                    })
        return result


class FrameworkParser:
    """
    框架组件文件解析器

    支持 React (.jsx/.tsx)、Vue (.vue)、Svelte (.svelte) 文件，
    提取其中的 HTML 和 CSS 内容。
    """

    # React/Vue/Svelte 模板中的样式块正则
    STYLE_BLOCK_PATTERNS = {
        "vue": r'<style[^>]*>(.*?)</style>',
        "svelte": r'<style[^>]*>(.*?)</style>',
    }

    # React 的 styled-components / CSS modules 模式
    REACT_STYLE_PATTERNS = {
        "styled": r'styled\.[\w]+`([^`]*)`',
        "css_module": r'className\s*=\s*styles\.([\w-]+)',
        "inline": r'style\s*=\s*\{\{([^}]+)\}\}',
    }

    @staticmethod
    def parse_file(file_path: str) -> Dict:
        """
        解析框架组件文件

        Args:
            file_path: 文件路径

        Returns:
            包含 html_content 和 css_content 的字典
        """
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except (IOError, OSError):
            return {"html_content": "", "css_content": "", "framework": None}

        parser = FrameworkParser()

        if ext in (".jsx", ".tsx"):
            return parser._parse_react(content)
        elif ext == ".vue":
            return parser._parse_vue(content)
        elif ext == ".svelte":
            return parser._parse_svelte(content)
        else:
            # 普通 HTML 文件
            return {
                "html_content": content,
                "css_content": "",
                "framework": "html",
            }

    @staticmethod
    def _parse_react(content: str) -> Dict:
        """解析 React 组件文件"""
        css_parts = []

        # 提取 styled-components 中的 CSS
        styled_matches = re.finditer(
            r'styled\.[\w]+`([^`]*)`', content, re.DOTALL
        )
        for match in styled_matches:
            css_parts.append(match.group(1))

        # 提取 style={{ }} 内联样式中的属性名
        inline_matches = re.finditer(
            r'style\s*=\s*\{\{([^}]+)\}\}', content
        )
        for match in inline_matches:
            # 将 JS 对象风格转换为 CSS
            js_style = match.group(1)
            css_parts.append(FrameworkParser._js_style_to_css(js_style))

        # 提取 className 中的模板字符串样式
        template_matches = re.finditer(
            r'className\s*=\s*`([^`]*)`', content
        )
        for match in template_matches:
            css_parts.append(match.group(1))

        # React 的 HTML 部分就是 JSX 本身（去掉 import 和 export 语句）
        html_content = content
        # 移除 import 语句
        html_content = re.sub(r'import\s+.*?from\s+[\'"].*?[\'"];?', '', html_content)
        # 移除 export 语句
        html_content = re.sub(r'export\s+default\s+.*', '', html_content)
        # 移除 JS 逻辑部分（花括号内的非 JSX 内容）
        # 简单处理：保留标签结构

        return {
            "html_content": html_content,
            "css_content": "\n".join(css_parts),
            "framework": "react",
        }

    @staticmethod
    def _parse_vue(content: str) -> Dict:
        """解析 Vue 单文件组件"""
        html_content = ""
        css_content = ""

        # 提取 <template> 部分
        template_match = re.search(
            r'<template[^>]*>(.*?)</template>', content, re.DOTALL
        )
        if template_match:
            html_content = template_match.group(1).strip()

        # 提取 <style> 部分
        style_match = re.search(
            r'<style[^>]*>(.*?)</style>', content, re.DOTALL
        )
        if style_match:
            css_content = style_match.group(1).strip()

        return {
            "html_content": html_content,
            "css_content": css_content,
            "framework": "vue",
        }

    @staticmethod
    def _parse_svelte(content: str) -> Dict:
        """解析 Svelte 组件文件"""
        html_content = ""
        css_content = ""

        # Svelte 的 HTML 在 <script> 和 <style> 标签之外
        # 提取 <style> 部分
        style_match = re.search(
            r'<style[^>]*>(.*?)</style>', content, re.DOTALL
        )
        if style_match:
            css_content = style_match.group(1).strip()

        # 提取 <script> 部分
        script_match = re.search(
            r'<script[^>]*>(.*?)</script>', content, re.DOTALL
        )

        # HTML 内容是 script 和 style 之外的部分
        html_parts = []
        if script_match:
            html_parts.append(content[:script_match.start()])
            html_parts.append(content[script_match.end():])
        else:
            html_parts.append(content)

        if style_match:
            combined = "".join(html_parts)
            html_parts = [
                combined[:combined.index(style_match.group(0))],
                combined[combined.index(style_match.group(0)) + len(style_match.group(0)):]
            ]

        html_content = "\n".join(html_parts).strip()

        return {
            "html_content": html_content,
            "css_content": css_content,
            "framework": "svelte",
        }

    @staticmethod
    def _js_style_to_css(js_style: str) -> str:
        """
        将 React 内联 style 对象转换为 CSS 格式

        Args:
            js_style: JS 风格的样式字符串，如 "color: 'red', fontSize: '16px'"

        Returns:
            CSS 格式的样式字符串
        """
        css_declarations = []
        # 分割键值对
        pairs = re.findall(r'([\w-]+)\s*:\s*[\'"]?([^,\'"}]+)[\'"]?', js_style)
        for prop, value in pairs:
            # camelCase 转 kebab-case
            kebab_prop = re.sub(
                r'([A-Z])',
                lambda m: '-' + m.group(1).lower(),
                prop
            )
            css_declarations.append(f"{kebab_prop}: {value};")

        return " ".join(css_declarations)


def parse_content(source: str) -> Dict:
    """
    解析内容的主入口函数

    根据内容类型（文件路径或直接内容）自动选择解析方式。

    Args:
        source: 文件路径或 HTML/CSS 内容字符串

    Returns:
        包含解析结果的字典，结构如下：
        {
            "html": HTMLDocumentParser 实例,
            "css": CSSParser 实例,
            "inline_styles": 内联样式列表,
            "framework": 框架类型,
        }
    """
    # 判断是文件路径还是直接内容
    is_file = False
    file_path = source

    if os.path.isfile(source):
        is_file = True
        _, ext = os.path.splitext(source)
        ext = ext.lower()

        # 框架组件文件
        if ext in (".jsx", ".tsx", ".vue", ".svelte"):
            return _parse_framework_file(source)

    # 尝试判断内容类型
    if is_file:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except (IOError, OSError):
            content = source
    else:
        content = source

    # 判断是 HTML 还是纯 CSS
    is_html = bool(re.search(r'<[a-zA-Z][^>]*>', content))
    is_css = bool(re.search(r'[\w-]+\s*:\s*[^;]+;', content)) and not is_html

    if is_css and not is_html:
        # 纯 CSS 内容
        html_parser = HTMLDocumentParser()
        css_parser = CSSParser(content)
        return {
            "html": html_parser,
            "css": css_parser,
            "inline_styles": [],
            "framework": "css",
        }
    else:
        # HTML 内容（可能包含内嵌 CSS）
        html_parser = HTMLDocumentParser()
        html_parser.feed(content)

        css_parser = CSSParser(html_parser.style_content)

        return {
            "html": html_parser,
            "css": css_parser,
            "inline_styles": html_parser.inline_styles,
            "framework": "html",
        }


def _parse_framework_file(file_path: str) -> Dict:
    """解析框架组件文件"""
    result = FrameworkParser.parse_file(file_path)

    html_parser = HTMLDocumentParser()
    if result["html_content"]:
        html_parser.feed(result["html_content"])

    css_parser = CSSParser(result["css_content"])

    return {
        "html": html_parser,
        "css": css_parser,
        "inline_styles": html_parser.inline_styles,
        "framework": result.get("framework", "unknown"),
    }
