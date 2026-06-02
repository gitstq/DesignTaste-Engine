"""
DesignTaste-Engine 解析器单元测试

测试 HTMLDocumentParser、CSSParser、FrameworkParser。
仅使用 unittest 标准库。
"""

import os
import sys
import tempfile
import unittest

# 确保可以导入项目模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from design_taste.parsers import (
    HTMLDocumentParser,
    CSSParser,
    FrameworkParser,
    parse_content,
    parse_inline_style,
)


# ============================================================
# HTMLDocumentParser 测试
# ============================================================

class TestHTMLDocumentParser(unittest.TestCase):
    """HTML 文档解析器测试"""

    def test_parse_basic_html(self):
        """解析基本 HTML"""
        parser = HTMLDocumentParser()
        parser.feed("<html><body><p>Hello</p></body></html>")
        self.assertGreater(len(parser.elements), 0)

    def test_parse_headings(self):
        """解析标题标签"""
        parser = HTMLDocumentParser()
        parser.feed("<h1>Title</h1><h2>Sub</h2><h3>Section</h3>")
        self.assertEqual(len(parser.heading_elements), 3)
        tags = [h["tag"] for h in parser.heading_elements]
        self.assertEqual(tags, ["h1", "h2", "h3"])

    def test_parse_images(self):
        """解析 img 标签"""
        parser = HTMLDocumentParser()
        parser.feed('<img src="a.jpg" alt="A"><img src="b.jpg">')
        self.assertEqual(len(parser.img_elements), 2)
        self.assertIn("alt", parser.img_elements[0]["attrs"])
        self.assertNotIn("alt", parser.img_elements[1]["attrs"])

    def test_parse_form_elements(self):
        """解析表单元素"""
        parser = HTMLDocumentParser()
        parser.feed(
            '<input type="text"><select><option>A</option></select>'
            '<textarea>Text</textarea><button>Click</button>'
        )
        self.assertEqual(len(parser.form_elements), 4)

    def test_parse_style_content(self):
        """提取 style 标签内容"""
        parser = HTMLDocumentParser()
        parser.feed(
            "<style>body { color: red; } .text { font-size: 16px; }</style>"
        )
        self.assertIn("color", parser.style_content)
        self.assertIn("font-size", parser.style_content)

    def test_parse_multiple_style_tags(self):
        """提取多个 style 标签内容"""
        parser = HTMLDocumentParser()
        parser.feed(
            "<style>.a { color: red; }</style>"
            "<style>.b { color: blue; }</style>"
        )
        self.assertIn(".a", parser.style_content)
        self.assertIn(".b", parser.style_content)

    def test_parse_viewport_meta(self):
        """检测 viewport meta 标签"""
        parser = HTMLDocumentParser()
        parser.feed(
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
        )
        self.assertTrue(parser.has_viewport_meta)

    def test_no_viewport_meta(self):
        """无 viewport meta 标签"""
        parser = HTMLDocumentParser()
        parser.feed("<meta name='description' content='test'>")
        self.assertFalse(parser.has_viewport_meta)

    def test_parse_inline_styles(self):
        """提取内联样式"""
        parser = HTMLDocumentParser()
        parser.feed('<div style="color: red; font-size: 16px;">Text</div>')
        self.assertEqual(len(parser.inline_styles), 1)
        styles = parser.inline_styles[0]["styles"]
        self.assertEqual(styles["color"], "red")
        self.assertEqual(styles["font-size"], "16px")

    def test_parse_aria_attributes(self):
        """提取 ARIA 属性"""
        parser = HTMLDocumentParser()
        parser.feed('<div role="navigation" aria-label="Main menu">Nav</div>')
        self.assertEqual(len(parser.aria_usages), 1)
        aria = parser.aria_usages[0]["aria_attrs"]
        self.assertEqual(aria["role"], "navigation")
        self.assertEqual(aria["aria-label"], "Main menu")

    def test_parse_semantic_elements(self):
        """提取语义化标签"""
        parser = HTMLDocumentParser()
        parser.feed(
            "<header>Head</header><nav>Nav</nav>"
            "<main><article>Art</article></main>"
            "<footer>Foot</footer>"
        )
        tags = [e["tag"] for e in parser.semantic_elements]
        self.assertIn("header", tags)
        self.assertIn("nav", tags)
        self.assertIn("main", tags)
        self.assertIn("article", tags)
        self.assertIn("footer", tags)

    def test_parse_link_elements(self):
        """提取 link 标签"""
        parser = HTMLDocumentParser()
        parser.feed('<link rel="stylesheet" href="style.css">')
        self.assertEqual(len(parser.link_elements), 1)

    def test_parse_text_content(self):
        """提取文本内容"""
        parser = HTMLDocumentParser()
        parser.feed("<p>Hello World</p>")
        self.assertEqual(len(parser.elements), 1)
        self.assertEqual(parser.elements[0].get("text", "").strip(), "Hello World")

    def test_parse_nested_elements(self):
        """解析嵌套元素"""
        parser = HTMLDocumentParser()
        parser.feed("<div><p>Text</p><span>More</span></div>")
        self.assertEqual(len(parser.elements), 3)

    def test_parse_empty_html(self):
        """空 HTML 不应崩溃"""
        parser = HTMLDocumentParser()
        parser.feed("")
        self.assertEqual(len(parser.elements), 0)

    def test_element_has_line_number(self):
        """元素应包含行号"""
        parser = HTMLDocumentParser()
        parser.feed("<p>Line 1</p>\n<p>Line 2</p>")
        self.assertEqual(parser.heading_elements, [])  # p 不是标题
        self.assertEqual(parser.elements[0]["line"], 1)
        self.assertEqual(parser.elements[1]["line"], 2)

    def test_tag_stack_management(self):
        """标签栈应正确管理"""
        parser = HTMLDocumentParser()
        parser.feed("<div><span>Text</span></div>")
        # div 的 parent 应为 None
        div_elem = parser.elements[0]
        self.assertIsNone(div_elem["parent"])
        # span 的 parent 应为 div
        span_elem = parser.elements[1]
        self.assertEqual(span_elem["parent"]["tag"], "div")


# ============================================================
# parse_inline_style 测试
# ============================================================

class TestParseInlineStyle(unittest.TestCase):
    """内联样式解析测试"""

    def test_basic(self):
        result = parse_inline_style("color: red; font-size: 16px;")
        self.assertEqual(result["color"], "red")
        self.assertEqual(result["font-size"], "16px")

    def test_empty(self):
        result = parse_inline_style("")
        self.assertEqual(result, {})

    def test_single_property(self):
        result = parse_inline_style("color: blue")
        self.assertEqual(result["color"], "blue")

    def test_trailing_semicolon(self):
        result = parse_inline_style("color: green;")
        self.assertEqual(result["color"], "green")

    def test_property_case_insensitive(self):
        result = parse_inline_style("COLOR: Red; Font-Size: 16px;")
        self.assertEqual(result["color"], "Red")
        self.assertEqual(result["font-size"], "16px")

    def test_shorthand_margin(self):
        result = parse_inline_style("margin: 10px 20px;")
        self.assertEqual(result["margin"], "10px 20px")


# ============================================================
# CSSParser 测试
# ============================================================

class TestCSSParser(unittest.TestCase):
    """CSS 解析器测试"""

    def test_parse_basic_rules(self):
        """解析基本 CSS 规则"""
        parser = CSSParser("body { color: red; } .text { font-size: 16px; }")
        self.assertEqual(len(parser.rules), 2)
        self.assertEqual(parser.rules[0]["selector"], "body")
        self.assertEqual(parser.rules[0]["declarations"]["color"], "red")

    def test_parse_empty_css(self):
        """空 CSS 不应崩溃"""
        parser = CSSParser("")
        self.assertEqual(len(parser.rules), 0)
        self.assertEqual(len(parser.media_queries), 0)

    def test_extract_variables(self):
        """提取 CSS 变量"""
        css = """
        :root {
            --color-primary: #3366cc;
            --spacing-md: 16px;
            --font-size-base: 1rem;
        }
        """
        parser = CSSParser(css)
        self.assertEqual(len(parser.css_variables), 3)
        self.assertEqual(parser.css_variables["--color-primary"], "#3366cc")
        self.assertEqual(parser.css_variables["--spacing-md"], "16px")

    def test_extract_media_queries(self):
        """提取媒体查询"""
        css = """
        @media (max-width: 768px) {
            .container { width: 100%; }
        }
        @media (min-width: 1200px) {
            .container { max-width: 1200px; }
        }
        """
        parser = CSSParser(css)
        self.assertEqual(len(parser.media_queries), 2)
        self.assertIn("768", parser.media_queries[0]["condition"])
        self.assertIn("1200", parser.media_queries[1]["condition"])

    def test_remove_comments(self):
        """移除 CSS 注释"""
        css = """
        /* This is a comment */
        body { color: red; }
        /* Another comment */
        .text { font-size: 16px; }
        """
        parser = CSSParser(css)
        self.assertEqual(len(parser.rules), 2)

    def test_get_font_sizes(self):
        """获取所有 font-size"""
        css = """
        h1 { font-size: 2rem; }
        p { font-size: 1rem; }
        .small { font-size: 0.875rem; }
        """
        parser = CSSParser(css)
        sizes = parser.get_font_sizes()
        self.assertEqual(len(sizes), 3)

    def test_get_colors(self):
        """获取所有颜色声明"""
        css = """
        body { color: #333; background-color: #fff; }
        .text { color: red; border-color: blue; }
        """
        parser = CSSParser(css)
        colors = parser.get_colors()
        self.assertGreater(len(colors), 0)

    def test_get_spacing(self):
        """获取所有间距声明"""
        css = """
        .container { padding: 16px; margin: 24px; }
        .card { padding: 8px; gap: 12px; }
        """
        parser = CSSParser(css)
        spacings = parser.get_spacing()
        self.assertEqual(len(spacings), 4)

    def test_get_all_properties(self):
        """获取所有属性"""
        css = """
        .a { color: red; }
        .b { color: green; }
        .c { color: blue; }
        """
        parser = CSSParser(css)
        props = parser.get_all_properties()
        self.assertIn("color", props)
        # 同一属性的值不应重复
        self.assertEqual(len(props["color"]), 3)

    def test_media_query_with_rules(self):
        """媒体查询内应包含规则"""
        css = """
        @media (max-width: 768px) {
            .container { width: 100%; padding: 8px; }
            .sidebar { display: none; }
        }
        """
        parser = CSSParser(css)
        self.assertEqual(len(parser.media_queries), 1)
        rules = parser.media_queries[0]["rules"]
        self.assertEqual(len(rules), 2)

    def test_nested_like_css(self):
        """处理类似嵌套的 CSS（不真正支持嵌套，但不应崩溃）"""
        css = """
        .parent { color: red; }
        .parent .child { color: blue; }
        .parent > .child { color: green; }
        """
        parser = CSSParser(css)
        self.assertGreaterEqual(len(parser.rules), 2)


# ============================================================
# FrameworkParser 测试
# ============================================================

class TestFrameworkParser(unittest.TestCase):
    """框架组件解析器测试"""

    def test_parse_vue_template_and_style(self):
        """解析 Vue 单文件组件"""
        vue_content = """
<template>
  <div class="container">
    <h1>{{ title }}</h1>
    <p class="description">{{ desc }}</p>
    <img :src="imageUrl" alt="Vue component" />
  </div>
</template>

<script>
export default {
  data() {
    return {
      title: 'Hello Vue',
      desc: 'A Vue component',
      imageUrl: '/image.png'
    }
  }
}
</script>

<style scoped>
.container {
  padding: 16px;
  color: var(--color-primary);
}
h1 {
  font-size: 2rem;
}
</style>
"""
        result = FrameworkParser._parse_vue(vue_content)
        self.assertEqual(result["framework"], "vue")
        self.assertIn("container", result["html_content"])
        self.assertIn("padding", result["css_content"])
        self.assertIn("font-size", result["css_content"])

    def test_parse_react_styled_components(self):
        """解析 React styled-components"""
        react_content = """
import React from 'react';
import styled from 'styled-components';

const Container = styled.div`
  padding: 16px;
  color: #333;
  background: #fff;
`;

const Title = styled.h1`
  font-size: 2rem;
  margin-bottom: 8px;
`;

function App() {
  return (
    <Container>
      <Title>Hello React</Title>
      <p>A React component</p>
    </Container>
  );
}

export default App;
"""
        result = FrameworkParser._parse_react(react_content)
        self.assertEqual(result["framework"], "react")
        self.assertIn("padding", result["css_content"])
        self.assertIn("font-size", result["css_content"])
        self.assertIn("Hello React", result["html_content"])

    def test_parse_react_inline_styles(self):
        """解析 React 内联样式"""
        react_content = """
function App() {
  return (
    <div style={{ color: 'red', fontSize: '16px' }}>
      <h1 style={{ marginBottom: '8px' }}>Title</h1>
    </div>
  );
}
export default App;
"""
        result = FrameworkParser._parse_react(react_content)
        self.assertEqual(result["framework"], "react")
        # 内联样式应被转换为 CSS 格式
        self.assertIn("font-size", result["css_content"].lower() or result["css_content"])

    def test_parse_svelte(self):
        """解析 Svelte 组件"""
        svelte_content = """
<script>
  let name = 'Svelte';
</script>

<h1>Hello {name}</h1>
<p>A Svelte component</p>

<style>
  h1 {
    color: #333;
    font-size: 2rem;
  }
  p {
    margin-bottom: 16px;
  }
</style>
"""
        result = FrameworkParser._parse_svelte(svelte_content)
        self.assertEqual(result["framework"], "svelte")
        self.assertIn("Hello", result["html_content"])
        self.assertIn("font-size", result["css_content"])

    def test_parse_file_vue(self):
        """通过文件路径解析 Vue 组件"""
        vue_content = """
<template>
  <div class="app"><p>Test</p></div>
</template>
<style>
.app { color: red; }
</style>
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".vue", delete=False, encoding="utf-8"
        ) as f:
            f.write(vue_content)
            f.flush()
            temp_path = f.name

        try:
            result = FrameworkParser.parse_file(temp_path)
            self.assertEqual(result["framework"], "vue")
            self.assertIn("app", result["html_content"])
            self.assertIn("color", result["css_content"])
        finally:
            os.unlink(temp_path)

    def test_parse_file_react(self):
        """通过文件路径解析 React 组件"""
        react_content = """
import React from 'react';
const App = () => <div className="app"><p>Test</p></div>;
export default App;
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".jsx", delete=False, encoding="utf-8"
        ) as f:
            f.write(react_content)
            f.flush()
            temp_path = f.name

        try:
            result = FrameworkParser.parse_file(temp_path)
            self.assertEqual(result["framework"], "react")
            self.assertIn("app", result["html_content"])
        finally:
            os.unlink(temp_path)

    def test_parse_file_nonexistent(self):
        """解析不存在的文件应返回空结果"""
        result = FrameworkParser.parse_file("/nonexistent/file.jsx")
        self.assertEqual(result["html_content"], "")
        self.assertEqual(result["css_content"], "")
        self.assertIsNone(result["framework"])

    def test_js_style_to_css(self):
        """JS 内联样式转换为 CSS"""
        js_style = "color: 'red', fontSize: '16px', marginBottom: '8px'"
        css = FrameworkParser._js_style_to_css(js_style)
        self.assertIn("color: red", css)
        self.assertIn("font-size: 16px", css)
        self.assertIn("margin-bottom: 8px", css)


# ============================================================
# parse_content 主入口测试
# ============================================================

class TestParseContent(unittest.TestCase):
    """parse_content 主入口函数测试"""

    def test_parse_html_string(self):
        """解析 HTML 字符串"""
        result = parse_content("<html><body><p>Test</p></body></html>")
        self.assertIn("html", result)
        self.assertIn("css", result)
        self.assertEqual(result["framework"], "html")

    def test_parse_html_with_style(self):
        """解析包含 style 的 HTML"""
        html = "<html><head><style>body { color: red; }</style></head><body>Test</body></html>"
        result = parse_content(html)
        self.assertIn("color", result["css"].css_text or result["css"].style_content or "")
        self.assertEqual(result["framework"], "html")

    def test_parse_pure_css_string(self):
        """解析纯 CSS 字符串"""
        css = "body { color: red; } .text { font-size: 16px; }"
        result = parse_content(css)
        self.assertEqual(result["framework"], "css")
        self.assertEqual(len(result["css"].rules), 2)

    def test_parse_file(self):
        """解析文件"""
        html = "<html><body><h1>Test</h1></body></html>"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".html", delete=False, encoding="utf-8"
        ) as f:
            f.write(html)
            f.flush()
            temp_path = f.name

        try:
            result = parse_content(temp_path)
            self.assertEqual(result["framework"], "html")
            self.assertEqual(len(result["html"].heading_elements), 1)
        finally:
            os.unlink(temp_path)

    def test_parse_framework_file_vue(self):
        """解析 Vue 文件"""
        vue_content = """
<template><div><p>Test</p></div></template>
<style>.text { color: red; }</style>
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".vue", delete=False, encoding="utf-8"
        ) as f:
            f.write(vue_content)
            f.flush()
            temp_path = f.name

        try:
            result = parse_content(temp_path)
            self.assertEqual(result["framework"], "vue")
            self.assertIn("color", result["css"].css_text or result["css"].style_content or "")
        finally:
            os.unlink(temp_path)

    def test_parse_framework_file_react(self):
        """解析 React 文件"""
        react_content = """
import React from 'react';
const App = () => <div><h1>Test</h1></div>;
export default App;
"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".jsx", delete=False, encoding="utf-8"
        ) as f:
            f.write(react_content)
            f.flush()
            temp_path = f.name

        try:
            result = parse_content(temp_path)
            self.assertEqual(result["framework"], "react")
        finally:
            os.unlink(temp_path)

    def test_parse_nonexistent_file_as_content(self):
        """不存在的文件路径应作为内容字符串处理"""
        result = parse_content("some random text")
        self.assertIn("html", result)
        self.assertIn("css", result)


if __name__ == "__main__":
    unittest.main()
