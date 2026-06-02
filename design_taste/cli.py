"""
DesignTaste-Engine CLI Entry Point

Full-featured command-line interface using argparse with:
- analyze: Analyze file(s) or directory
- report: Generate comprehensive report
- watch: Watch mode for live files
- list: List available detection dimensions
- version: Show version info

Features colored terminal output, progress indicators,
box-drawing characters, and ASCII art banner.
Uses ONLY Python standard library.
"""

import argparse
import os
import sys
import time

from . import __version__, DETECTION_DIMENSIONS
from .engine import DesignTasteEngine, OverallReport
from .reporters import get_reporter
from .utils import (
    print_banner,
    enable_color,
    colorize,
    draw_box,
    draw_progress_bar,
    format_dimension_name,
    severity_text,
    Colors,
    BOX,
    SUPPORTED_EXTENSIONS,
    find_files_by_extension,
    ProgressBar,
)


def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure the argument parser for the CLI.

    Returns:
        Configured ArgumentParser instance
    """
    parser = argparse.ArgumentParser(
        prog="design-taste",
        description=(
            "DesignTaste-Engine - AI-driven code design taste "
            "detection and optimization engine. Zero external dependencies."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  design-taste analyze -p index.html\n"
            "  design-taste analyze -p ./src --format json\n"
            "  design-taste report -p ./components --format html -o report.html\n"
            "  design-taste watch -p ./src --interval 3\n"
            "  design-taste list\n"
            "  design-taste version\n"
        ),
    )

    # Global options
    parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        help="Disable colored terminal output",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        title="Commands",
        description="Available commands",
    )

    # ---- analyze command ----
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze file(s) or directory for design taste",
        description="Analyze one or more files for design taste issues.",
    )
    analyze_parser.add_argument(
        "--path", "-p",
        type=str,
        required=True,
        help="File or directory path to analyze",
    )
    analyze_parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["text", "json", "html", "markdown"],
        default="text",
        help="Output format (default: text)",
    )
    analyze_parser.add_argument(
        "--dimensions", "-d",
        type=str,
        default=None,
        help=(
            "Select specific dimensions (comma-separated). "
            f"Available: {', '.join(DETECTION_DIMENSIONS)}"
        ),
    )
    analyze_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (optional)",
    )
    analyze_parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Enable verbose output",
    )
    analyze_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        dest="no_color_analyze",
        help="Disable colored output",
    )

    # ---- report command ----
    report_parser = subparsers.add_parser(
        "report",
        help="Generate a comprehensive design taste report",
        description="Generate a detailed report with scores, findings, and suggestions.",
    )
    report_parser.add_argument(
        "--path", "-p",
        type=str,
        required=True,
        help="File or directory path to analyze",
    )
    report_parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["text", "json", "html", "markdown"],
        default="text",
        help="Output format (default: text)",
    )
    report_parser.add_argument(
        "--dimensions", "-d",
        type=str,
        default=None,
        help="Select specific dimensions (comma-separated)",
    )
    report_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (optional)",
    )
    report_parser.add_argument(
        "--template", "-t",
        type=str,
        choices=["minimal", "standard", "detailed"],
        default="standard",
        help="Report template (default: standard)",
    )
    report_parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Enable verbose output",
    )
    report_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        dest="no_color_report",
        help="Disable colored output",
    )

    # ---- watch command ----
    watch_parser = subparsers.add_parser(
        "watch",
        help="Watch mode for live file analysis",
        description="Continuously monitor files for changes and re-analyze.",
    )
    watch_parser.add_argument(
        "--path", "-p",
        type=str,
        required=True,
        help="Directory to watch",
    )
    watch_parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Check interval in seconds (default: 5)",
    )
    watch_parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["text", "json"],
        default="text",
        help="Output format for watch results (default: text)",
    )
    watch_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        dest="no_color_watch",
        help="Disable colored output",
    )

    # ---- list command ----
    list_parser = subparsers.add_parser(
        "list",
        help="List available detection dimensions",
        description="Show all available analysis dimensions with descriptions.",
    )
    list_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        dest="no_color_list",
        help="Disable colored output",
    )

    # ---- version command ----
    version_parser = subparsers.add_parser(
        "version",
        help="Show version information",
        description="Display DesignTaste-Engine version and system info.",
    )
    version_parser.add_argument(
        "--no-color",
        action="store_true",
        default=False,
        dest="no_color_version",
        help="Disable colored output",
    )

    return parser


def parse_dimensions(dim_str: str) -> list:
    """
    Parse a comma-separated dimension string into a list.

    Args:
        dim_str: Comma-separated dimension names

    Returns:
        List of dimension names

    Raises:
        ValueError: If any dimension name is invalid
    """
    dims = [d.strip().lower() for d in dim_str.split(",") if d.strip()]

    invalid = [d for d in dims if d not in DETECTION_DIMENSIONS]
    if invalid:
        raise ValueError(
            f"Invalid dimension(s): {', '.join(invalid)}. "
            f"Available: {', '.join(DETECTION_DIMENSIONS)}"
        )

    return dims


def cmd_analyze(args) -> int:
    """
    Execute the analyze command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for error)
    """
    path = args.path
    output_format = args.format
    dimensions = args.dimensions
    output_path = args.output
    verbose = args.verbose

    # Parse dimensions if specified
    enabled_dims = None
    if dimensions:
        try:
            enabled_dims = parse_dimensions(dimensions)
        except ValueError as e:
            print(colorize(f"Error: {e}", Colors.BRIGHT_RED), file=sys.stderr)
            return 1

    # Determine if path is a file or directory
    if os.path.isdir(path):
        files = find_files_by_extension(path)
        if not files:
            print(
                colorize(
                    f"No supported files found in: {path}",
                    Colors.BRIGHT_YELLOW,
                ),
                file=sys.stderr,
            )
            print(
                colorize(
                    f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
                    Colors.DIM,
                ),
                file=sys.stderr,
            )
            return 1

        if verbose:
            print(colorize(
                f"Found {len(files)} file(s) to analyze...",
                Colors.CYAN,
            ))

        # Analyze all files
        engine = DesignTasteEngine(enabled_dimensions=enabled_dims)
        results = {}

        progress = ProgressBar(total=len(files), label="Analyzing")
        for i, file_path in enumerate(files):
            try:
                results[file_path] = engine.analyze_file(file_path)
            except Exception as e:
                if verbose:
                    print(
                        colorize(f"  Error analyzing {file_path}: {e}", Colors.BRIGHT_RED),
                        file=sys.stderr,
                    )
            progress.update(i + 1)
        progress.finish()

        # Aggregate results into a single report for output
        if results:
            # Use the first result as base, then merge
            first_report = list(results.values())[0]
            if len(results) == 1:
                report = first_report
            else:
                # Create an aggregated report
                total_score = 0.0
                total_findings = 0
                dim_results = {}

                for r in results.values():
                    total_score += r.overall_score
                    total_findings += r.total_findings
                    for dim in r.dimensions:
                        if dim.name not in dim_results:
                            dim_results[dim.name] = {
                                "score": 0.0,
                                "findings": [],
                                "count": 0,
                            }
                        dim_results[dim.name]["score"] += dim.score
                        dim_results[dim.name]["findings"].extend(dim.findings)
                        dim_results[dim.name]["count"] += 1

                # Average scores
                n = len(results)
                avg_dims = []
                for name, data in dim_results.items():
                    avg_score = data["score"] / data["count"] if data["count"] else 100.0
                    from .engine import DimensionResult
                    avg_dims.append(DimensionResult(
                        name=name,
                        score=avg_score,
                        findings=data["findings"],
                        summary=f"Avg across {data['count']} file(s)",
                    ))

                report = OverallReport(
                    overall_score=total_score / n if n else 100.0,
                    dimensions=avg_dims,
                    total_findings=total_findings,
                    source=f"{path} ({n} files)",
                )
        else:
            print(colorize("No results to display.", Colors.BRIGHT_YELLOW))
            return 0

    elif os.path.isfile(path):
        if verbose:
            print(colorize(f"Analyzing: {path}", Colors.CYAN))

        engine = DesignTasteEngine(enabled_dimensions=enabled_dims)
        try:
            report = engine.analyze_file(path)
        except Exception as e:
            print(
                colorize(f"Error analyzing file: {e}", Colors.BRIGHT_RED),
                file=sys.stderr,
            )
            return 1
    else:
        print(
            colorize(f"Error: Path not found: {path}", Colors.BRIGHT_RED),
            file=sys.stderr,
        )
        return 1

    # Generate report
    reporter = get_reporter(output_format, report)
    output = reporter.generate()

    # Write to file or stdout
    if output_path:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(output)
            print(colorize(
                f"Report written to: {output_path}",
                Colors.BRIGHT_GREEN,
            ))
        except IOError as e:
            print(
                colorize(f"Error writing output: {e}", Colors.BRIGHT_RED),
                file=sys.stderr,
            )
            return 1
    else:
        print(output)

    return 0


def cmd_report(args) -> int:
    """
    Execute the report command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for error)
    """
    # The report command is essentially analyze with template support
    # Reuse analyze logic
    path = args.path
    output_format = args.format
    dimensions = args.dimensions
    output_path = args.output
    template = args.template
    verbose = args.verbose

    # Parse dimensions if specified
    enabled_dims = None
    if dimensions:
        try:
            enabled_dims = parse_dimensions(dimensions)
        except ValueError as e:
            print(colorize(f"Error: {e}", Colors.BRIGHT_RED), file=sys.stderr)
            return 1

    # Determine if path is a file or directory
    if os.path.isdir(path):
        files = find_files_by_extension(path)
        if not files:
            print(
                colorize(
                    f"No supported files found in: {path}",
                    Colors.BRIGHT_YELLOW,
                ),
                file=sys.stderr,
            )
            return 1

        if verbose:
            print(colorize(
                f"Found {len(files)} file(s) for report generation...",
                Colors.CYAN,
            ))

        engine = DesignTasteEngine(enabled_dimensions=enabled_dims)
        results = {}

        progress = ProgressBar(total=len(files), label="Scanning")
        for i, file_path in enumerate(files):
            try:
                results[file_path] = engine.analyze_file(file_path)
            except Exception as e:
                if verbose:
                    print(
                        colorize(f"  Error: {e}", Colors.BRIGHT_RED),
                        file=sys.stderr,
                    )
            progress.update(i + 1)
        progress.finish()

        if not results:
            print(colorize("No results to report.", Colors.BRIGHT_YELLOW))
            return 0

        # Aggregate
        total_score = 0.0
        total_findings = 0
        dim_results = {}

        for r in results.values():
            total_score += r.overall_score
            total_findings += r.total_findings
            for dim in r.dimensions:
                if dim.name not in dim_results:
                    dim_results[dim.name] = {
                        "score": 0.0,
                        "findings": [],
                        "count": 0,
                    }
                dim_results[dim.name]["score"] += dim.score
                dim_results[dim.name]["findings"].extend(dim.findings)
                dim_results[dim.name]["count"] += 1

        n = len(results)
        avg_dims = []
        for name, data in dim_results.items():
            avg_score = data["score"] / data["count"] if data["count"] else 100.0
            from .engine import DimensionResult
            avg_dims.append(DimensionResult(
                name=name,
                score=avg_score,
                findings=data["findings"],
                summary=f"Avg across {data['count']} file(s)",
            ))

        report = OverallReport(
            overall_score=total_score / n if n else 100.0,
            dimensions=avg_dims,
            total_findings=total_findings,
            source=f"{path} ({n} files)",
        )

    elif os.path.isfile(path):
        if verbose:
            print(colorize(f"Generating report for: {path}", Colors.CYAN))

        engine = DesignTasteEngine(enabled_dimensions=enabled_dims)
        try:
            report = engine.analyze_file(path)
        except Exception as e:
            print(
                colorize(f"Error: {e}", Colors.BRIGHT_RED),
                file=sys.stderr,
            )
            return 1
    else:
        print(
            colorize(f"Error: Path not found: {path}", Colors.BRIGHT_RED),
            file=sys.stderr,
        )
        return 1

    # Generate report with template
    reporter = get_reporter(output_format, report, template=template)
    output = reporter.generate()

    # Auto-generate output filename if not specified
    if not output_path:
        ext_map = {
            "text": ".txt",
            "json": ".json",
            "html": ".html",
            "markdown": ".md",
        }
        ext = ext_map.get(output_format, ".txt")
        output_path = f"design_taste_report{ext}"

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output)
        print(colorize(
            f"Report saved to: {output_path}",
            Colors.BRIGHT_GREEN,
        ))
    except IOError as e:
        print(
            colorize(f"Error writing report: {e}", Colors.BRIGHT_RED),
            file=sys.stderr,
        )
        return 1

    return 0


def cmd_watch(args) -> int:
    """
    Execute the watch command for live file monitoring.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success, 1 for error)
    """
    path = args.path
    interval = max(1, args.interval)
    output_format = args.format

    if not os.path.isdir(path):
        print(
            colorize(f"Error: Directory not found: {path}", Colors.BRIGHT_RED),
            file=sys.stderr,
        )
        return 1

    print(colorize(
        f"Watching directory: {path} (interval: {interval}s)",
        Colors.CYAN,
    ))
    print(colorize("Press Ctrl+C to stop.", Colors.DIM))
    print("")

    engine = DesignTasteEngine()
    last_mtime = {}

    try:
        while True:
            # Get current files
            files = find_files_by_extension(path)

            # Check for changes
            changed = False
            for file_path in files:
                try:
                    mtime = os.path.getmtime(file_path)
                    if file_path not in last_mtime or last_mtime[file_path] != mtime:
                        changed = True
                        last_mtime[file_path] = mtime
                except OSError:
                    continue

            # Remove deleted files from tracking
            current_files = set(files)
            for old_file in list(last_mtime.keys()):
                if old_file not in current_files:
                    del last_mtime[old_file]
                    changed = True

            if changed and files:
                # Clear screen and re-analyze
                timestamp = time.strftime("%H:%M:%S")
                print(colorize(
                    f"\n[{timestamp}] Change detected, re-analyzing...",
                    Colors.BRIGHT_CYAN,
                ))

                # Analyze all files
                results = engine.analyze_files(files)

                if results:
                    # Aggregate
                    total_score = 0.0
                    total_findings = 0
                    dim_results = {}

                    for r in results.values():
                        total_score += r.overall_score
                        total_findings += r.total_findings
                        for dim in r.dimensions:
                            if dim.name not in dim_results:
                                dim_results[dim.name] = {
                                    "score": 0.0,
                                    "findings": [],
                                    "count": 0,
                                }
                            dim_results[dim.name]["score"] += dim.score
                            dim_results[dim.name]["findings"].extend(dim.findings)
                            dim_results[dim.name]["count"] += 1

                    n = len(results)
                    avg_dims = []
                    for name, data in dim_results.items():
                        avg_score = data["score"] / data["count"] if data["count"] else 100.0
                        from .engine import DimensionResult
                        avg_dims.append(DimensionResult(
                            name=name,
                            score=avg_score,
                            findings=data["findings"],
                            summary=f"Avg across {data['count']} file(s)",
                        ))

                    report = OverallReport(
                        overall_score=total_score / n if n else 100.0,
                        dimensions=avg_dims,
                        total_findings=total_findings,
                        source=f"{path} ({n} files)",
                    )

                    reporter = get_reporter(output_format, report)
                    print(reporter.generate())

            time.sleep(interval)

    except KeyboardInterrupt:
        print("")
        print(colorize("Watch mode stopped.", Colors.DIM))
        return 0


def cmd_list(args) -> int:
    """
    Execute the list command to show available dimensions.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success)
    """
    # Dimension descriptions
    descriptions = {
        "color_contrast": "Color contrast ratio analysis (WCAG compliance)",
        "typography": "Font size hierarchy, line height, and readability",
        "spacing": "Consistent spacing patterns and rhythm",
        "layout": "Layout symmetry, alignment, and structure",
        "responsive": "Responsive design and media query coverage",
        "accessibility": "ARIA attributes, semantic HTML, and a11y best practices",
        "design_system": "Design system consistency (CSS variables, naming)",
        "visual_weight": "Visual balance and element weight distribution",
    }

    lines = []
    lines.append(colorize(
        f"  {BOX['h'] * 3} Available Detection Dimensions {BOX['h'] * 22}",
        Colors.BRIGHT_BLUE,
    ))
    lines.append("")

    for i, dim in enumerate(DETECTION_DIMENSIONS, 1):
        desc = descriptions.get(dim, "No description available")
        name = format_dimension_name(dim)

        # Status indicator
        status = colorize("\u25cf", Colors.BRIGHT_GREEN)

        lines.append(f"  {status} {i}. {name}")
        lines.append(colorize(f"     {desc}", Colors.DIM))
        lines.append("")

    lines.append(colorize(
        f"  Total: {len(DETECTION_DIMENSIONS)} dimensions",
        Colors.CYAN,
    ))

    print("\n".join(lines))
    return 0


def cmd_version(args) -> int:
    """
    Execute the version command.

    Args:
        args: Parsed command-line arguments

    Returns:
        Exit code (0 for success)
    """
    import platform

    lines = []
    lines.append(draw_box(
        title="DesignTaste-Engine",
        lines=[
            f"Version:    {__version__}",
            f"Python:      {platform.python_version()}",
            f"Platform:    {platform.system()} {platform.release()}",
            f"Dimensions:  {len(DETECTION_DIMENSIONS)}",
            f"Description: AI-driven design taste detection engine",
        ],
        width=56,
        color=Colors.CYAN,
    ))

    print("\n".join(lines))
    return 0


def main(argv: list = None) -> int:
    """
    Main CLI entry point.

    Args:
        argv: Command-line arguments (default: sys.argv[1:])

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # Handle color settings
    no_color = getattr(args, "no_color", False)
    # Check sub-command specific no_color flags
    for attr in ("no_color_analyze", "no_color_report", "no_color_watch", "no_color_list", "no_color_version"):
        if getattr(args, attr, False):
            no_color = True
    enable_color(not no_color)

    # Show banner if no command or for certain commands
    if args.command in (None, "analyze", "report", "version"):
        print_banner(__version__)
        print("")

    # Dispatch to command handler
    if args.command is None:
        parser.print_help()
        return 0
    elif args.command == "analyze":
        return cmd_analyze(args)
    elif args.command == "report":
        return cmd_report(args)
    elif args.command == "watch":
        return cmd_watch(args)
    elif args.command == "list":
        return cmd_list(args)
    elif args.command == "version":
        return cmd_version(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
