#!/usr/bin/env python3
"""
generate_heading.py — section headings as SVG, the only way to put your own
typeface on a heading (GitHub strips <style>, class, and inline font tags
from README markup). Alt text carries the word for screen readers, since an
image heading has no anchor link and GitHub's outline will skip it.

Usage:
    python3 generate_heading.py "stats" -o headings/stats.svg
    python3 generate_heading.py "work" -o headings/work.svg --width 760
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from fontembed import font_face_css, style_block  # noqa: E402


def build_heading_svg(label: str, width: int = 760, height: int = 34,
                       color: str = "#c9d1d9", rule_color: str = "#30363d") -> str:
    css = style_block(font_face_css("heading", "HeadingMono", 700))
    css += "text{font-family:'HeadingMono',monospace;font-size:15px;letter-spacing:0.04em;}"

    label_escaped = label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text_w = len(label) * 9.2  # approx advance for this subset at 15px
    rule_x = text_w + 16

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{label_escaped}">'
        f'<defs><style>{css}</style></defs>'
        f'<text x="0" y="22" fill="{color}">{label_escaped.lower()}</text>'
        f'<line x1="{rule_x:.0f}" y1="17" x2="{width}" y2="17" '
        f'stroke="{rule_color}" stroke-width="1"/>'
        f'</svg>'
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("label", help="heading text, e.g. 'stats'")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--width", type=int, default=760)
    args = ap.parse_args()

    svg = build_heading_svg(args.label, width=args.width)
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w") as f:
        f.write(svg)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
