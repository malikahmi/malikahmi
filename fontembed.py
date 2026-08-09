"""
fontembed.py — embed subsetted JetBrains Mono woff2 files as base64 @font-face
declarations inside SVG <defs><style>. Every SVG that ships in this repo must
carry its own copy: GitHub strips external stylesheet links from README markup,
and the img tag that displays these SVGs is loaded as a standalone image
document, so a normal @font-face url() pointing at an external file will not
resolve either. A data: URI is the only thing that survives both.

Usage:
    from fontembed import font_face_css
    css = font_face_css("ramp", family="RampMono")
"""
import base64
import os

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "fonts")

# cache so repeated calls in one process don't re-read/re-encode the same file
_cache = {}


def _b64_for(subset_name: str) -> str:
    if subset_name in _cache:
        return _cache[subset_name]
    path = os.path.join(FONT_DIR, f"{subset_name}.woff2")
    with open(path, "rb") as f:
        data = f.read()
    b64 = base64.b64encode(data).decode("ascii")
    _cache[subset_name] = b64
    return b64


def font_face_css(subset_name: str, family: str, weight: int = 400) -> str:
    """
    Return an @font-face CSS block with the woff2 subset inlined as a
    base64 data URI. subset_name must match a file in ../fonts/<name>.woff2
    (ramp | heading | basic-regular | basic-bold).
    """
    b64 = _b64_for(subset_name)
    return (
        f"@font-face{{"
        f"font-family:'{family}';"
        f"font-weight:{weight};"
        f"src:url(data:font/woff2;charset=utf-8;base64,{b64}) format('woff2');"
        f"}}"
    )


def style_block(*faces: str) -> str:
    """Wrap one or more font_face_css() results in an SVG <style> tag."""
    return "<style>" + "".join(faces) + "</style>"
