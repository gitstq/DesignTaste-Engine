"""
DesignTaste-Engine Report Generators

Provides multiple report format generators:
- TextReporter: Formatted text report with ANSI colors
- JSONReporter: Machine-readable JSON report
- HTMLReporter: Self-contained HTML report with embedded CSS
- MarkdownReporter: Markdown format report

Each reporter generates a complete report including project summary,
overall score with grade, dimension scores, findings, and suggestions.
"""

import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional

from .engine import OverallReport, DimensionResult
from .utils import (
    score_to_grade,
    score_to_color,
    score_to_label,
    format_dimension_name,
    draw_box,
    draw_score_bar,
    severity_text,
    colorize,
    is_color_enabled,
    Colors,
    BOX,
)


class BaseReporter(ABC):
    """
    Abstract base class for report generators.

    All reporters share common data extraction and formatting logic.
    """

    def __init__(self, report: OverallReport, template: str = "standard"):
        """
        Initialize reporter.

        Args:
            report: The OverallReport to generate output for
            template: Report template level (minimal/standard/detailed)
        """
        self.report = report
        self.template = template
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @abstractmethod
    def generate(self) -> str:
        """Generate the report in the specific format."""
        pass

    def _get_template_detail(self) -> bool:
        """Check if detailed template is requested."""
        return self.template == "detailed"

    def _get_template_minimal(self) -> bool:
        """Check if minimal template is requested."""
        return self.template == "minimal"

    def _get_all_findings(self) -> list:
        """Collect all findings across all dimensions."""
        all_findings = []
        for dim in self.report.dimensions:
            for finding in dim.findings:
                all_findings.append({
                    "dimension": dim.name,
                    "finding": finding,
                })
        return all_findings

    def _get_findings_by_severity(self) -> dict:
        """Group findings by severity level."""
        grouped = {"error": [], "warning": [], "info": []}
        for dim in self.report.dimensions:
            for finding in dim.findings:
                grouped.setdefault(finding.severity, []).append({
                    "dimension": dim.name,
                    "finding": finding,
                })
        return grouped


class TextReporter(BaseReporter):
    """
    Formatted text report with ANSI colors and box-drawing characters.

    Produces a visually appealing terminal output with:
    - Box-drawn header with project info
    - Color-coded score bars for each dimension
    - Severity-grouped findings
    - Improvement suggestions
    """

    def generate(self) -> str:
        """Generate a formatted text report."""
        lines = []

        # Header
        lines.append(self._render_header())

        # Overall score section
        lines.append(self._render_overall_score())

        # Dimension scores
        lines.append(self._render_dimension_scores())

        # Findings (skip in minimal template)
        if not self._get_template_minimal():
            lines.append(self._render_findings())

        # Suggestions
        lines.append(self._render_suggestions())

        # Footer
        lines.append(self._render_footer())

        return "\n".join(lines)

    def _render_header(self) -> str:
        """Render the report header box."""
        header_lines = [
            f"Source: {self.report.source}",
            f"Engine: DesignTaste-Engine v{self.report.version}",
            f"Time:   {self.timestamp}",
        ]
        return draw_box(
            title="DesignTaste-Engine Analysis Report",
            lines=header_lines,
            width=64,
            color=Colors.CYAN,
        )

    def _render_overall_score(self) -> str:
        """Render the overall score with visual gauge."""
        grade = score_to_grade(self.report.overall_score)
        label = score_to_label(self.report.overall_score)
        grade_color = score_to_color(self.report.overall_score)

        lines = []
        lines.append("")  # Blank line

        # Score display
        score_str = f"Overall Score: {self.report.overall_score:.1f}/100"
        grade_str = f"Grade: {grade} ({label})"

        lines.append(colorize(f"  {score_str}", grade_color))
        lines.append(colorize(f"  {grade_str}", grade_color))

        # Visual gauge (large bar)
        gauge_width = 50
        filled = int(self.report.overall_score / 100 * gauge_width)
        empty = gauge_width - filled

        if self.report.overall_score >= 90:
            fill = "\u2588"
        elif self.report.overall_score >= 70:
            fill = "\u2593"
        elif self.report.overall_score >= 50:
            fill = "\u2592"
        else:
            fill = "\u2591"

        gauge = f"  {fill * filled}{' ' * empty}"
        lines.append(colorize(gauge, grade_color))

        # Statistics
        data = self.report.to_dict()
        stats = (
            f"  {colorize(str(data['total_errors']), Colors.BRIGHT_RED)} errors  "
            f"{colorize(str(data['total_warnings']), Colors.BRIGHT_YELLOW)} warnings  "
            f"{colorize(str(data['total_infos']), Colors.BRIGHT_CYAN)} infos  "
            f"{colorize(str(data['total_findings']), Colors.WHITE)} total"
        )
        lines.append(stats)

        return "\n".join(lines)

    def _render_dimension_scores(self) -> str:
        """Render individual dimension scores as horizontal bars."""
        lines = []
        lines.append("")  # Blank line

        # Section header
        lines.append(colorize(
            f"  {BOX['h'] * 3} Dimension Scores {BOX['h'] * 30}",
            Colors.BRIGHT_BLUE,
        ))

        for dim in self.report.dimensions:
            name = format_dimension_name(dim.name)
            bar = draw_score_bar(dim.score, width=20)
            grade = score_to_grade(dim.score)

            line = f"  {name:<20} {bar}  {grade}"
            lines.append(line)

        return "\n".join(lines)

    def _render_findings(self) -> str:
        """Render findings grouped by severity."""
        lines = []
        lines.append("")  # Blank line

        # Section header
        lines.append(colorize(
            f"  {BOX['h'] * 3} Findings {BOX['h'] * 37}",
            Colors.BRIGHT_BLUE,
        ))

        severity_order = ["error", "warning", "info"]
        has_findings = False

        for severity in severity_order:
            grouped = self._get_findings_by_severity()
            items = grouped.get(severity, [])

            if not items:
                continue

            has_findings = True
            lines.append("")  # Blank line

            # Severity sub-header
            lines.append(severity_text(severity, f" ({len(items)} found)"))

            for item in items:
                finding = item["finding"]
                dim_name = format_dimension_name(item["dimension"])

                # Location info
                location = ""
                if finding.line is not None:
                    location = f" (line {finding.line}"
                    if finding.column is not None:
                        location += f", col {finding.column}"
                    location += ")"

                # Finding message
                msg = f"    [{dim_name}] {finding.message}{location}"
                lines.append(msg)

                # Suggestion (only in detailed template)
                if self._get_template_detail() and finding.suggestion:
                    lines.append(
                        f"      {colorize('-> ' + finding.suggestion, Colors.DIM)}"
                    )

        if not has_findings:
            lines.append(colorize("  No findings. Great job!", Colors.BRIGHT_GREEN))

        return "\n".join(lines)

    def _render_suggestions(self) -> str:
        """Render improvement suggestions."""
        lines = []
        lines.append("")  # Blank line

        recommendations = self.report._generate_recommendations()

        if recommendations:
            lines.append(colorize(
                f"  {BOX['h'] * 3} Improvement Suggestions {BOX['h'] * 22}",
                Colors.BRIGHT_BLUE,
            ))

            for i, rec in enumerate(recommendations, 1):
                lines.append(f"  {i}. {rec}")
        else:
            lines.append(colorize(
                "  No improvement suggestions needed.",
                Colors.BRIGHT_GREEN,
            ))

        return "\n".join(lines)

    def _render_footer(self) -> str:
        """Render the report footer."""
        lines = []
        lines.append("")
        lines.append(colorize(
            f"  Generated by DesignTaste-Engine v{self.report.version}",
            Colors.DIM,
        ))
        lines.append(colorize(
            f"  {self.timestamp}",
            Colors.DIM,
        ))
        return "\n".join(lines)


class JSONReporter(BaseReporter):
    """
    JSON format report generator.

    Produces a structured, machine-readable JSON output
    with all analysis data.
    """

    def generate(self) -> str:
        """Generate a JSON format report."""
        data = self.report.to_dict()

        # Add metadata
        data["metadata"] = {
            "generated_at": self.timestamp,
            "template": self.template,
            "engine_version": self.report.version,
        }

        # Add dimension details if using detailed template
        if self._get_template_detail():
            for dim_data in data["dimensions"]:
                dim_obj = next(
                    (d for d in self.report.dimensions if d.name == dim_data["name"]),
                    None,
                )
                if dim_obj:
                    dim_data["score_label"] = score_to_label(dim_obj.score)
                    dim_data["grade"] = score_to_grade(dim_obj.score)

        return json.dumps(data, indent=2, ensure_ascii=False)


class HTMLReporter(BaseReporter):
    """
    Self-contained HTML report with embedded CSS.

    Produces a modern, beautiful HTML page with:
    - Gradient header
    - Animated score gauge
    - Color-coded dimension bars
    - Expandable findings sections
    - Responsive design
    """

    def generate(self) -> str:
        """Generate a self-contained HTML report."""
        data = self.report.to_dict()
        grade = data["grade"]
        score = data["overall_score"]

        # Build dimension rows
        dimension_rows = ""
        for dim in data["dimensions"]:
            dim_grade = score_to_grade(dim["score"])
            dim_label = score_to_label(dim["score"])
            bar_color = self._score_to_css_color(dim["score"])
            formatted_name = format_dimension_name(dim["name"])

            dimension_rows += f"""
            <div class="dimension-row">
                <div class="dimension-name">{formatted_name}</div>
                <div class="dimension-bar-container">
                    <div class="dimension-bar" style="width: {dim['score']}%; background: {bar_color};"></div>
                </div>
                <div class="dimension-score" style="color: {bar_color};">
                    {dim['score']:.1f}
                </div>
                <div class="dimension-grade">{dim_grade}</div>
            </div>"""

        # Build findings sections
        findings_html = ""
        if not self._get_template_minimal():
            severity_order = [
                ("error", "Errors", "#ef4444"),
                ("warning", "Warnings", "#f59e0b"),
                ("info", "Info", "#06b6d4"),
            ]

            for sev_key, sev_label, sev_color in severity_order:
                sev_findings = [
                    item for item in self._get_all_findings()
                    if item["finding"].severity == sev_key
                ]

                if sev_findings:
                    findings_html += f"""
                <div class="findings-section">
                    <h3 class="findings-header" style="border-left-color: {sev_color};">
                        <span class="severity-dot" style="background: {sev_color};"></span>
                        {sev_label} ({len(sev_findings)})
                    </h3>
                    <div class="findings-list">"""

                    for item in sev_findings:
                        f = item["finding"]
                        dim_name = format_dimension_name(item["dimension"])
                        location = ""
                        if f.line is not None:
                            location = f" (line {f.line}"
                            if f.column is not None:
                                location += f", col {f.column}"
                            location += ")"

                        suggestion_html = ""
                        if f.suggestion and self._get_template_detail():
                            suggestion_html = f"""
                            <div class="finding-suggestion">
                                <strong>Suggestion:</strong> {f.suggestion}
                            </div>"""

                        findings_html += f"""
                        <div class="finding-item severity-{f.severity}">
                            <div class="finding-header">
                                <span class="finding-dimension">[{dim_name}]</span>
                                <span class="finding-message">{f.message}{location}</span>
                            </div>{suggestion_html}
                        </div>"""

                    findings_html += """
                    </div>
                </div>"""

            if not findings_html:
                findings_html = """
                <div class="findings-section">
                    <div class="no-findings">
                        <span class="check-icon">&#10003;</span>
                        No findings detected. Excellent design quality!
                    </div>
                </div>"""

        # Build recommendations
        recommendations = data.get("recommendations", [])
        rec_html = ""
        if recommendations:
            rec_items = ""
            for rec in recommendations:
                rec_items += f'<li class="rec-item">{rec}</li>\n'
            rec_html = f"""
            <div class="recommendations">
                <h3>Improvement Suggestions</h3>
                <ul>{rec_items}</ul>
            </div>"""

        # Score gauge color
        gauge_color = self._score_to_css_color(score)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DesignTaste-Engine Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto,
                         'Helvetica Neue', Arial, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            line-height: 1.6;
            min-height: 100vh;
        }}

        .container {{
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
        }}

        /* Header */
        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding: 40px;
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border-radius: 16px;
            border: 1px solid #334155;
        }}

        .header h1 {{
            font-size: 28px;
            font-weight: 700;
            background: linear-gradient(135deg, #06b6d4, #8b5cf6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 8px;
        }}

        .header .subtitle {{
            color: #94a3b8;
            font-size: 14px;
        }}

        .header .meta {{
            margin-top: 16px;
            font-size: 12px;
            color: #64748b;
        }}

        /* Score Section */
        .score-section {{
            text-align: center;
            margin-bottom: 40px;
            padding: 30px;
            background: #1e293b;
            border-radius: 16px;
            border: 1px solid #334155;
        }}

        .score-circle {{
            width: 160px;
            height: 160px;
            border-radius: 50%;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px;
            background: conic-gradient({gauge_color} {score * 3.6}deg, #1e293b {score * 3.6}deg);
            position: relative;
        }}

        .score-circle::before {{
            content: '';
            position: absolute;
            width: 130px;
            height: 130px;
            border-radius: 50%;
            background: #1e293b;
        }}

        .score-value {{
            position: relative;
            z-index: 1;
            font-size: 42px;
            font-weight: 800;
            color: {gauge_color};
        }}

        .score-grade {{
            position: relative;
            z-index: 1;
            font-size: 16px;
            color: #94a3b8;
        }}

        .score-label {{
            font-size: 18px;
            color: #94a3b8;
        }}

        .stats-row {{
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-top: 20px;
        }}

        .stat {{
            text-align: center;
        }}

        .stat-value {{
            font-size: 24px;
            font-weight: 700;
        }}

        .stat-label {{
            font-size: 12px;
            color: #64748b;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .stat-error .stat-value {{ color: #ef4444; }}
        .stat-warning .stat-value {{ color: #f59e0b; }}
        .stat-info .stat-value {{ color: #06b6d4; }}

        /* Dimensions Section */
        .section {{
            margin-bottom: 30px;
            padding: 24px;
            background: #1e293b;
            border-radius: 16px;
            border: 1px solid #334155;
        }}

        .section h2 {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 20px;
            color: #e2e8f0;
            padding-bottom: 12px;
            border-bottom: 1px solid #334155;
        }}

        .dimension-row {{
            display: grid;
            grid-template-columns: 160px 1fr 60px 40px;
            align-items: center;
            gap: 12px;
            padding: 10px 0;
            border-bottom: 1px solid #1e293b;
        }}

        .dimension-row:last-child {{
            border-bottom: none;
        }}

        .dimension-name {{
            font-size: 14px;
            color: #cbd5e1;
        }}

        .dimension-bar-container {{
            height: 8px;
            background: #0f172a;
            border-radius: 4px;
            overflow: hidden;
        }}

        .dimension-bar {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.8s ease;
        }}

        .dimension-score {{
            font-size: 14px;
            font-weight: 600;
            text-align: right;
        }}

        .dimension-grade {{
            font-size: 14px;
            font-weight: 700;
            text-align: center;
            color: #94a3b8;
        }}

        /* Findings Section */
        .findings-section {{
            margin-bottom: 20px;
        }}

        .findings-header {{
            font-size: 15px;
            font-weight: 600;
            padding: 10px 16px;
            border-left: 3px solid;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .severity-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }}

        .findings-list {{
            padding-left: 16px;
        }}

        .finding-item {{
            padding: 10px 14px;
            margin-bottom: 6px;
            border-radius: 8px;
            background: #0f172a;
            font-size: 13px;
        }}

        .finding-item.severity-error {{ border-left: 3px solid #ef4444; }}
        .finding-item.severity-warning {{ border-left: 3px solid #f59e0b; }}
        .finding-item.severity-info {{ border-left: 3px solid #06b6d4; }}

        .finding-header {{
            display: flex;
            gap: 8px;
            align-items: flex-start;
        }}

        .finding-dimension {{
            color: #64748b;
            white-space: nowrap;
            font-size: 12px;
        }}

        .finding-message {{
            color: #cbd5e1;
        }}

        .finding-suggestion {{
            margin-top: 6px;
            padding-left: 16px;
            color: #94a3b8;
            font-size: 12px;
        }}

        .finding-suggestion strong {{
            color: #06b6d4;
        }}

        .no-findings {{
            text-align: center;
            padding: 30px;
            color: #22c55e;
            font-size: 16px;
        }}

        .check-icon {{
            font-size: 24px;
            display: block;
            margin-bottom: 8px;
        }}

        /* Recommendations */
        .recommendations {{
            margin-top: 20px;
        }}

        .recommendations h3 {{
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 12px;
            color: #e2e8f0;
        }}

        .recommendations ul {{
            list-style: none;
            padding: 0;
        }}

        .rec-item {{
            padding: 10px 14px;
            margin-bottom: 6px;
            border-radius: 8px;
            background: #0f172a;
            font-size: 13px;
            color: #cbd5e1;
            border-left: 3px solid #8b5cf6;
        }}

        /* Footer */
        .footer {{
            text-align: center;
            padding: 20px;
            color: #475569;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1>DesignTaste-Engine</h1>
            <p class="subtitle">AI-Driven Design Taste Detection & Optimization</p>
            <div class="meta">
                Source: {self.report.source} | Version: {self.report.version} | {self.timestamp}
            </div>
        </div>

        <!-- Score Section -->
        <div class="score-section">
            <div class="score-circle">
                <div class="score-value">{score:.0f}</div>
                <div class="score-grade">Grade {grade}</div>
            </div>
            <div class="score-label">{score_to_label(score)}</div>
            <div class="stats-row">
                <div class="stat stat-error">
                    <div class="stat-value">{data['total_errors']}</div>
                    <div class="stat-label">Errors</div>
                </div>
                <div class="stat stat-warning">
                    <div class="stat-value">{data['total_warnings']}</div>
                    <div class="stat-label">Warnings</div>
                </div>
                <div class="stat stat-info">
                    <div class="stat-value">{data['total_infos']}</div>
                    <div class="stat-label">Info</div>
                </div>
            </div>
        </div>

        <!-- Dimensions -->
        <div class="section">
            <h2>Dimension Scores</h2>
            {dimension_rows}
        </div>

        <!-- Findings -->
        <div class="section">
            <h2>Findings</h2>
            {findings_html}
        </div>

        <!-- Recommendations -->
        {rec_html}

        <!-- Footer -->
        <div class="footer">
            Generated by DesignTaste-Engine v{self.report.version} | {self.timestamp}
        </div>
    </div>
</body>
</html>"""
        return html

    @staticmethod
    def _score_to_css_color(score: float) -> str:
        """Convert score to CSS color string."""
        if score >= 90:
            return "#22c55e"
        elif score >= 80:
            return "#4ade80"
        elif score >= 70:
            return "#06b6d4"
        elif score >= 60:
            return "#f59e0b"
        elif score >= 40:
            return "#f97316"
        else:
            return "#ef4444"


class MarkdownReporter(BaseReporter):
    """
    Markdown format report generator.

    Produces a well-structured Markdown document with:
    - Headers and sections
    - Score tables
    - Checkbox-style findings
    - Numbered suggestions
    """

    def generate(self) -> str:
        """Generate a Markdown format report."""
        lines = []

        # Header
        lines.append("# DesignTaste-Engine Analysis Report")
        lines.append("")
        lines.append(f"**Source:** {self.report.source}")
        lines.append(f"**Version:** {self.report.version}")
        lines.append(f"**Date:** {self.timestamp}")
        lines.append("")

        # Overall Score
        grade = score_to_grade(self.report.overall_score)
        label = score_to_label(self.report.overall_score)
        lines.append("## Overall Score")
        lines.append("")
        lines.append(f"| Metric | Value |")
        lines.append(f"|--------|-------|")
        lines.append(f"| **Score** | **{self.report.overall_score:.1f}/100** |")
        lines.append(f"| **Grade** | **{grade}** |")
        lines.append(f"| **Rating** | {label} |")

        data = self.report.to_dict()
        lines.append(f"| Errors | {data['total_errors']} |")
        lines.append(f"| Warnings | {data['total_warnings']} |")
        lines.append(f"| Info | {data['total_infos']} |")
        lines.append(f"| Total Findings | {data['total_findings']} |")
        lines.append("")

        # Dimension Scores
        lines.append("## Dimension Scores")
        lines.append("")
        lines.append("| Dimension | Score | Grade | Status |")
        lines.append("|-----------|-------|-------|--------|")

        for dim in self.report.dimensions:
            name = format_dimension_name(dim.name)
            grade = score_to_grade(dim.score)
            label = score_to_label(dim.score)
            bar = self._md_score_bar(dim.score)
            lines.append(f"| {name} | {dim.score:.1f}/100 {bar} | {grade} | {label} |")

        lines.append("")

        # Findings (skip in minimal)
        if not self._get_template_minimal():
            lines.append("## Findings")
            lines.append("")

            severity_order = [
                ("error", "Errors", "\U0001f534"),
                ("warning", "Warnings", "\U0001f7e1"),
                ("info", "Info", "\U0001f7e2"),
            ]

            has_findings = False
            for sev_key, sev_label, sev_icon in severity_order:
                items = [
                    item for item in self._get_all_findings()
                    if item["finding"].severity == sev_key
                ]

                if not items:
                    continue

                has_findings = True
                lines.append(f"### {sev_icon} {sev_label} ({len(items)})")
                lines.append("")

                for item in items:
                    f = item["finding"]
                    dim_name = format_dimension_name(item["dimension"])
                    location = ""
                    if f.line is not None:
                        location = f" (line {f.line}"
                        if f.column is not None:
                            location += f", col {f.column}"
                        location += ")"

                    lines.append(f"- **[{dim_name}]** {f.message}{location}")

                    if self._get_template_detail() and f.suggestion:
                        lines.append(f"  - > {f.suggestion}")

                lines.append("")

            if not has_findings:
                lines.append("> No findings detected. Excellent design quality!")
                lines.append("")

        # Recommendations
        recommendations = data.get("recommendations", [])
        if recommendations:
            lines.append("## Improvement Suggestions")
            lines.append("")

            for i, rec in enumerate(recommendations, 1):
                lines.append(f"{i}. {rec}")

            lines.append("")

        # Footer
        lines.append("---")
        lines.append("")
        lines.append(
            f"*Generated by DesignTaste-Engine v{self.report.version} "
            f"on {self.timestamp}*"
        )

        return "\n".join(lines)

    @staticmethod
    def _md_score_bar(score: float) -> str:
        """
        Generate a text-based score bar for Markdown.

        Uses block characters to create a visual indicator.

        Args:
            score: Score value (0-100)

        Returns:
            Markdown-compatible score bar string
        """
        filled = int(score / 100 * 10)
        empty = 10 - filled

        if score >= 70:
            bar = "\u2588" * filled + "\u2591" * empty
        elif score >= 40:
            bar = "\u2593" * filled + "\u2591" * empty
        else:
            bar = "\u2591" * 10

        return f"`{bar}`"


def get_reporter(
    format_name: str,
    report: OverallReport,
    template: str = "standard",
) -> BaseReporter:
    """
    Factory function to get the appropriate reporter instance.

    Args:
        format_name: Output format (text/json/html/markdown)
        report: The OverallReport to generate output for
        template: Report template level (minimal/standard/detailed)

    Returns:
        Reporter instance

    Raises:
        ValueError: If the format name is not recognized
    """
    reporters = {
        "text": TextReporter,
        "json": JSONReporter,
        "html": HTMLReporter,
        "markdown": MarkdownReporter,
        "md": MarkdownReporter,
    }

    reporter_cls = reporters.get(format_name.lower())
    if reporter_cls is None:
        available = ", ".join(sorted(reporters.keys()))
        raise ValueError(
            f"Unknown format: {format_name}. Available: {available}"
        )

    return reporter_cls(report=report, template=template)
