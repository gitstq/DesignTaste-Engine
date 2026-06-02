"""
颜色对比度检测器

检测文本与背景颜色之间的对比度是否符合 WCAG AA/AAA 标准。
支持以下颜色格式：
- 十六进制: #fff, #ffffff
- RGB: rgb(255, 255, 255)
- 颜色名称: red, blue, white 等
"""

import re
from typing import Dict, List, Optional, Tuple

from . import BaseDetector, Finding


# CSS 颜色名称到 RGB 值的映射（常用颜色）
COLOR_NAMES: Dict[str, Tuple[int, int, int]] = {
    "aliceblue": (240, 248, 255),
    "antiquewhite": (250, 235, 215),
    "aqua": (0, 255, 255),
    "aquamarine": (127, 255, 212),
    "azure": (240, 255, 255),
    "beige": (245, 245, 220),
    "bisque": (255, 228, 196),
    "black": (0, 0, 0),
    "blanchedalmond": (255, 235, 205),
    "blue": (0, 0, 255),
    "blueviolet": (138, 43, 226),
    "brown": (165, 42, 42),
    "burlywood": (222, 184, 135),
    "cadetblue": (95, 158, 160),
    "chartreuse": (127, 255, 0),
    "chocolate": (210, 105, 30),
    "coral": (255, 127, 80),
    "cornflowerblue": (100, 149, 237),
    "cornsilk": (255, 248, 220),
    "crimson": (220, 20, 60),
    "cyan": (0, 255, 255),
    "darkblue": (0, 0, 139),
    "darkcyan": (0, 139, 139),
    "darkgoldenrod": (184, 134, 11),
    "darkgray": (169, 169, 169),
    "darkgreen": (0, 100, 0),
    "darkgrey": (169, 169, 169),
    "darkkhaki": (189, 183, 107),
    "darkmagenta": (139, 0, 139),
    "darkolivegreen": (85, 107, 47),
    "darkorange": (255, 140, 0),
    "darkorchid": (153, 50, 204),
    "darkred": (139, 0, 0),
    "darksalmon": (233, 150, 122),
    "darkseagreen": (143, 188, 143),
    "darkslateblue": (72, 61, 139),
    "darkslategray": (47, 79, 79),
    "darkslategrey": (47, 79, 79),
    "darkturquoise": (0, 206, 209),
    "darkviolet": (148, 0, 211),
    "deeppink": (255, 20, 147),
    "deepskyblue": (0, 191, 255),
    "dimgray": (105, 105, 105),
    "dimgrey": (105, 105, 105),
    "dodgerblue": (30, 144, 255),
    "firebrick": (178, 34, 34),
    "floralwhite": (255, 250, 240),
    "forestgreen": (34, 139, 34),
    "fuchsia": (255, 0, 255),
    "gainsboro": (220, 220, 220),
    "ghostwhite": (248, 248, 255),
    "gold": (255, 215, 0),
    "goldenrod": (218, 165, 32),
    "gray": (128, 128, 128),
    "green": (0, 128, 0),
    "greenyellow": (173, 255, 47),
    "grey": (128, 128, 128),
    "honeydew": (240, 255, 240),
    "hotpink": (255, 105, 180),
    "indianred": (205, 92, 92),
    "indigo": (75, 0, 130),
    "ivory": (255, 255, 240),
    "khaki": (240, 230, 140),
    "lavender": (230, 230, 250),
    "lavenderblush": (255, 240, 245),
    "lawngreen": (124, 252, 0),
    "lemonchiffon": (255, 250, 205),
    "lightblue": (173, 216, 230),
    "lightcoral": (240, 128, 128),
    "lightcyan": (224, 255, 255),
    "lightgoldenrodyellow": (250, 250, 210),
    "lightgray": (211, 211, 211),
    "lightgreen": (144, 238, 144),
    "lightgrey": (211, 211, 211),
    "lightpink": (255, 182, 193),
    "lightsalmon": (255, 160, 122),
    "lightseagreen": (32, 178, 170),
    "lightskyblue": (135, 206, 250),
    "lightslategray": (119, 136, 153),
    "lightslategrey": (119, 136, 153),
    "lightsteelblue": (176, 196, 222),
    "lightyellow": (255, 255, 224),
    "lime": (0, 255, 0),
    "limegreen": (50, 205, 50),
    "linen": (250, 240, 230),
    "magenta": (255, 0, 255),
    "maroon": (128, 0, 0),
    "mediumaquamarine": (102, 205, 170),
    "mediumblue": (0, 0, 205),
    "mediumorchid": (186, 85, 211),
    "mediumpurple": (147, 112, 219),
    "mediumseagreen": (60, 179, 113),
    "mediumslateblue": (123, 104, 238),
    "mediumspringgreen": (0, 250, 154),
    "mediumturquoise": (72, 209, 204),
    "mediumvioletred": (199, 21, 133),
    "midnightblue": (25, 25, 112),
    "mintcream": (245, 255, 250),
    "mistyrose": (255, 228, 225),
    "moccasin": (255, 228, 181),
    "navajowhite": (255, 222, 173),
    "navy": (0, 0, 128),
    "oldlace": (253, 245, 230),
    "olive": (128, 128, 0),
    "olivedrab": (107, 142, 35),
    "orange": (255, 165, 0),
    "orangered": (255, 69, 0),
    "orchid": (218, 112, 214),
    "palegoldenrod": (218, 185, 107),
    "palegreen": (152, 251, 152),
    "paleturquoise": (175, 238, 238),
    "palevioletred": (219, 112, 147),
    "papayawhip": (255, 239, 213),
    "peachpuff": (255, 218, 185),
    "peru": (205, 133, 63),
    "pink": (255, 192, 203),
    "plum": (221, 160, 221),
    "powderblue": (176, 224, 230),
    "purple": (128, 0, 128),
    "rebeccapurple": (102, 51, 153),
    "red": (255, 0, 0),
    "rosybrown": (188, 143, 143),
    "royalblue": (65, 105, 225),
    "saddlebrown": (139, 69, 19),
    "salmon": (250, 128, 114),
    "sandybrown": (244, 164, 96),
    "seagreen": (46, 139, 87),
    "seashell": (255, 245, 238),
    "sienna": (160, 82, 45),
    "silver": (192, 192, 192),
    "skyblue": (135, 206, 235),
    "slateblue": (106, 90, 205),
    "slategray": (112, 128, 144),
    "slategrey": (112, 128, 144),
    "snow": (255, 250, 250),
    "springgreen": (0, 255, 127),
    "steelblue": (70, 130, 180),
    "tan": (210, 180, 140),
    "teal": (0, 128, 128),
    "thistle": (216, 191, 216),
    "tomato": (255, 99, 71),
    "turquoise": (64, 224, 208),
    "violet": (238, 130, 238),
    "wheat": (245, 222, 179),
    "white": (255, 255, 255),
    "whitesmoke": (245, 245, 245),
    "yellow": (255, 255, 0),
    "yellowgreen": (154, 205, 50),
}

# WCAG 对比度标准
WCAG_AA_NORMAL = 4.5      # AA 级普通文本最低对比度
WCAG_AA_LARGE = 3.0        # AA 级大文本最低对比度
WCAG_AAA_NORMAL = 7.0      # AAA 级普通文本最低对比度
WCAG_AAA_LARGE = 4.5       # AAA 级大文本最低对比度


def parse_color(color_str: str) -> Optional[Tuple[int, int, int]]:
    """
    解析颜色字符串为 RGB 元组

    支持格式：
    - #fff, #ffffff (十六进制)
    - rgb(255, 255, 255)
    - 颜色名称 (red, blue 等)

    Args:
        color_str: 颜色字符串

    Returns:
        (R, G, B) 元组，解析失败返回 None
    """
    if not color_str:
        return None

    color_str = color_str.strip().lower()

    # 移除透明度信息
    if color_str.startswith("rgba("):
        color_str = color_str.replace("rgba(", "rgb(")
        # 移除最后一个参数（alpha）
        last_comma = color_str.rfind(",")
        if last_comma != -1:
            color_str = color_str[:last_comma] + ")"

    # 十六进制格式
    if color_str.startswith("#"):
        hex_str = color_str[1:]
        if len(hex_str) == 3:
            # 简写格式: #fff -> #ffffff
            hex_str = "".join(c * 2 for c in hex_str)
        if len(hex_str) == 6:
            try:
                r = int(hex_str[0:2], 16)
                g = int(hex_str[2:4], 16)
                b = int(hex_str[4:6], 16)
                return (r, g, b)
            except ValueError:
                return None

    # RGB 格式
    rgb_match = re.match(r'rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', color_str)
    if rgb_match:
        try:
            r = int(rgb_match.group(1))
            g = int(rgb_match.group(2))
            b = int(rgb_match.group(3))
            return (r, g, b)
        except ValueError:
            return None

    # 颜色名称
    if color_str in COLOR_NAMES:
        return COLOR_NAMES[color_str]

    return None


def relative_luminance(rgb: Tuple[int, int, int]) -> float:
    """
    计算 WCAG 相对亮度

    Args:
        rgb: (R, G, B) 元组，值范围 0-255

    Returns:
        相对亮度值
    """
    r, g, b = rgb

    # 将 sRGB 值转换为线性值
    def linearize(c: float) -> float:
        c = c / 255.0
        if c <= 0.03928:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    r_lin = linearize(r)
    g_lin = linearize(g)
    b_lin = linearize(b)

    return 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin


def contrast_ratio(color1: Tuple[int, int, int], color2: Tuple[int, int, int]) -> float:
    """
    计算两个颜色之间的对比度

    Args:
        color1: 第一个颜色的 RGB 元组
        color2: 第二个颜色的 RGB 元组

    Returns:
        对比度比值 (1:1 到 21:1)
    """
    l1 = relative_luminance(color1)
    l2 = relative_luminance(color2)

    lighter = max(l1, l2)
    darker = min(l1, l2)

    return (lighter + 0.05) / (darker + 0.05)


class ColorContrastDetector(BaseDetector):
    """
    颜色对比度检测器

    检测 CSS 中定义的文本颜色与背景颜色之间的对比度，
    判断是否符合 WCAG AA/AAA 无障碍标准。
    """

    name = "color_contrast"
    description = "检测颜色对比度是否符合 WCAG AA/AAA 标准"

    def _collect_findings(self, parsed_content: dict) -> List[Finding]:
        """收集颜色对比度相关的发现"""
        findings = []

        css = parsed_content.get("css")
        if not css:
            return findings

        # 从 CSS 规则中提取颜色对
        color_pairs = self._extract_color_pairs(css)
        for pair in color_pairs:
            fg_rgb = parse_color(pair["foreground"])
            bg_rgb = parse_color(pair["background"])

            if fg_rgb and bg_rgb:
                ratio = contrast_ratio(fg_rgb, bg_rgb)
                self._check_contrast(findings, ratio, pair)

        # 检查内联样式中的颜色
        inline_styles = parsed_content.get("inline_styles", [])
        for style_info in inline_styles:
            styles = style_info.get("styles", {})
            fg = styles.get("color", "")
            bg = styles.get("background-color", "") or styles.get("background", "")
            if fg and bg:
                fg_rgb = parse_color(fg)
                bg_rgb = parse_color(bg)
                if fg_rgb and bg_rgb:
                    ratio = contrast_ratio(fg_rgb, bg_rgb)
                    self._check_contrast(
                        findings, ratio,
                        {
                            "selector": style_info.get("tag", "inline"),
                            "foreground": fg,
                            "background": bg,
                            "line": style_info.get("line"),
                        },
                    )

        return findings

    def _extract_color_pairs(self, css) -> List[Dict]:
        """
        从 CSS 规则中提取前景色和背景色对

        将同一选择器中定义的 color 和 background-color 配对。
        """
        pairs = []

        for rule in css.rules:
            declarations = rule.get("declarations", {})
            fg = declarations.get("color", "")
            bg = declarations.get("background-color", "") or declarations.get("background", "")

            if fg and bg:
                pairs.append({
                    "selector": rule["selector"],
                    "foreground": fg,
                    "background": bg,
                })

        return pairs

    def _check_contrast(self, findings: List[Finding], ratio: float, pair: Dict):
        """
        检查对比度是否符合标准

        Args:
            findings: 发现列表
            ratio: 对比度值
            pair: 颜色对信息
        """
        selector = pair.get("selector", "unknown")
        fg = pair.get("foreground", "")
        bg = pair.get("background", "")
        line = pair.get("line")

        if ratio < WCAG_AA_NORMAL:
            severity = "error"
            message = (
                f"对比度不足: {ratio:.2f}:1 (需要至少 {WCAG_AA_NORMAL}:1)"
            )
            suggestion = (
                f"选择器 '{selector}' 的前景色 ({fg}) 与背景色 ({bg}) "
                f"对比度为 {ratio:.2f}:1，不满足 WCAG AA 标准。"
                f"建议调整颜色使对比度至少达到 4.5:1。"
            )
        elif ratio < WCAG_AAA_NORMAL:
            severity = "warning"
            message = (
                f"对比度未达到 AAA 级: {ratio:.2f}:1 (AAA 需要 {WCAG_AAA_NORMAL}:1)"
            )
            suggestion = (
                f"选择器 '{selector}' 的对比度为 {ratio:.2f}:1，"
                f"满足 AA 标准但未达到 AAA 标准。建议提升至 7:1。"
            )
        else:
            severity = "info"
            message = f"对比度良好: {ratio:.2f}:1"
            suggestion = None

        findings.append(Finding(
            severity=severity,
            category="color_contrast",
            message=message,
            line=line,
            suggestion=suggestion,
        ))
