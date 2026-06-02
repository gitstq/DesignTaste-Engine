"""
DesignTaste-Engine Interactive TUI Dashboard

A terminal-based interactive dashboard using standard library only.
Displays design taste analysis results with:
- Overall score gauge
- Dimension score bars
- Findings list with keyboard navigation
- Real-time refresh capability

Uses terminal escape sequences for rendering (no curses dependency
required, but will use curses if available for better input handling).

Controls:
    UP/DOWN: Navigate findings list
    ENTER:   Expand/collapse finding details
    R:       Refresh analysis
    F:       Toggle filter by severity
    Q/ESC:   Quit
"""

import os
import sys
import time
import signal
from datetime import datetime
from typing import List, Optional, Tuple

from .engine import DesignTasteEngine, OverallReport, DimensionResult
from .utils import (
    score_to_grade,
    score_to_color,
    score_to_label,
    format_dimension_name,
    Colors,
    BOX,
    SUPPORTED_EXTENSIONS,
    find_files_by_extension,
    enable_color,
    is_color_enabled,
)


class TUIDashboard:
    """
    Interactive TUI Dashboard for DesignTaste-Engine.

    Renders analysis results in a terminal-based interactive interface
    with keyboard navigation and real-time updates.
    """

    # Layout constants
    HEADER_HEIGHT = 6
    SCORE_SECTION_HEIGHT = 8
    DIMENSION_HEIGHT = 1  # Per dimension row
    FOOTER_HEIGHT = 3

    def __init__(self, path: str, refresh_interval: int = 0):
        """
        Initialize the TUI dashboard.

        Args:
            path: File or directory path to analyze
            refresh_interval: Auto-refresh interval in seconds (0 = manual)
        """
        self._path = path
        self._refresh_interval = refresh_interval
        self._report: Optional[OverallReport] = None
        self._running = True
        self._selected_index = 0
        self._scroll_offset = 0
        self._expanded_indices = set()
        self._severity_filter = None  # None = all, or "error"/"warning"/"info"
        self._last_refresh = 0
        self._term_width = 80
        self._term_height = 24

        # Try to detect terminal size
        self._detect_terminal_size()

    def _detect_terminal_size(self):
        """Detect terminal dimensions using escape sequences."""
        try:
            # Use os.get_terminal_size if available (Python 3.3+)
            size = os.get_terminal_size()
            self._term_width = max(60, size.columns)
            self._term_height = max(20, size.lines)
        except (OSError, ValueError):
            # Default fallback
            self._term_width = 80
            self._term_height = 24

    def _clear_screen(self):
        """Clear the terminal screen."""
        # ANSI escape sequence to clear screen and move cursor home
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

    def _move_cursor(self, row: int, col: int = 0):
        """Move cursor to specific position."""
        sys.stdout.write(f"\033[{row};{col}H")
        sys.stdout.flush()

    def _hide_cursor(self):
        """Hide the terminal cursor."""
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()

    def _show_cursor(self):
        """Show the terminal cursor."""
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()

    def _get_all_findings(self) -> list:
        """
        Get all findings across dimensions, filtered by severity if set.

        Returns:
            List of finding dicts with dimension info
        """
        findings = []
        if not self._report:
            return findings

        for dim in self._report.dimensions:
            for finding in dim.findings:
                if self._severity_filter and finding.severity != self._severity_filter:
                    continue
                findings.append({
                    "dimension": dim.name,
                    "finding": finding,
                })

        # Sort by severity
        severity_order = {"error": 0, "warning": 1, "info": 2}
        findings.sort(key=lambda x: severity_order.get(x["finding"].severity, 3))

        return findings

    def _refresh_analysis(self):
        """Re-run the analysis on the watched path."""
        engine = DesignTasteEngine()

        if os.path.isfile(self._path):
            try:
                self._report = engine.analyze_file(self._path)
            except Exception as e:
                self._report = None
        elif os.path.isdir(self._path):
            files = find_files_by_extension(self._path)
            if files:
                results = engine.analyze_files(files)
                if results:
                    # Aggregate results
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
                        avg_dims.append(DimensionResult(
                            name=name,
                            score=avg_score,
                            findings=data["findings"],
                            summary=f"Avg across {data['count']} file(s)",
                        ))

                    self._report = OverallReport(
                        overall_score=total_score / n if n else 100.0,
                        dimensions=avg_dims,
                        total_findings=total_findings,
                        source=f"{self._path} ({n} files)",
                    )

        self._last_refresh = time.time()
        self._selected_index = 0
        self._scroll_offset = 0

    def _render(self):
        """
        Render the full TUI dashboard.

        Draws all sections: header, score gauge, dimension bars,
        findings list, and footer.
        """
        self._clear_screen()

        if not self._report:
            self._render_no_data()
            return

        row = 1

        # Header
        row = self._render_header(row)

        # Overall Score Gauge
        row = self._render_score_gauge(row)

        # Dimension Scores
        row = self._render_dimensions(row)

        # Separator
        row = self._render_separator(row)

        # Findings List
        row = self._render_findings(row)

        # Footer
        self._render_footer()

        sys.stdout.flush()

    def _render_no_data(self) -> int:
        """Render a placeholder when no data is available."""
        row = 1
        self._move_cursor(row, 2)
        sys.stdout.write(self._color("DesignTaste-Engine Dashboard", Colors.CYAN))
        row += 2
        self._move_cursor(row, 2)
        sys.stdout.write(self._color("No analysis data available.", Colors.YELLOW))
        row += 1
        self._move_cursor(row, 2)
        sys.stdout.write(f"Path: {self._path}")
        row += 1
        self._move_cursor(row, 2)
        sys.stdout.write("Press R to refresh, Q to quit.")
        return row

    def _render_header(self, start_row: int) -> int:
        """
        Render the dashboard header.

        Args:
            start_row: Starting row position

        Returns:
            Next available row
        """
        row = start_row

        # Title line
        self._move_cursor(row, 2)
        sys.stdout.write(self._color(
            "DesignTaste-Engine Dashboard",
            Colors.BRIGHT_CYAN,
        ))

        # Right-aligned info
        timestamp = datetime.now().strftime("%H:%M:%S")
        info = f"Source: {self._report.source} | {timestamp}"
        self._move_cursor(row, max(2, self._term_width - len(info) - 2))
        sys.stdout.write(self._color(info, Colors.DIM))

        row += 1

        # Separator line
        self._move_cursor(row, 2)
        sys.stdout.write(self._color(
            BOX["h"] * min(self._term_width - 4, 76),
            Colors.BRIGHT_BLUE,
        ))

        return row + 1

    def _render_score_gauge(self, start_row: int) -> int:
        """
        Render the overall score gauge section.

        Args:
            start_row: Starting row position

        Returns:
            Next available row
        """
        row = start_row
        score = self._report.overall_score
        grade = score_to_grade(score)
        label = score_to_label(score)
        color = score_to_color(score)

        # Score text
        self._move_cursor(row, 2)
        sys.stdout.write(self._color("Overall Score:", Colors.WHITE))

        score_text = f"{score:.1f}/100"
        self._move_cursor(row, 18)
        sys.stdout.write(self._color(score_text, color))

        grade_text = f"Grade: {grade} ({label})"
        self._move_cursor(row, 32)
        sys.stdout.write(self._color(grade_text, color))

        row += 1

        # Visual gauge
        gauge_width = min(self._term_width - 8, 70)
        filled = int(score / 100 * gauge_width)
        empty = gauge_width - filled

        if score >= 90:
            fill_char = "\u2588"
        elif score >= 70:
            fill_char = "\u2593"
        elif score >= 50:
            fill_char = "\u2592"
        else:
            fill_char = "\u2591"

        self._move_cursor(row, 2)
        sys.stdout.write(self._color(fill_char * filled, color))
        sys.stdout.write(" " * empty)

        # Percentage at end
        self._move_cursor(row, 2 + gauge_width + 2)
        sys.stdout.write(self._color(f"{score:.0f}%", color))

        row += 1

        # Stats summary
        data = self._report.to_dict()
        stats_parts = [
            self._color(f"{data['total_errors']} errors", Colors.BRIGHT_RED),
            self._color(f"{data['total_warnings']} warnings", Colors.BRIGHT_YELLOW),
            self._color(f"{data['total_infos']} info", Colors.BRIGHT_CYAN),
            self._color(f"{data['total_findings']} total", Colors.WHITE),
        ]
        stats_text = "  |  ".join(stats_parts)
        self._move_cursor(row, 2)
        sys.stdout.write(stats_text)

        return row + 2

    def _render_dimensions(self, start_row: int) -> int:
        """
        Render dimension score bars.

        Args:
            start_row: Starting row position

        Returns:
            Next available row
        """
        row = start_row

        # Section header
        self._move_cursor(row, 2)
        sys.stdout.write(self._color(
            f"{BOX['h'] * 3} Dimensions {BOX['h'] * 26}",
            Colors.BRIGHT_BLUE,
        ))
        row += 1

        # Two-column layout for dimensions
        col_width = min(38, (self._term_width - 6) // 2)

        for i, dim in enumerate(self._report.dimensions):
            col = 0 if i % 2 == 0 else 1
            if col == 1 and i == len(self._report.dimensions) - 1:
                # Odd number of dimensions, just use first column
                col = 0

            x = 2 + col * (col_width + 2)
            y = row + (i // 2)

            name = format_dimension_name(dim.name)
            bar_width = col_width - len(name) - 14
            if bar_width < 5:
                bar_width = 5

            filled = int(dim.score / 100 * bar_width)
            empty = bar_width - filled
            grade = score_to_grade(dim.score)
            dim_color = score_to_color(dim.score)

            # Dimension name
            self._move_cursor(y, x)
            sys.stdout.write(self._color(f"{name}", Colors.WHITE))

            # Bar
            bar_x = x + len(name) + 1
            self._move_cursor(y, bar_x)
            sys.stdout.write(self._color("\u2588" * filled, dim_color))
            sys.stdout.write(" " * empty)

            # Score and grade
            self._move_cursor(y, bar_x + bar_width + 1)
            sys.stdout.write(self._color(f"{dim.score:.0f}", dim_color))
            sys.stdout.write(self._color(f" {grade}", Colors.DIM))

        # Calculate rows used
        rows_used = (len(self._report.dimensions) + 1) // 2
        return row + rows_used + 1

    def _render_separator(self, start_row: int) -> int:
        """Render a separator line."""
        self._move_cursor(start_row, 2)
        sys.stdout.write(self._color(
            BOX["h"] * min(self._term_width - 4, 76),
            Colors.BRIGHT_BLUE,
        ))
        return start_row + 1

    def _render_findings(self, start_row: int) -> int:
        """
        Render the findings list with navigation highlighting.

        Args:
            start_row: Starting row position

        Returns:
            Next available row
        """
        row = start_row

        # Section header
        filter_text = ""
        if self._severity_filter:
            filter_text = f" (filter: {self._severity_filter})"

        findings = self._get_all_findings()
        header = f"{BOX['h'] * 3} Findings ({len(findings)}){filter_text}"
        self._move_cursor(row, 2)
        sys.stdout.write(self._color(header, Colors.BRIGHT_BLUE))
        row += 1

        # Calculate available space for findings
        available_height = self._term_height - row - self.FOOTER_HEIGHT - 1
        if available_height < 3:
            available_height = 3

        if not findings:
            self._move_cursor(row, 2)
            sys.stdout.write(self._color(
                "  No findings. Great design!",
                Colors.BRIGHT_GREEN,
            ))
            return row + 1

        # Adjust scroll offset to keep selection visible
        if self._selected_index < self._scroll_offset:
            self._scroll_offset = self._selected_index
        elif self._selected_index >= self._scroll_offset + available_height:
            self._scroll_offset = self._selected_index - available_height + 1

        # Render visible findings
        visible_count = min(len(findings), available_height)
        for i in range(visible_count):
            idx = self._scroll_offset + i
            if idx >= len(findings):
                break

            item = findings[idx]
            finding = item["finding"]
            dim_name = format_dimension_name(item["dimension"])
            is_selected = (idx == self._selected_index)
            is_expanded = idx in self._expanded_indices

            y = row + i

            if is_selected:
                # Highlight selected row
                self._move_cursor(y, 1)
                sys.stdout.write(self._color(">", Colors.BRIGHT_CYAN))
                sys.stdout.write(self._color(
                    " " * (self._term_width - 3),
                    Colors.BG_BLUE,
                ))
                self._move_cursor(y, 2)
            else:
                self._move_cursor(y, 2)
                sys.stdout.write(" ")

            # Severity icon
            sev_colors = {
                "error": Colors.BRIGHT_RED,
                "warning": Colors.BRIGHT_YELLOW,
                "info": Colors.BRIGHT_CYAN,
            }
            sev_icons = {
                "error": "X",
                "warning": "!",
                "info": "i",
            }
            sev_color = sev_colors.get(finding.severity, Colors.WHITE)
            sev_icon = sev_icons.get(finding.severity, "?")

            sys.stdout.write(self._color(f"[{sev_icon}]", sev_color))

            # Dimension name
            sys.stdout.write(self._color(f" [{dim_name}]", Colors.DIM))

            # Message (truncated)
            max_msg_len = self._term_width - len(dim_name) - 20
            if is_expanded:
                msg = finding.message
            else:
                msg = finding.message[:max(20, max_msg_len)]
                if len(finding.message) > max(20, max_msg_len):
                    msg += "..."

            sys.stdout.write(f" {msg}")

            # Expanded detail
            if is_expanded:
                y += 1
                self._move_cursor(y, 6)
                if finding.line is not None:
                    loc = f"Line: {finding.line}"
                    if finding.column is not None:
                        loc += f", Col: {finding.column}"
                    sys.stdout.write(self._color(loc, Colors.DIM))

                if finding.suggestion:
                    y += 1
                    self._move_cursor(y, 6)
                    sys.stdout.write(self._color(
                        f"Suggestion: {finding.suggestion}",
                        Colors.BRIGHT_GREEN,
                    ))

                if finding.category:
                    y += 1
                    self._move_cursor(y, 6)
                    sys.stdout.write(self._color(
                        f"Category: {finding.category}",
                        Colors.DIM,
                    ))

        # Scroll indicator
        if len(findings) > available_height:
            y = row + available_height
            self._move_cursor(y, 2)
            scroll_info = f"  ({self._selected_index + 1}/{len(findings)})"
            sys.stdout.write(self._color(scroll_info, Colors.DIM))

        return row + available_height + 1

    def _render_footer(self):
        """Render the footer with control hints."""
        row = self._term_height - 1

        controls = [
            ("\u2191\u2193", "Navigate"),
            ("Enter", "Expand"),
            ("R", "Refresh"),
            ("F", "Filter"),
            ("Q", "Quit"),
        ]

        parts = []
        for key, desc in controls:
            parts.append(self._color(f"[{key}]", Colors.BRIGHT_CYAN))
            parts.append(f"{desc}")
            parts.append("  ")

        footer_text = "".join(parts)
        self._move_cursor(row, 2)
        sys.stdout.write(self._color(footer_text, Colors.DIM))

    def _color(self, text: str, color_code: str) -> str:
        """
        Apply color to text if color is enabled.

        Args:
            text: Text to colorize
            color_code: ANSI color code

        Returns:
            Colorized or plain text
        """
        if is_color_enabled():
            return f"{color_code}{text}{Colors.RESET}"
        return text

    def _handle_key(self, key: str):
        """
        Handle a keyboard input.

        Args:
            key: The key pressed
        """
        findings = self._get_all_findings()

        if key in ("q", "Q", "\x1b"):  # q or ESC
            self._running = False

        elif key in ("\x1b[A", "k"):  # UP arrow or k
            if self._selected_index > 0:
                self._selected_index -= 1

        elif key in ("\x1b[B", "j"):  # DOWN arrow or j
            if self._selected_index < len(findings) - 1:
                self._selected_index += 1

        elif key in ("\r", "\n"):  # ENTER
            if self._selected_index in self._expanded_indices:
                self._expanded_indices.discard(self._selected_index)
            else:
                self._expanded_indices.add(self._selected_index)

        elif key in ("r", "R"):  # Refresh
            self._refresh_analysis()

        elif key in ("f", "F"):  # Toggle filter
            filters = [None, "error", "warning", "info"]
            current_idx = (
                filters.index(self._severity_filter)
                if self._severity_filter in filters
                else 0
            )
            next_idx = (current_idx + 1) % len(filters)
            self._severity_filter = filters[next_idx]
            self._selected_index = 0
            self._scroll_offset = 0

    def run(self):
        """
        Run the TUI dashboard main loop.

        This method blocks until the user quits (Q/ESC).
        It renders the dashboard and handles keyboard input.
        """
        # Set up signal handler for clean exit
        original_sigint = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, lambda *_: self._stop())

        try:
            # Initial analysis
            self._refresh_analysis()

            # Hide cursor for cleaner display
            self._hide_cursor()

            # Set terminal to raw mode for immediate key input
            self._set_raw_mode(True)

            while self._running:
                # Auto-refresh if interval is set
                if (self._refresh_interval > 0
                        and time.time() - self._last_refresh >= self._refresh_interval):
                    self._refresh_analysis()

                # Render the dashboard
                self._render()

                # Wait for key input with timeout
                key = self._read_key(timeout=0.5)
                if key:
                    self._handle_key(key)

        finally:
            # Restore terminal
            self._set_raw_mode(False)
            self._show_cursor()
            self._clear_screen()
            signal.signal(signal.SIGINT, original_sigint)

    def _stop(self):
        """Stop the dashboard."""
        self._running = False

    def _set_raw_mode(self, enabled: bool):
        """
        Enable or disable terminal raw mode.

        In raw mode, input is processed character by character
        without waiting for Enter.

        Args:
            enabled: True to enable raw mode, False to disable
        """
        if enabled:
            # Save terminal settings
            try:
                import termios
                self._old_settings = termios.tcgetattr(sys.stdin.fileno())
                # Set raw mode
                new_settings = termios.tcgetattr(sys.stdin.fileno())
                new_settings[3] = new_settings[3] & ~termios.ICANON  # Non-canonical
                new_settings[3] = new_settings[3] & ~termios.ECHO    # No echo
                new_settings[6][termios.VMIN] = 0   # Non-blocking
                new_settings[6][termios.VTIME] = 0  # No timeout
                termios.tcsetattr(sys.stdin.fileno(), termios.TCSANOW, new_settings)
            except (ImportError, OSError, termios.error):
                # termios not available (e.g., Windows)
                self._old_settings = None
        else:
            # Restore terminal settings
            try:
                import termios
                if self._old_settings:
                    termios.tcsetattr(
                        sys.stdin.fileno(),
                        termios.TCSANOW,
                        self._old_settings,
                    )
            except (ImportError, OSError, termios.error):
                pass

    def _read_key(self, timeout: float = 0.5) -> Optional[str]:
        """
        Read a single key press from stdin.

        Handles multi-byte escape sequences for arrow keys.

        Args:
            timeout: Read timeout in seconds

        Returns:
            Key string, or None if timeout
        """
        import select

        # Check if input is available
        ready, _, _ = select.select([sys.stdin], [], [], timeout)
        if not ready:
            return None

        try:
            char = sys.stdin.read(1)

            # Handle escape sequences (arrow keys, etc.)
            if char == "\x1b":
                # Check for more characters in the sequence
                ready2, _, _ = select.select([sys.stdin], [], [], 0.1)
                if ready2:
                    char2 = sys.stdin.read(1)
                    if char2 == "[":
                        ready3, _, _ = select.select([sys.stdin], [], [], 0.1)
                        if ready3:
                            char3 = sys.stdin.read(1)
                            # Arrow keys: \x1b[A (up), \x1b[B (down), etc.
                            return f"\x1b[{char3}"
                        return "\x1b["
                    return f"\x1b{char2}"
                # Standalone ESC
                return "\x1b"

            return char

        except (IOError, OSError):
            return None


def run_dashboard(path: str, refresh_interval: int = 0):
    """
    Launch the interactive TUI dashboard.

    Args:
        path: File or directory path to analyze
        refresh_interval: Auto-refresh interval in seconds (0 = manual only)
    """
    # Enable color for TUI
    enable_color(True)

    # Check if running in a terminal
    if not sys.stdout.isatty():
        print(
            "Error: TUI dashboard requires an interactive terminal.",
            file=sys.stderr,
        )
        print("Use 'design-taste analyze' for non-interactive output.", file=sys.stderr)
        sys.exit(1)

    # Check path exists
    if not os.path.exists(path):
        print(f"Error: Path not found: {path}", file=sys.stderr)
        sys.exit(1)

    dashboard = TUIDashboard(path, refresh_interval=refresh_interval)
    dashboard.run()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m design_taste.tui <path> [refresh_interval]")
        sys.exit(1)

    path_arg = sys.argv[1]
    interval_arg = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    run_dashboard(path_arg, interval_arg)
