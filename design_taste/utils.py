"""
DesignTaste-Engine Utility Functions

Provides color utilities, file utilities, terminal helpers,
and scoring utilities. Uses ONLY Python standard library.
"""

import os
import re
import sys
import time
import math
from datetime import datetime


# =============================================================================
# Color Utility Functions
# =============================================================================

def hex_to_rgb(hex_color: str) -> tuple:
    """
    Convert a hex color string to an (R, G, B) tuple.

    Supports formats: #RGB, #RRGGBB, RGB, RRGGBB

    Args:
        hex_color: Hex color string (e.g., "#ff0000" or "ff0000")

    Returns:
        Tuple of (R, G, B) integers (0-255)

    Raises:
        ValueError: If the hex string is invalid
    """
    hex_color = hex_color.strip().lstrip("#")

    if len(hex_color) == 3:
        # Expand shorthand #RGB to #RRGGBB
        hex_color = "".join(c * 2 for c in hex_color)
    elif len(hex_color) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")

    try:
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
    except ValueError:
        raise ValueError(f"Invalid hex color: {hex_color}")

    return (r, g, b)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    Convert RGB values to a hex color string.

    Args:
        r: Red component (0-255)
        g: Green component (0-255)
        b: Blue component (0-255)

    Returns:
        Hex color string (e.g., "#ff0000")
    """
    return f"#{r:02x}{g:02x}{b:02x}"


def relative_luminance(r: int, g: int, b: int) -> float:
    """
    Calculate the relative luminance of a color per WCAG 2.0.

    Args:
        r: Red component (0-255)
        g: Green component (0-255)
        b: Blue component (0-255)

    Returns:
        Relative luminance value (0.0 - 1.0)
    """
    def linearize(c):
        """Convert sRGB component to linear value."""
        c = c / 255.0
        if c <= 0.03928:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)


def contrast_ratio(hex1: str, hex2: str) -> float:
    """
    Calculate the contrast ratio between two hex colors.

    Args:
        hex1: First hex color
        hex2: Second hex color

    Returns:
        Contrast ratio (1.0 - 21.0)
    """
    r1, g1, b1 = hex_to_rgb(hex1)
    r2, g2, b2 = hex_to_rgb(hex2)

    l1 = relative_luminance(r1, g1, b1)
    l2 = relative_luminance(r2, g2, b2)

    lighter = max(l1, l2)
    darker = min(l1, l2)

    return (lighter + 0.05) / (darker + 0.05)


def parse_css_color(color_str: str) -> tuple:
    """
    Parse a CSS color string into (R, G, B).

    Supports: hex (#fff, #ffffff), rgb(), named colors (basic set).

    Args:
        color_str: CSS color string

    Returns:
        Tuple of (R, G, B) integers, or None if unparseable
    """
    color_str = color_str.strip().lower()

    # Hex format
    if color_str.startswith("#"):
        try:
            return hex_to_rgb(color_str)
        except ValueError:
            return None

    # rgb() format
    rgb_match = re.match(
        r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)',
        color_str
    )
    if rgb_match:
        return (
            int(rgb_match.group(1)),
            int(rgb_match.group(2)),
            int(rgb_match.group(3)),
        )

    # Basic named colors
    named_colors = {
        "black": (0, 0, 0), "white": (255, 255, 255),
        "red": (255, 0, 0), "green": (0, 128, 0),
        "blue": (0, 0, 255), "yellow": (255, 255, 0),
        "cyan": (0, 255, 255), "magenta": (255, 0, 255),
        "gray": (128, 128, 128), "grey": (128, 128, 128),
        "orange": (255, 165, 0), "purple": (128, 0, 128),
        "pink": (255, 192, 203), "brown": (165, 42, 42),
    }

    return named_colors.get(color_str)


# =============================================================================
# File Utility Functions
# =============================================================================

# Supported file extensions for analysis
SUPPORTED_EXTENSIONS = {
    ".html", ".htm", ".css", ".jsx", ".tsx", ".vue", ".svelte",
}


def find_files_by_extension(
    directory: str,
    extensions: set = None,
    recursive: bool = True,
) -> list:
    """
    Find files in a directory matching given extensions.

    Args:
        directory: Root directory to search
        extensions: Set of file extensions (default: SUPPORTED_EXTENSIONS)
        recursive: Whether to search subdirectories

    Returns:
        List of absolute file paths
    """
    if extensions is None:
        extensions = SUPPORTED_EXTENSIONS

    if not os.path.isdir(directory):
        return []

    matched_files = []

    if recursive:
        for root, _dirs, files in os.walk(directory):
            for filename in files:
                _, ext = os.path.splitext(filename)
                if ext.lower() in extensions:
                    matched_files.append(os.path.join(root, filename))
    else:
        for entry in os.listdir(directory):
            full_path = os.path.join(directory, entry)
            if os.path.isfile(full_path):
                _, ext = os.path.splitext(entry)
                if ext.lower() in extensions:
                    matched_files.append(full_path)

    return sorted(matched_files)


def read_file_content(file_path: str, encoding: str = "utf-8") -> str:
    """
    Read file content with error handling.

    Args:
        file_path: Path to the file
        encoding: File encoding (default: utf-8)

    Returns:
        File content as string

    Raises:
        FileNotFoundError: If the file does not exist
        IOError: If the file cannot be read
    """
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        with open(file_path, "r", encoding=encoding) as f:
            return f.read()
    except UnicodeDecodeError:
        # Fallback to latin-1
        with open(file_path, "r", encoding="latin-1") as f:
            return f.read()


def get_file_info(file_path: str) -> dict:
    """
    Get basic file information.

    Args:
        file_path: Path to the file

    Returns:
        Dictionary with file metadata
    """
    stat = os.stat(file_path)
    return {
        "path": file_path,
        "name": os.path.basename(file_path),
        "extension": os.path.splitext(file_path)[1].lower(),
        "size_bytes": stat.st_size,
        "size_human": _human_readable_size(stat.st_size),
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
    }


def _human_readable_size(size_bytes: int) -> str:
    """Convert bytes to human-readable size string."""
    if size_bytes == 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB"]
    unit_index = 0
    size = float(size_bytes)

    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1

    return f"{size:.1f} {units[unit_index]}"


# =============================================================================
# Terminal Utility Functions
# =============================================================================

# ANSI color codes
class Colors:
    """ANSI color code constants for terminal output."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    BLINK = "\033[5m"
    REVERSE = "\033[7m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    GRAY = "\033[90m"

    # Bright foreground colors
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    # Background colors
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"


# Global flag to disable colored output
_color_enabled = True


def enable_color(enabled: bool = True):
    """
    Enable or disable colored terminal output.

    Args:
        enabled: True to enable colors, False to disable
    """
    global _color_enabled
    _color_enabled = enabled


def is_color_enabled() -> bool:
    """Check if colored output is enabled."""
    return _color_enabled and sys.stdout.isatty()


def colorize(text: str, color_code: str) -> str:
    """
    Wrap text with ANSI color codes.

    Args:
        text: Text to colorize
        color_code: ANSI escape code string

    Returns:
        Colorized text (or plain text if color is disabled)
    """
    if not is_color_enabled():
        return text
    return f"{color_code}{text}{Colors.RESET}"


def styled(text: str, *styles) -> str:
    """
    Apply multiple styles to text.

    Args:
        text: Text to style
        *styles: ANSI style codes to apply

    Returns:
        Styled text
    """
    if not is_color_enabled():
        return text
    prefix = "".join(styles)
    return f"{prefix}{text}{Colors.RESET}"


# Severity color mapping
SEVERITY_COLORS = {
    "error": Colors.BRIGHT_RED,
    "warning": Colors.BRIGHT_YELLOW,
    "info": Colors.BRIGHT_CYAN,
}

SEVERITY_ICONS = {
    "error": "X",
    "warning": "!",
    "info": "i",
}


def severity_text(severity: str, text: str = "") -> str:
    """
    Format a severity label with appropriate color and icon.

    Args:
        severity: Severity level (error/warning/info)
        text: Optional additional text

    Returns:
        Formatted severity string
    """
    color = SEVERITY_COLORS.get(severity, Colors.WHITE)
    icon = SEVERITY_ICONS.get(severity, "?")
    label = f"[{icon}] {severity.upper()}"
    if text:
        label += f": {text}"
    return colorize(label, color)


# Box-drawing characters
BOX = {
    "tl": "\u250c",  # top-left
    "tr": "\u2510",  # top-right
    "bl": "\u2514",  # bottom-left
    "br": "\u2518",  # bottom-right
    "h": "\u2500",   # horizontal
    "v": "\u2502",   # vertical
    "lt": "\u251c",  # left-tee
    "rt": "\u2524",  # right-tee
    "tt": "\u252c",  # top-tee
    "bt": "\u2534",  # bottom-tee
    "cross": "\u253c",  # cross
    "lh": "\u2570",  # left corner (bottom-right to left)
    "rh": "\u256e",  # right corner
}


def draw_box(
    title: str = "",
    lines: list = None,
    width: int = 60,
    color: str = Colors.CYAN,
) -> str:
    """
    Draw a box with optional title and content using box-drawing characters.

    Args:
        title: Optional title displayed at the top
        lines: List of content lines inside the box
        width: Total width of the box
        color: ANSI color code for the border

    Returns:
        String representation of the box
    """
    if lines is None:
        lines = []

    inner_width = width - 4  # Account for borders and padding
    result = []

    # Top border
    top = f"{BOX['tl']}{BOX['h'] * (width - 2)}{BOX['tr']}"
    result.append(colorize(top, color))

    # Title line (if provided)
    if title:
        title_text = f" {title} "
        title_padding = max(0, inner_width - len(title_text))
        title_line = (
            f"{BOX['v']} {title_text}"
            f"{' ' * title_padding} {BOX['v']}"
        )
        result.append(colorize(title_line, color))

        # Separator after title
        sep = f"{BOX['lt']}{BOX['h'] * (width - 2)}{BOX['rh']}"
        result.append(colorize(sep, color))

    # Content lines
    for line in lines:
        # Truncate if too long
        display = line[:inner_width]
        padding = inner_width - len(display)
        content_line = f"{BOX['v']} {display}{' ' * padding} {BOX['v']}"
        result.append(content_line)

    # Bottom border
    bottom = f"{BOX['bl']}{BOX['h'] * (width - 2)}{BOX['br']}"
    result.append(colorize(bottom, color))

    return "\n".join(result)


def draw_progress_bar(
    current: int,
    total: int,
    width: int = 40,
    label: str = "",
    fill_char: str = "\u2588",
    empty_char: str = "\u2591",
) -> str:
    """
    Draw a progress bar in the terminal.

    Args:
        current: Current progress value
        total: Total value
        width: Width of the progress bar in characters
        label: Optional label prefix
        fill_char: Character for filled portion
        empty_char: Character for empty portion

    Returns:
        Progress bar string
    """
    if total <= 0:
        ratio = 1.0
    else:
        ratio = min(1.0, current / total)

    filled = int(ratio * width)
    empty = width - filled

    bar = fill_char * filled + empty_char * empty
    percentage = ratio * 100

    prefix = f"{label} " if label else ""
    return f"{prefix}[{bar}] {percentage:.0f}% ({current}/{total})"


def draw_score_bar(score: float, width: int = 20) -> str:
    """
    Draw a score bar with color based on score value.

    Args:
        score: Score value (0-100)
        width: Width of the bar

    Returns:
        Score bar string
    """
    filled = int(score / 100 * width)
    empty = width - filled

    # Choose character and color based on score
    if score >= 90:
        bar_char = "\u2588"
        color = Colors.BRIGHT_GREEN
    elif score >= 70:
        bar_char = "\u2588"
        color = Colors.GREEN
    elif score >= 50:
        bar_char = "\u2593"
        color = Colors.YELLOW
    elif score >= 30:
        bar_char = "\u2592"
        color = Colors.BRIGHT_YELLOW
    else:
        bar_char = "\u2591"
        color = Colors.BRIGHT_RED

    bar = f"{bar_char * filled}{' ' * empty}"
    return colorize(f"[{bar}] {score:.1f}", color)


class Spinner:
    """
    Animated spinner for terminal progress indication.

    Usage:
        with Spinner("Analyzing..."):
            do_work()
    """

    FRAMES = ["\u280b", "\u2839", "\u2838", "\u2834", "\u2826", "\u2827", "\u2807", "\u280f"]

    def __init__(self, message: str = "Loading"):
        """
        Initialize spinner.

        Args:
            message: Message to display alongside spinner
        """
        self._message = message
        self._running = False
        self._frame = 0

    def __enter__(self):
        self._running = True
        self._tick()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._running = False
        # Clear the spinner line
        if is_color_enabled():
            sys.stdout.write("\r\033[K")
            sys.stdout.flush()
        return False

    def _tick(self):
        """Advance spinner one frame."""
        if not self._running:
            return

        frame = self.FRAMES[self._frame % len(self.FRAMES)]
        self._frame += 1

        if is_color_enabled():
            sys.stdout.write(f"\r{colorize(frame, Colors.CYAN)} {self._message}")
            sys.stdout.flush()

        # Schedule next frame
        if self._running:
            # Use a simple timer approach
            threading = __import__("threading")
            threading.Timer(0.1, self._tick).start()

    def update_message(self, message: str):
        """Update the spinner message."""
        self._message = message


class ProgressBar:
    """
    Incremental progress bar for tracking file processing.

    Usage:
        pb = ProgressBar(total=10, label="Files")
        for i in range(10):
            pb.update(i + 1)
        pb.finish()
    """

    def __init__(self, total: int, label: str = "Progress", width: int = 40):
        """
        Initialize progress bar.

        Args:
            total: Total number of items
            label: Label prefix
            width: Bar width in characters
        """
        self._total = total
        self._label = label
        self._width = width
        self._current = 0
        self._start_time = time.time()

    def update(self, current: int):
        """
        Update the progress bar.

        Args:
            current: Current progress value
        """
        self._current = current

        if is_color_enabled():
            # Clear line and redraw
            sys.stdout.write("\r\033[K")
            bar = draw_progress_bar(
                self._current, self._total,
                self._width, self._label
            )
            elapsed = time.time() - self._start_time
            sys.stdout.write(f"{bar} ({elapsed:.1f}s)")
            sys.stdout.flush()

    def finish(self):
        """Complete the progress bar and print newline."""
        self.update(self._total)
        if is_color_enabled():
            sys.stdout.write("\n")
            sys.stdout.flush()


# =============================================================================
# Scoring Utility Functions
# =============================================================================

def score_to_grade(score: float) -> str:
    """
    Convert a numeric score (0-100) to a letter grade (A-F).

    Args:
        score: Score value (0-100)

    Returns:
        Letter grade: A (90+), B (80+), C (70+), D (60+), F (<60)
    """
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    else:
        return "F"


def score_to_color(score: float) -> str:
    """
    Get the ANSI color code for a given score.

    Args:
        score: Score value (0-100)

    Returns:
        ANSI color code string
    """
    if score >= 90:
        return Colors.BRIGHT_GREEN
    elif score >= 80:
        return Colors.GREEN
    elif score >= 70:
        return Colors.BRIGHT_CYAN
    elif score >= 60:
        return Colors.YELLOW
    elif score >= 40:
        return Colors.BRIGHT_YELLOW
    else:
        return Colors.BRIGHT_RED


def score_to_label(score: float) -> str:
    """
    Get a descriptive label for a score.

    Args:
        score: Score value (0-100)

    Returns:
        Descriptive label string
    """
    if score >= 90:
        return "Excellent"
    elif score >= 80:
        return "Good"
    elif score >= 70:
        return "Fair"
    elif score >= 60:
        return "Below Average"
    elif score >= 40:
        return "Poor"
    else:
        return "Critical"


def format_dimension_name(name: str) -> str:
    """
    Format a dimension name for display.

    Converts snake_case to Title Case with spaces.

    Args:
        name: Dimension name in snake_case

    Returns:
        Formatted display name
    """
    return name.replace("_", " ").title()


# =============================================================================
# Banner / ASCII Art
# =============================================================================

BANNER = r"""
  ╔═══════════════════════════════════════════════════════════╗
  ║                                                           ║
  ║   ██████╗ ██████╗ ██████╗ ███████╗    ██████╗ ███████╗    ║
  ║  ██╔════╝██╔═══██╗██╔══██╗██╔════╝    ██╔══██╗██╔════╝    ║
  ║  ██║     ██║   ██║██████╔╝█████╗      ██████╔╝█████╗      ║
  ║  ██║     ██║   ██║██╔══██╗██╔══╝      ██╔══██╗██╔══╝      ║
  ║  ╚██████╗╚██████╔╝██║  ██║███████╗    ██║  ██║███████╗    ║
  ║   ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝    ╚═╝  ╚═╝╚══════╝    ║
  ║                                                           ║
  ║   ████████╗███████╗██████╗ ███╗   ███╗██╗███╗   ██╗ ██████╗ ║
  ║   ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██║████╗  ██║██╔════╝ ║
  ║      ██║   █████╗  ██████╔╝██╔████╔██║██║██╔██╗ ██║██║  ███╗║
  ║      ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██║   ██║║
  ║      ██║   ███████╗██║  ██║██║ ╚═╝ ██║██║██║ ╚████║╚██████╔╝║
  ║      ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝ ╚═════╝ ║
  ║                                                           ║
  ║   AI-Driven Design Taste Detection & Optimization Engine  ║
  ║   Version {version}                                        ║
  ║                                                           ║
  ╚═══════════════════════════════════════════════════════════╝
"""


def print_banner(version: str = "1.0.0"):
    """
    Print the DesignTaste-Engine ASCII art banner.

    Args:
        version: Version string to display
    """
    banner = BANNER.format(version=version)
    if is_color_enabled():
        # Color the banner with gradient effect
        lines = banner.split("\n")
        colored_lines = []
        for i, line in enumerate(lines):
            if not line.strip():
                colored_lines.append(line)
                continue

            # Cycle through cyan, blue, magenta
            colors_cycle = [Colors.CYAN, Colors.BRIGHT_BLUE, Colors.BRIGHT_MAGENTA]
            color = colors_cycle[i % len(colors_cycle)]
            colored_lines.append(colorize(line, color))

        print("\n".join(colored_lines))
    else:
        print(banner)
