#!/usr/bin/env bash
# Re-download JetBrains Mono and regenerate the woff2 subsets in ../fonts.
# Only needed if you change the character sets (e.g. add a heading with
# characters outside a-z0-9, or change the portrait ramp).
#
#   pip install fonttools brotli --break-system-packages
#   bash scripts/subset_fonts.sh

set -euo pipefail
cd "$(dirname "$0")/../fonts"

BASE="https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/fonts/ttf"
curl -sL -o /tmp/JetBrainsMono-Regular.ttf "$BASE/JetBrainsMono-Regular.ttf"
curl -sL -o /tmp/JetBrainsMono-Bold.ttf "$BASE/JetBrainsMono-Bold.ttf"
curl -sL -o OFL.txt "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/master/OFL.txt"

# 13-character ASCII-portrait ramp — keep in sync with RAMP in generate_portrait.py
printf '%s' ' .`:-=+*cs#%@' > /tmp/ramp_chars.txt
pyftsubset /tmp/JetBrainsMono-Regular.ttf --text-file=/tmp/ramp_chars.txt \
  --flavor=woff2 --layout-features='' --no-hinting --output-file=ramp.woff2

# section-heading characters — extend this if a heading needs a char outside it
printf '%s' "abcdefghijklmnopqrstuvwxyz0123456789 .,:/—-'" > /tmp/heading_chars.txt
pyftsubset /tmp/JetBrainsMono-Bold.ttf --text-file=/tmp/heading_chars.txt \
  --flavor=woff2 --layout-features='' --no-hinting --output-file=heading.woff2

# printable basic latin, two weights — used by the stats/streak/langs/year graphics
pyftsubset /tmp/JetBrainsMono-Regular.ttf --unicodes="U+0020-007E" \
  --flavor=woff2 --layout-features='' --no-hinting --output-file=basic-regular.woff2
pyftsubset /tmp/JetBrainsMono-Bold.ttf --unicodes="U+0020-007E" \
  --flavor=woff2 --layout-features='' --no-hinting --output-file=basic-bold.woff2

echo "done:"
ls -la *.woff2
