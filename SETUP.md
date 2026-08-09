# setup

Everything in this repo is already wired to your username (`malikahmi`) via
`github.repository_owner` in the workflow — you shouldn't need to edit any
script. Steps below get it live.

## 0. create the repo (has to match your username exactly)

```bash
gh repo create malikahmi --public --clone
cd malikahmi
```

Copy every file from this package into that folder (`scripts/`, `fonts/`,
`headings/`, `.github/`, `README.md`, `requirements.txt`), then:

```bash
git add -A
git commit -m "init: self-generating profile"
git push
```

At this point the stats side is already live once the Action runs — see
step 3. The portrait needs a photo from you first — step 1.

## 1. take the photo

Per the doc this whole pipeline is built from: **the photo decides
everything**. No parameter tuning rescues a bad input.

- side light — a window at ~45°, everything else off. One side of the
  face lit, the other in shadow. Flat frontal light = a uniform mid-tone
  and the face renders as a hole.
- fill the frame — crop chin to just above the hair. At 90 columns, a
  face occupying 30% of the frame only gets ~30 characters across.
- 1200px+ crop. A 320px headshot loses glasses frames and other thin
  features to downscaling.
- plain background. Don't wear black against a dark wall.
- slight angle, not dead-on — gives the nose/jaw a shadow edge.

## 2. generate the portrait (run locally, not in CI)

```bash
pip install -r requirements.txt
python3 scripts/generate_portrait.py path/to/your-photo.jpg -o portrait.svg
```

First run downloads a ~176MB background-removal model (cached after that).
Preview the result — open `portrait.svg` in a browser to see it type in.
If the face looks flat, it's almost always the light, not the parameters.

Commit `portrait.svg` once you're happy with it:

```bash
git add portrait.svg
git commit -m "add ascii portrait"
git push
```

## 3. let the Action generate your stats

Nothing to configure — `refresh-stats.yml` uses the built-in
`GITHUB_TOKEN`, no personal access token needed. It runs nightly at 05:17
UTC and on manual dispatch. To trigger the first run immediately instead
of waiting:

```bash
gh workflow run "refresh stats"
```

Or from the repo's Actions tab → "refresh stats" → "Run workflow".

This produces `stats.svg`, `streak.svg`, `langs.svg`, `year.svg` at the
repo root and commits them only if the content actually changed.

## 4. force GitHub to pick up the profile

A newly created profile README is sometimes cached. If it doesn't show up
on your profile page after step 3 completes, open `README.md` through the
GitHub web UI and save it once (no changes needed) to force a refresh.

## notes specific to your setup

- **Two Reddit/agency voices, one profile:** this README stays neutral —
  practitioner tone, no agency pitch — since it's a technical surface,
  not a growth channel. If you want an eCeez link in here, a single line
  under the `<sub>` footer is enough; keep it out of the blockquote lede.
- **Pinned repos and bio** still have to be set manually in the GitHub
  UI — no API/CLI path exists for either, this doc's own gotchas list
  flags that explicitly.
- If you ever add a second heading (e.g. a "clients" or "writing"
  section), regenerate with `generate_heading.py` rather than hand-editing
  SVGs — keeps the advance-width math consistent across all of them.

## verifying before you push

Test markdown against GitHub's own sanitizer before committing changes to
`README.md`:

```bash
curl -s -X POST https://api.github.com/markdown \
  -H "Content-Type: application/json" \
  -d "$(python3 -c 'import json;print(json.dumps({"text": open("README.md").read(), "mode":"markdown"}))')"
```

Anything that disappears from the output was stripped — usually `<style>`,
`class=`, or an inline `<svg>` that should be an `<img>` instead.
