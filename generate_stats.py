#!/usr/bin/env python3
"""
generate_stats.py — pull contribution + language data from the GitHub GraphQL
API and render four self-contained SVGs: stats.svg, streak.svg, langs.svg,
year.svg. Standard library only — nothing to break in CI.

Env vars (both set automatically by the workflow):
    GITHUB_TOKEN   the built-in Actions token is enough, no PAT needed
    GH_LOGIN       your username; the workflow passes github.repository_owner

Two determinism traps this script avoids (see README.md "Part 2"):
    1. the contribution window is pinned to whole UTC days, not "now minus 1yr",
       so two runs minutes apart bucket into identical weeks
    2. repositories are filtered to privacy: PUBLIC, so the workflow's token
       (which can't see your private repos) agrees with a personal token
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from fontembed import font_face_css, style_block  # noqa: E402

API_URL = "https://api.github.com/graphql"
RAMP = " .`:-=+*cs#%@"  # same ramp as the portrait, for visual continuity

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes {
        name
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def gql(token: str, login: str, dt_from: str, dt_to: str) -> dict:
    body = json.dumps({
        "query": QUERY,
        "variables": {"login": login, "from": dt_from, "to": dt_to},
    }).encode()
    req = urllib.request.Request(
        API_URL, data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "self-generating-profile",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read())
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def pinned_window():
    """Whole UTC days only — see module docstring, trap #1."""
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=364)
    dt_from = datetime.combine(start, datetime.min.time(), tzinfo=timezone.utc)
    dt_to = datetime.combine(today, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc)
    return dt_from.isoformat(), dt_to.isoformat()


# ---------------------------------------------------------------- svg shell

def svg_shell(width, height, body, extra_css=""):
    css = style_block(
        font_face_css("basic-regular", "StatMono", 400),
        font_face_css("basic-bold", "StatMonoBold", 700),
    )
    css += (
        "text{font-family:'StatMono',monospace;}"
        ".b{font-family:'StatMonoBold',monospace;}"
        f"{extra_css}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">'
        f'<defs><style>{css}</style></defs>'
        f'<rect width="100%" height="100%" fill="none"/>'
        f'{body}'
        f'</svg>'
    )


# ------------------------------------------------------------- stats.svg

def render_hero(cal: dict) -> str:
    total = cal["totalContributions"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    # weekly sums, most recent 26 weeks, for the sparkline
    weeks = cal["weeks"][-26:]
    week_sums = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_w = max(week_sums) if week_sums else 1

    width, height = 480, 160
    chart_x, chart_y, chart_w, chart_h = 24, 90, 432, 50
    bar_gap = 3
    bar_w = (chart_w - bar_gap * (len(week_sums) - 1)) / max(1, len(week_sums))

    bars = []
    for i, wsum in enumerate(week_sums):
        bh = 0 if max_w == 0 else round((wsum / max_w) * chart_h)
        x = chart_x + i * (bar_w + bar_gap)
        y = chart_y + chart_h - bh
        bars.append(f'<rect x="{x:.1f}" y="{y}" width="{bar_w:.1f}" height="{max(bh,1)}" '
                     f'rx="1" fill="#3fb950" opacity="{0.35 + 0.65 * (wsum/max_w if max_w else 0):.2f}"/>')

    body = (
        f'<text x="24" y="40" class="b" font-size="15" fill="#8b949e">contributions, past year</text>'
        f'<text x="24" y="75" class="b" font-size="40" fill="#c9d1d9">{total:,}</text>'
        f'{"".join(bars)}'
        f'<text x="24" y="{chart_y+chart_h+18}" font-size="11" fill="#6e7681">26-week trend, weekly totals</text>'
    )
    return svg_shell(width, height, body)


# ------------------------------------------------------------ streak.svg

def render_streak(cal: dict) -> str:
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    def streaks():
        runs, cur = [], []
        for d in days:
            if d["contributionCount"] > 0:
                cur.append(d)
            else:
                if cur:
                    runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        return runs

    runs = streaks()
    longest = max(runs, key=len) if runs else []

    # current streak: walk backward from the most recent day
    current = []
    for d in reversed(days):
        if d["contributionCount"] > 0:
            current.append(d)
        else:
            break
    current.reverse()

    def fmt_range(run):
        if not run:
            return "—"
        a = datetime.strptime(run[0]["date"], "%Y-%m-%d").strftime("%b %-d")
        b = datetime.strptime(run[-1]["date"], "%Y-%m-%d").strftime("%b %-d")
        return f"{a} – {b}" if a != b else a

    width, height = 480, 140
    body = (
        f'<text x="24" y="34" class="b" font-size="14" fill="#8b949e">current streak</text>'
        f'<text x="24" y="66" class="b" font-size="34" fill="#c9d1d9">{len(current)} days</text>'
        f'<text x="24" y="86" font-size="11" fill="#6e7681">{fmt_range(current)}</text>'

        f'<text x="256" y="34" class="b" font-size="14" fill="#8b949e">longest streak</text>'
        f'<text x="256" y="66" class="b" font-size="34" fill="#c9d1d9">{len(longest)} days</text>'
        f'<text x="256" y="86" font-size="11" fill="#6e7681">{fmt_range(longest)}</text>'

        f'<line x1="232" y1="20" x2="232" y2="100" stroke="#30363d" stroke-width="1"/>'
    )
    return svg_shell(width, height, body)


# -------------------------------------------------------------- langs.svg

def render_langs(repos: list) -> str:
    bytes_by_lang: dict[str, dict] = {}
    repo_count_by_lang: dict[str, int] = {}

    for r in repos:
        seen_in_repo = set()
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#8b949e"
            size = edge["size"]
            entry = bytes_by_lang.setdefault(name, {"bytes": 0, "color": color})
            entry["bytes"] += size
            if name not in seen_in_repo:
                repo_count_by_lang[name] = repo_count_by_lang.get(name, 0) + 1
                seen_in_repo.add(name)

    total_bytes = sum(v["bytes"] for v in bytes_by_lang.values()) or 1
    by_bytes = sorted(bytes_by_lang.items(), key=lambda kv: -kv[1]["bytes"])[:6]
    by_repos = sorted(repo_count_by_lang.items(), key=lambda kv: -kv[1])[:6]

    width, height = 480, 260
    body_parts = [
        '<text x="24" y="30" class="b" font-size="14" fill="#8b949e">top languages, by bytes</text>'
    ]
    y = 52
    bar_x, bar_max_w = 140, 260
    for name, info in by_bytes:
        pct = info["bytes"] / total_bytes * 100
        w = round(bar_max_w * (info["bytes"] / by_bytes[0][1]["bytes"]))
        body_parts.append(
            f'<text x="24" y="{y}" font-size="12" fill="#c9d1d9">{name}</text>'
            f'<rect x="{bar_x}" y="{y-10}" width="{w}" height="10" rx="2" fill="{info["color"]}"/>'
            f'<text x="{bar_x+bar_max_w+10}" y="{y}" font-size="11" fill="#6e7681">{pct:.1f}%</text>'
        )
        y += 22

    y += 14
    body_parts.append(
        f'<text x="24" y="{y}" class="b" font-size="14" fill="#8b949e">top languages, by repo count</text>'
    )
    y += 22
    max_repo_ct = by_repos[0][1] if by_repos else 1
    for name, ct in by_repos:
        w = round(bar_max_w * (ct / max_repo_ct))
        color = bytes_by_lang.get(name, {}).get("color", "#8b949e")
        body_parts.append(
            f'<text x="24" y="{y}" font-size="12" fill="#c9d1d9">{name}</text>'
            f'<rect x="{bar_x}" y="{y-10}" width="{w}" height="10" rx="2" fill="{color}"/>'
            f'<text x="{bar_x+bar_max_w+10}" y="{y}" font-size="11" fill="#6e7681">{ct} repo{"s" if ct != 1 else ""}</text>'
        )
        y += 22

    return svg_shell(width, max(height, y + 10), "".join(body_parts))


# --------------------------------------------------------------- year.svg

def render_year(cal: dict) -> str:
    """One character per day, using the portrait's own ramp — column chart
    logic applied to a calendar grid instead of a line, since daily counts
    are sparse/discrete (see README.md 'pick the right chart type')."""
    weeks = cal["weeks"]
    counts = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    max_c = max(counts) if counts else 1

    # bucket into the same 13-level ramp the portrait uses, skipping the
    # blank leading char for any day with contributions
    def level_char(c):
        if c == 0:
            return "."
        n = len(RAMP) - 2  # reserve index 0 (blank) for zero days
        idx = 1 + min(n - 1, int((c / max_c) * n))
        return RAMP[idx]

    cell = 11
    gap = 2
    width = 24 + len(weeks) * (cell + gap)
    height = 24 + 7 * (cell + gap) + 20

    cells = []
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            ch = level_char(d["contributionCount"])
            x = 24 + wi * (cell + gap)
            y = 16 + di * (cell + gap)
            fill = "#161b22" if d["contributionCount"] == 0 else "#3fb950"
            opacity = 0.15 if d["contributionCount"] == 0 else min(1.0, 0.3 + d["contributionCount"] / max_c * 0.7)
            cells.append(
                f'<text x="{x}" y="{y+cell-2}" font-size="{cell}" fill="{fill}" '
                f'opacity="{opacity:.2f}">{ch}</text>'
            )

    body = (
        f'<text x="24" y="{height-6}" font-size="11" fill="#6e7681">'
        f'{cal["totalContributions"]:,} contributions in the last year</text>'
        f'{"".join(cells)}'
    )
    return svg_shell(width, height, body)


# ------------------------------------------------------------------ main

def main():
    token = os.environ.get("GITHUB_TOKEN")
    login = os.environ.get("GH_LOGIN")
    if not token or not login:
        print("GITHUB_TOKEN and GH_LOGIN must be set", file=sys.stderr)
        sys.exit(1)

    dt_from, dt_to = pinned_window()
    print(f"fetching contributions {dt_from} -> {dt_to} for {login}", file=sys.stderr)
    data = gql(token, login, dt_from, dt_to)

    cal = data["contributionsCollection"]["contributionCalendar"]
    repos = data["repositories"]["nodes"]

    outputs = {
        "stats.svg": render_hero(cal),
        "streak.svg": render_streak(cal),
        "langs.svg": render_langs(repos),
        "year.svg": render_year(cal),
    }
    for fname, svg in outputs.items():
        with open(fname, "w") as f:
            f.write(svg)
        print(f"wrote {fname}", file=sys.stderr)


if __name__ == "__main__":
    main()
