#!/usr/bin/env python3
"""
generate_portrait.py — turn a headshot into a self-typing ASCII portrait SVG.

Pipeline (see README.md "Part 1" for the reasoning behind each stage):
  1. rembg cuts the subject out, background forced to white
  2. bilateral filter smooths skin, keeps edges
  3. CLAHE (clip ~3.0) for local contrast
  4. darkening curve (v/255)^1.7 so shading survives the ramp
  5. map brightness -> character ramp
  6. emit an SVG where each row types itself in via a clipPath wipe (SMIL)

Requires: pillow numpy opencv-python-headless rembg onnxruntime
    pip install pillow numpy opencv-python-headless rembg onnxruntime --break-system-packages

Usage:
    python3 generate_portrait.py path/to/headshot.jpg -o portrait.svg
    python3 generate_portrait.py path/to/headshot.jpg -o portrait.svg --cols 90 --width 460
"""
import argparse
import io
import sys
import os

import numpy as np
from PIL import Image
import cv2

sys.path.insert(0, os.path.dirname(__file__))
from fontembed import font_face_css, style_block  # noqa: E402

# leading space is deliberate: it clears the background to nothing on the ramp
RAMP = " .`:-=+*cs#%@"
CHAR_W_EM = 0.600      # advance width baked into JetBrains Mono / Liberation Mono / Noto Sans Mono
FONT_SIZE_PX = 12.9    # gives CHAR_W = 7.74px at 0.600em advance
CHAR_W_PX = FONT_SIZE_PX * CHAR_W_EM
LINE_H_PX = FONT_SIZE_PX * 1.0


def cutout(img: Image.Image) -> Image.Image:
    """Remove the background, force everything outside the subject to white."""
    from rembg import remove
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    out = remove(buf.getvalue())
    fg = Image.open(io.BytesIO(out)).convert("RGBA")

    white_bg = Image.new("RGBA", fg.size, (255, 255, 255, 255))
    white_bg.paste(fg, (0, 0), fg)
    return white_bg.convert("RGB")


def to_ascii_grid(img: Image.Image, cols: int) -> list[str]:
    """Run the contrast pipeline and map the result onto the character ramp."""
    w, h = img.size
    rows = max(1, round(cols * (h / w) * 0.48))

    small = img.resize((cols, rows), Image.LANCZOS)
    arr = cv2.cvtColor(np.array(small), cv2.COLOR_RGB2GRAY)

    # bilateral filter: smooth skin, keep edges
    arr = cv2.bilateralFilter(arr, d=5, sigmaColor=50, sigmaSpace=50)

    # CLAHE: local contrast, clip ~3.0 — global autocontrast leaves a flat face
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    arr = clahe.apply(arr)

    # darkening curve (v/255)^1.7 — the fix that keeps glasses/brows/lips from washing out
    norm = (arr.astype(np.float32) / 255.0) ** 1.7
    arr = (norm * 255.0).astype(np.uint8)

    lines = []
    n = len(RAMP)
    for row in arr:
        line = "".join(RAMP[min(n - 1, int(v / 256 * n))] for v in row)
        lines.append(line)
    return lines


def build_svg(lines: list[str], width_px: int, char_color: str = "#c9d1d9",
              bg: str = "none", family: str = "RampMono") -> str:
    n_rows = len(lines)
    n_cols = max(len(l) for l in lines) if lines else 0

    natural_w = n_cols * CHAR_W_PX
    natural_h = n_rows * LINE_H_PX
    scale = width_px / natural_w if natural_w else 1.0
    height_px = round(natural_h * scale)

    css = style_block(font_face_css("ramp", family, 400))
    css += f"text{{font-family:'{family}',monospace;font-size:{FONT_SIZE_PX}px;white-space:pre;}}"

    defs = [f"<defs><style>{css}</style>"]
    rows_svg = []

    for i, line in enumerate(lines):
        y = round((i + 0.8) * LINE_H_PX)
        row_w = len(line) * CHAR_W_PX
        clip_id = f"clip{i}"
        defs.append(
            f'<clipPath id="{clip_id}">'
            f'<rect x="0" y="{i * LINE_H_PX}" width="0" height="{LINE_H_PX}">'
            f'<animate attributeName="width" from="0" to="{row_w}" '
            f'begin="{round(i * 0.09, 3)}s" dur="0.35s" fill="freeze"/>'
            f'</rect></clipPath>'
        )
        text_escaped = (
            line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        )
        rows_svg.append(
            f'<g clip-path="url(#{clip_id})">'
            f'<text x="0" y="{y}" fill="{char_color}">{text_escaped}</text>'
            f'</g>'
        )

    defs.append("</defs>")

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {round(natural_w)} {round(natural_h)}" '
        f'width="{width_px}" height="{height_px}" '
        f'role="img" aria-label="ASCII self-portrait, typed in on load">'
        f'{"".join(defs)}'
        f'<rect width="100%" height="100%" fill="{bg}"/>'
        f'{"".join(rows_svg)}'
        f'</svg>'
    )
    return svg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="path to a well-lit, high-res (1200px+) headshot")
    ap.add_argument("-o", "--output", default="portrait.svg")
    ap.add_argument("--cols", type=int, default=90,
                     help="character columns (90 is the tested sweet spot)")
    ap.add_argument("--width", type=int, default=460, help="display width in px")
    ap.add_argument("--color", default="#c9d1d9", help="single fill color — no per-character rainbow")
    ap.add_argument("--skip-cutout", action="store_true",
                     help="skip rembg background removal (image is already plain-background)")
    args = ap.parse_args()

    img = Image.open(args.input).convert("RGB")

    if not args.skip_cutout:
        print("removing background (first run downloads a ~176MB model, cached after)...",
              file=sys.stderr)
        img = cutout(img)

    print(f"building ASCII grid at {args.cols} columns...", file=sys.stderr)
    lines = to_ascii_grid(img, args.cols)

    print("rendering typing-animation SVG...", file=sys.stderr)
    svg = build_svg(lines, args.width, char_color=args.color)

    with open(args.output, "w") as f:
        f.write(svg)

    est_seconds = round(len(lines) * 0.09 + 0.35, 1)
    print(f"wrote {args.output} ({len(lines)} rows, ~{est_seconds}s to finish typing)",
          file=sys.stderr)


if __name__ == "__main__":
    main()
