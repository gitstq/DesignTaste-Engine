"""
DesignTaste-Engine 核心引擎单元测试

测试所有检测器和完整分析流程。
仅使用 unittest 标准库。
"""

import os
import sys
import unittest

# 确保可以导入项目模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from design_taste.detectors.color_contrast import (
    ColorContrastDetector,
    parse_color,
    relative_luminance,
    contrast_ratio,
    WCAG_AA_NORMAL,
    WCAG_AAA_NORMAL,
)
from design_taste.detectors.typography import (
    TypographyDetector,
    parse_font_size,
    is_relative_unit,
)
from design_taste.detectors.spacing import SpacingDetector, parse_spacing_value
from design_taste.detectors.accessibility import AccessibilityDetector
from design_taste.detectors.design_system import DesignSystemDetector
from design_taste.engine import DesignTasteEngine, DimensionResult, OverallReport
from design_taste.parsers import parse_content


# ============================================================
# 辅助函数
# ============================================================

def make_parsed_content(html_str="", css_str=""):
    """构造解析后的内容字典用于测试"""
    from design_taste.parsers import HTMLDocumentParser, CSSParser

    html_parser = HTMLDocumentParser()
    if html_str:
        html_parser.feed(html_str)

    css_parser = CSSParser(css_str)

    return {
        "html": html_parser,
        "css": css_parser,
        "inline_styles": html_parser.inline_styles,
        "framework": "html",
    }


# ============================================================
# ColorContrastDetector 测试
# ============================================================

class TestColorContrastDetector(unittest.TestCase):
    """颜色对比度检测器测试"""

    # ---------- parse_color 测试 ----------

    def test_parse_hex_6digit(self):
        self.assertEqual(parse_color("#ffffff"), (255, 255, 255))
        self.assertEqual(parse_color("#000000"), (0, 0, 0))
        self.assertEqual(parse_color("#ff0000"), (255, 0, 0))

    def test_parse_hex_3digit(self):
        self.assertEqual(parse_color("#fff"), (255, 255, 255))
        self.assertEqual(parse_color("#000"), (0, 0, 0))
        self.assertEqual(parse_color("#f00"), (255, 0, 0))

    def test_parse_rgb(self):
        self.assertEqual(parse_color("rgb(255, 255, 255)"), (255, 255, 255))
        self.assertEqual(parse_color("rgb(0, 0, 0)"), (0, 0, 0))
        self.assertEqual(parse_color("rgb(128, 64, 32)"), (128, 64, 32))

    def test_parse_rgba(self):
        result = parse_color("rgba(255, 0, 0, 0.5)")
        self.assertEqual(result, (255, 0, 0))

    def test_parse_color_name(self):
        self.assertEqual(parse_color("white"), (255, 255, 255))
        self.assertEqual(parse_color("black"), (0, 0, 0))
        self.assertEqual(parse_color("red"), (255, 0, 0))
        self.assertEqual(parse_color("blue"), (0, 0, 255))

    def test_parse_color_none(self):
        self.assertIsNone(parse_color(""))
        self.assertIsNone(parse_color("notacolor"))
        self.assertIsNone(parse_color("#gggggg"))

    # ---------- relative_luminance 测试 ----------

    def test_luminance_white(self):
        self.assertAlmostEqual(relative_luminance((255, 255, 255)), 1.0, places=2)

    def test_luminance_black(self):
        self.assertAlmostEqual(relative_luminance((0, 0, 0)), 0.0, places=2)

    def test_luminance_midgray(self):
        lum = relative_luminance((128, 128, 128))
        self.assertGreater(lum, 0.0)
        self.assertLess(lum, 1.0)

    # ---------- contrast_ratio 测试 ----------

    def test_contrast_black_white(self):
        ratio = contrast_ratio((0, 0, 0), (255, 255, 255))
        self.assertAlmostEqual(ratio, 21.0, places=1)

    def test_contrast_same_color(self):
        ratio = contrast_ratio((128, 128, 128), (128, 128, 128))
        self.assertAlmostEqual(ratio, 1.0, places=1)

    def test_contrast_order_invariant(self):
        r1 = contrast_ratio((0, 0, 0), (255, 255, 255))
        r2 = contrast_ratio((255, 255, 255), (0, 0, 0))
        self.assertAlmostEqual(r1, r2, places=5)

    # ---------- ColorContrastDetector 检测测试 ----------

    def test_good_contrast_passes(self):
        """高对比度应产生 info 或无 error"""
        css_str = """
        body {
            color: #000000;
            background-color: #ffffff;
        }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = ColorContrastDetector()
        result = detector.detect(parsed)
        # 黑白对比度 21:1，远超标准
        errors = [f for f in result.findings if f.severity == "error"]
        self.assertEqual(len(errors), 0, "高对比度不应产生 error")

    def test_poor_contrast_fails(self):
        """低对比度应产生 error"""
        css_str = """
        .low-contrast {
            color: #999999;
            background-color: #aaaaaa;
        }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = ColorContrastDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"]
        self.assertGreater(len(errors), 0, "低对比度应产生 error")

    def test_no_css_no_crash(self):
        """空 CSS 不应崩溃"""
        parsed = make_parsed_content(css_str="")
        detector = ColorContrastDetector()
        result = detector.detect(parsed)
        self.assertIsInstance(result.score, float)

    def test_inline_style_contrast(self):
        """内联样式中的颜色对比度也应被检测"""
        html_str = (
            '<div style="color: #aaaaaa; background-color: #bbbbbb;">'
            'text</div>'
        )
        parsed = make_parsed_content(html_str=html_str)
        detector = ColorContrastDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"]
        self.assertGreater(len(errors), 0, "内联样式低对比度应产生 error")


# ============================================================
# TypographyDetector 测试
# ============================================================

class TestTypographyDetector(unittest.TestCase):
    """排版检测器测试"""

    # ---------- parse_font_size 测试 ----------

    def test_parse_px(self):
        self.assertAlmostEqual(parse_font_size("16px"), 16.0)
        self.assertAlmostEqual(parse_font_size("24px"), 24.0)
        self.assertAlmostEqual(parse_font_size("1.5px"), 1.5)

    def test_parse_em(self):
        self.assertAlmostEqual(parse_font_size("1em"), 16.0)
        self.assertAlmostEqual(parse_font_size("1.5em"), 24.0)
        self.assertAlmostEqual(parse_font_size("2rem"), 32.0)

    def test_parse_pt(self):
        self.assertAlmostEqual(parse_font_size("12pt"), 12 * 1.333, places=0)

    def test_parse_percent(self):
        self.assertAlmostEqual(parse_font_size("150%"), 24.0)
        self.assertAlmostEqual(parse_font_size("100%"), 16.0)

    def test_parse_keyword(self):
        self.assertEqual(parse_font_size("medium"), 16)
        self.assertEqual(parse_font_size("large"), 18)
        self.assertEqual(parse_font_size("small"), 13)

    def test_parse_invalid(self):
        self.assertEqual(parse_font_size(""), -1)
        self.assertEqual(parse_font_size("abc"), -1)

    # ---------- is_relative_unit 测试 ----------

    def test_is_relative(self):
        self.assertTrue(is_relative_unit("1em"))
        self.assertTrue(is_relative_unit("1.5rem"))
        self.assertTrue(is_relative_unit("100%"))
        self.assertTrue(is_relative_unit("10vw"))

    def test_is_not_relative(self):
        self.assertFalse(is_relative_unit("16px"))
        self.assertFalse(is_relative_unit("12pt"))
        self.assertFalse(is_relative_unit("normal"))

    # ---------- TypographyDetector 检测测试 ----------

    def test_good_heading_hierarchy(self):
        """正确的标题层级不应产生 error"""
        html_str = "<h1>Title</h1><h2>Subtitle</h2><h3>Section</h3>"
        parsed = make_parsed_content(html_str=html_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"]
        self.assertEqual(len(errors), 0, "正确标题层级不应产生 error")

    def test_heading_skip_error(self):
        """标题跳级应产生 error"""
        html_str = "<h1>Title</h1><h3>Skip h2</h3>"
        parsed = make_parsed_content(html_str=html_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"]
        self.assertGreater(len(errors), 0, "标题跳级应产生 error")

    def test_multiple_h1_warning(self):
        """多个 h1 应产生 warning"""
        html_str = "<h1>First</h1><h1>Second</h1>"
        parsed = make_parsed_content(html_str=html_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"]
        self.assertGreater(len(warnings), 0, "多个 h1 应产生 warning")

    def test_no_headings_info(self):
        """无标题应产生 info"""
        html_str = "<p>Some text</p>"
        parsed = make_parsed_content(html_str=html_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        infos = [f for f in result.findings if f.severity == "info"]
        self.assertGreater(len(infos), 0, "无标题应产生 info")

    def test_absolute_units_warning(self):
        """主要使用绝对单位应产生 warning"""
        css_str = """
        .text { font-size: 16px; }
        .title { font-size: 24px; }
        .big { font-size: 32px; }
        .small { font-size: 12px; }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "绝对单位" in f.message]
        self.assertGreater(len(warnings), 0, "绝对单位应产生 warning")

    def test_too_many_font_sizes_warning(self):
        """字体大小种类过多应产生 warning"""
        css_str = "\n".join(
            f".s{i} {{ font-size: {i}px; }}"
            for i in range(1, 11)
        )
        parsed = make_parsed_content(css_str=css_str)
        detector = TypographyDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "种类过多" in f.message]
        self.assertGreater(len(warnings), 0, "字体大小种类过多应产生 warning")


# ============================================================
# SpacingDetector 测试
# ============================================================

class TestSpacingDetector(unittest.TestCase):
    """间距检测器测试"""

    # ---------- parse_spacing_value 测试 ----------

    def test_parse_px(self):
        self.assertAlmostEqual(parse_spacing_value("8px"), 8.0)
        self.assertAlmostEqual(parse_spacing_value("16px"), 16.0)

    def test_parse_em(self):
        self.assertAlmostEqual(parse_spacing_value("1em"), 16.0)
        self.assertAlmostEqual(parse_spacing_value("2rem"), 32.0)

    def test_parse_percent(self):
        self.assertAlmostEqual(parse_spacing_value("50%"), 50.0)

    def test_parse_auto(self):
        self.assertEqual(parse_spacing_value("auto"), -2)

    def test_parse_invalid(self):
        self.assertEqual(parse_spacing_value(""), -1)
        self.assertEqual(parse_spacing_value("abc"), -1)

    # ---------- SpacingDetector 检测测试 ----------

    def test_consistent_spacing_no_warning(self):
        """一致的 8px 基数间距不应产生基数规则 warning"""
        css_str = """
        .container { padding: 16px; margin: 24px; }
        .card { padding: 8px; margin: 32px; }
        .section { gap: 16px; }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = SpacingDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "基数规则" in f.message]
        self.assertEqual(len(warnings), 0, "一致间距不应产生基数规则 warning")

    def test_inconsistent_spacing_warning(self):
        """不一致的间距应产生 warning"""
        css_str = "\n".join(
            f".s{i} {{ margin: {i}px; padding: {i * 3 + 1}px; }}"
            for i in range(1, 8)
        )
        parsed = make_parsed_content(css_str=css_str)
        detector = SpacingDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"]
        self.assertGreater(len(warnings), 0, "不一致间距应产生 warning")

    def test_negative_margin_warning(self):
        """负 margin 应产生 warning"""
        css_str = """
        .offset { margin-top: -10px; }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = SpacingDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "负 margin" in f.message]
        self.assertGreater(len(warnings), 0, "负 margin 应产生 warning")

    def test_no_spacing_info(self):
        """无间距声明应产生 info"""
        css_str = ".text { color: red; }"
        parsed = make_parsed_content(css_str=css_str)
        detector = SpacingDetector()
        result = detector.detect(parsed)
        infos = [f for f in result.findings if f.severity == "info"]
        self.assertGreater(len(infos), 0, "无间距应产生 info")


# ============================================================
# AccessibilityDetector 测试
# ============================================================

class TestAccessibilityDetector(unittest.TestCase):
    """可访问性检测器测试"""

    def test_missing_alt_error(self):
        """缺少 alt 应产生 error"""
        html_str = '<img src="photo.jpg">'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "alt" in f.message]
        self.assertGreater(len(errors), 0, "缺少 alt 应产生 error")

    def test_has_alt_no_error(self):
        """有 alt 不应产生 alt error"""
        html_str = '<img src="photo.jpg" alt="A beautiful photo">'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "alt" in f.message]
        self.assertEqual(len(errors), 0, "有 alt 不应产生 alt error")

    def test_empty_alt_info(self):
        """空 alt（装饰性图片）应产生 info"""
        html_str = '<img src="decor.png" alt="">'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        infos = [f for f in result.findings if f.severity == "info"
                  and "装饰性" in f.message]
        self.assertGreater(len(infos), 0, "空 alt 应产生 info")

    def test_missing_lang_error(self):
        """缺少 lang 属性应产生 error"""
        html_str = "<html><body>Content</body></html>"
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "lang" in f.message]
        self.assertGreater(len(errors), 0, "缺少 lang 应产生 error")

    def test_has_lang_no_error(self):
        """有 lang 不应产生 lang error"""
        html_str = '<html lang="zh-CN"><body>Content</body></html>'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "lang" in f.message]
        self.assertEqual(len(errors), 0, "有 lang 不应产生 lang error")

    def test_no_semantic_html_warning(self):
        """无语义化标签应产生 warning"""
        html_str = '<div><div><div><span>text</span></div></div></div>'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "语义化" in f.message]
        self.assertGreater(len(warnings), 0, "无语义化标签应产生 warning")

    def test_has_semantic_html(self):
        """有语义化标签不应产生语义化 warning"""
        html_str = (
            '<header><nav>Nav</nav></header>'
            '<main><article><section>Content</section></article></main>'
            '<footer>Footer</footer>'
        )
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "未使用语义化" in f.message]
        self.assertEqual(len(warnings), 0, "有语义化标签不应产生语义化 warning")

    def test_form_input_no_label_warning(self):
        """表单 input 缺少 label 应产生 warning"""
        html_str = '<input type="text" name="username">'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "label" in f.message]
        self.assertGreater(len(warnings), 0, "缺少 label 应产生 warning")

    def test_form_input_with_aria_label(self):
        """有 aria-label 不应产生 label warning"""
        html_str = '<input type="text" aria-label="Username">'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "label" in f.message]
        self.assertEqual(len(warnings), 0, "有 aria-label 不应产生 label warning")

    def test_vague_link_text_warning(self):
        """不明确的链接文本应产生 warning"""
        html_str = '<a href="/page">点击这里</a>'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "不明确" in f.message]
        self.assertGreater(len(warnings), 0, "不明确链接文本应产生 warning")

    def test_role_img_without_aria_label_error(self):
        """role='img' 缺少 aria-label 应产生 error"""
        html_str = '<div role="img"></div>'
        parsed = make_parsed_content(html_str=html_str)
        detector = AccessibilityDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "role='img'" in f.message]
        self.assertGreater(len(errors), 0, "role='img' 缺 aria-label 应产生 error")


# ============================================================
# DesignSystemDetector 测试
# ============================================================

class TestDesignSystemDetector(unittest.TestCase):
    """设计系统检测器测试"""

    def test_no_css_variables_warning(self):
        """无 CSS 变量应产生 warning"""
        css_str = ".text { color: #333; font-size: 16px; }"
        parsed = make_parsed_content(css_str=css_str)
        detector = DesignSystemDetector()
        result = detector.detect(parsed)
        warnings = [f for f in result.findings if f.severity == "warning"
                     and "自定义属性" in f.message]
        self.assertGreater(len(warnings), 0, "无 CSS 变量应产生 warning")

    def test_has_css_variables_info(self):
        """有 CSS 变量应产生 info"""
        css_str = """
        :root {
            --color-primary: #3366cc;
            --spacing-md: 16px;
            --font-size-base: 16px;
        }
        """
        parsed = make_parsed_content(css_str=css_str)
        detector = DesignSystemDetector()
        result = detector.detect(parsed)
        infos = [f for f in result.findings if f.severity == "info"
                  and "自定义属性" in f.message]
        self.assertGreater(len(infos), 0, "有 CSS 变量应产生 info")

    def test_high_hardcoded_ratio_error(self):
        """高硬编码比例应产生 error"""
        css_str = "\n".join(
            f".c{i} {{ color: #{hex(i * 17)[2:]}; margin: {i}px; padding: {i}px; }}"
            for i in range(1, 10)
        )
        parsed = make_parsed_content(css_str=css_str)
        detector = DesignSystemDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "硬编码" in f.message]
        self.assertGreater(len(errors), 0, "高硬编码比例应产生 error")

    def test_too_many_inline_styles_error(self):
        """过多内联样式应产生 error"""
        from design_taste.parsers import HTMLDocumentParser, CSSParser
        html_parser = HTMLDocumentParser()
        # 生成多个内联样式
        for i in range(12):
            html_parser.feed(
                f'<div style="color: red; margin: {i}px;">text</div>'
            )
        css_parser = CSSParser("")
        parsed = {
            "html": html_parser,
            "css": css_parser,
            "inline_styles": html_parser.inline_styles,
            "framework": "html",
        }
        detector = DesignSystemDetector()
        result = detector.detect(parsed)
        errors = [f for f in result.findings if f.severity == "error"
                   and "内联样式" in f.message]
        self.assertGreater(len(errors), 0, "过多内联样式应产生 error")


# ============================================================
# 完整引擎分析流程测试
# ============================================================

class TestDesignTasteEngine(unittest.TestCase):
    """完整引擎分析流程测试"""

    def test_engine_init_all_detectors(self):
        """引擎初始化应包含所有 8 个检测维度"""
        engine = DesignTasteEngine()
        self.assertEqual(len(engine._all_detectors), 8)
        self.assertIn("color_contrast", engine._all_detectors)
        self.assertIn("typography", engine._all_detectors)
        self.assertIn("spacing", engine._all_detectors)
        self.assertIn("layout", engine._all_detectors)
        self.assertIn("responsive", engine._all_detectors)
        self.assertIn("accessibility", engine._all_detectors)
        self.assertIn("design_system", engine._all_detectors)
        self.assertIn("visual_weight", engine._all_detectors)

    def test_engine_init_partial_dimensions(self):
        """可以只启用部分检测维度"""
        engine = DesignTasteEngine(enabled_dimensions=["color_contrast", "typography"])
        self.assertEqual(len(engine._detectors), 2)
        self.assertIn("color_contrast", engine._detectors)
        self.assertIn("typography", engine._detectors)

    def test_analyze_content_returns_report(self):
        """analyze_content 应返回 OverallReport"""
        engine = DesignTasteEngine()
        report = engine.analyze_content("<html><body>Hello</body></html>")
        self.assertIsInstance(report, OverallReport)
        self.assertIsInstance(report.overall_score, float)
        self.assertGreaterEqual(report.overall_score, 0.0)
        self.assertLessEqual(report.overall_score, 100.0)

    def test_analyze_content_has_dimensions(self):
        """报告应包含所有维度结果"""
        engine = DesignTasteEngine()
        report = engine.analyze_content("<html><body>Hello</body></html>")
        self.assertEqual(len(report.dimensions), 8)
        for dim in report.dimensions:
            self.assertIsInstance(dim, DimensionResult)
            self.assertIsInstance(dim.score, float)
            self.assertIsInstance(dim.findings, list)

    def test_analyze_content_source(self):
        """直接分析内容时 source 应为 <content>"""
        engine = DesignTasteEngine()
        report = engine.analyze_content("hello")
        self.assertEqual(report.source, "<content>")

    def test_analyze_file_not_found(self):
        """分析不存在的文件应抛出 FileNotFoundError"""
        engine = DesignTasteEngine()
        with self.assertRaises(FileNotFoundError):
            engine.analyze_file("/nonexistent/path/file.html")

    def test_analyze_file_with_example(self):
        """分析示例文件应正常返回报告"""
        example_path = os.path.join(
            os.path.dirname(__file__), "..", "examples", "sample_good.html"
        )
        if not os.path.isfile(example_path):
            self.skipTest("示例文件不存在")
        engine = DesignTasteEngine()
        report = engine.analyze_file(example_path)
        self.assertIsInstance(report, OverallReport)
        self.assertGreater(report.overall_score, 0.0)

    def test_report_to_dict(self):
        """报告 to_dict 应返回正确结构"""
        engine = DesignTasteEngine()
        report = engine.analyze_content("<html><body>Test</body></html>")
        d = report.to_dict()
        self.assertIn("overall_score", d)
        self.assertIn("grade", d)
        self.assertIn("dimensions", d)
        self.assertIn("total_findings", d)
        self.assertIn("version", d)

    def test_report_to_json(self):
        """报告 to_json 应返回有效 JSON 字符串"""
        import json
        engine = DesignTasteEngine()
        report = engine.analyze_content("<html><body>Test</body></html>")
        json_str = report.to_json()
        parsed = json.loads(json_str)
        self.assertIn("overall_score", parsed)

    def test_report_to_text(self):
        """报告 to_text 应返回非空字符串"""
        engine = DesignTasteEngine()
        report = engine.analyze_content("<html><body>Test</body></html>")
        text = report.to_text()
        self.assertIsInstance(text, str)
        self.assertGreater(len(text), 0)
        self.assertIn("DesignTaste-Engine", text)

    def test_grade_calculation(self):
        """评分等级计算应正确"""
        report = OverallReport()
        report.overall_score = 95.0
        self.assertEqual(report._get_grade(), "A")
        report.overall_score = 85.0
        self.assertEqual(report._get_grade(), "B")
        report.overall_score = 75.0
        self.assertEqual(report._get_grade(), "C")
        report.overall_score = 65.0
        self.assertEqual(report._get_grade(), "D")
        report.overall_score = 45.0
        self.assertEqual(report._get_grade(), "F")

    def test_good_html_scores_higher_than_bad(self):
        """好的 HTML 评分应高于差的 HTML"""
        good_path = os.path.join(
            os.path.dirname(__file__), "..", "examples", "sample_good.html"
        )
        bad_path = os.path.join(
            os.path.dirname(__file__), "..", "examples", "sample_bad.html"
        )
        if not os.path.isfile(good_path) or not os.path.isfile(bad_path):
            self.skipTest("示例文件不存在")

        engine = DesignTasteEngine()
        good_report = engine.analyze_file(good_path)
        bad_report = engine.analyze_file(bad_path)
        self.assertGreater(
            good_report.overall_score,
            bad_report.overall_score,
            "好的 HTML 评分应高于差的 HTML",
        )

    def test_dimension_result_to_dict(self):
        """DimensionResult.to_dict 应返回正确结构"""
        dim = DimensionResult(
            name="test",
            score=85.5,
            summary="Test summary",
        )
        d = dim.to_dict()
        self.assertEqual(d["name"], "test")
        self.assertEqual(d["score"], 85.5)
        self.assertEqual(d["findings_count"], 0)

    def test_analyze_files_batch(self):
        """批量分析多个文件"""
        good_path = os.path.join(
            os.path.dirname(__file__), "..", "examples", "sample_good.html"
        )
        if not os.path.isfile(good_path):
            self.skipTest("示例文件不存在")
        engine = DesignTasteEngine()
        results = engine.analyze_files([good_path, "/nonexistent/file.html"])
        self.assertIn(good_path, results)
        self.assertNotIn("/nonexistent/file.html", results)

    def test_available_dimensions(self):
        """available_dimensions 应返回所有维度名称"""
        engine = DesignTasteEngine()
        self.assertEqual(len(engine.available_dimensions), 8)

    def test_enabled_dimensions(self):
        """enabled_dimensions 应反映启用的维度"""
        engine = DesignTasteEngine(enabled_dimensions=["typography"])
        self.assertEqual(engine.enabled_dimensions, ["typography"])


# ============================================================
# quick_analyze 快速入口测试
# ============================================================

class TestQuickAnalyze(unittest.TestCase):
    """quick_analyze 快速分析入口测试"""

    def test_quick_analyze_content(self):
        from design_taste.engine import quick_analyze
        report = quick_analyze("<html><body>Test</body></html>")
        self.assertIsInstance(report, OverallReport)


if __name__ == "__main__":
    unittest.main()
