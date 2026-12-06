import re

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _linearize_srgb(channel: int) -> float:
    value = channel / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    """Calculate WCAG relative luminance from an opaque #RRGGBB sRGB color."""
    if not isinstance(hex_color, str) or not HEX_COLOR.fullmatch(hex_color):
        raise ValueError("Color must be an opaque six-digit #RRGGBB value")
    channels = [int(hex_color[index : index + 2], 16) for index in (1, 3, 5)]
    red, green, blue = (_linearize_srgb(channel) for channel in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: str, background: str) -> float:
    """Return the WCAG contrast ratio, in the range [1, 21]."""
    lum_a = relative_luminance(foreground)
    lum_b = relative_luminance(background)
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def meets_contrast_threshold(foreground: str, background: str, threshold: float) -> bool:
    if threshold < 1 or threshold > 21:
        raise ValueError("Contrast threshold must be between 1 and 21")
    return contrast_ratio(foreground, background) >= threshold
