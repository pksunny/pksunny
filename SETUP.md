# Maintain your GitHub profile grid

The public profile lives in the existing `pksunny/pksunny` repository. Edit a fresh checkout rather than an older ZIP export. `README.md`, `PROFILE_TEXT.md` and `generated/` are generated; change `profile.json` and `scripts/generate.py` instead, then regenerate.

## Render and validate locally

Requires Node.js 22+, Python 3.11+, Pillow and DejaVu Sans fonts. The fonts' default directory is the Ubuntu package location. Set `PROFILE_FONT_DIR` to the directory containing `DejaVuSans.ttf`, `DejaVuSans-Bold.ttf` and `DejaVuSansMono.ttf` on other systems.

```sh
python3 -m pip install -r scripts/requirements.txt
python3 scripts/generate.py
python3 scripts/validate.py
node --test scripts/sync.test.mjs
```

The workflow keeps the last good contribution calendar on partial API failures and labels it as stale. Public API requests still refresh the other counts. Both streaks use UTC calendar dates; today does not end a streak before the UTC day is over. Daily triggers do not regenerate the hero GIFs. An optional `PROFILE_STATS_TOKEN` GitHub Actions secret enables access to the calendar if the default token cannot read it. No private repository names are written; the aggregate calendar follows API visibility.

GitHub renders the display as native clickable image cards, not as embedded web UI. Text alternatives remain available, and low-motion devices receive static art. GitHub itself controls the surrounding sidebar, pinned repos, activity widget, Markdown layout and accessibility UI.

## Update content safely

Keep exact store titles and platform destinations in `profile.json`. Set `androidAvailable` false for unavailable listings; it is then omitted from the Play count. Multiple listings for the same app remain a single product in the source data. Google Play tiers are public storefront tiers rather than totals attributable to this profile. Each Apple listing has its own title field. The profile’s dropdown lists course completions by issuer and links the public verifiers where present.

Desktop uses a native-resolution portrait GIF with a complete first frame. Narrow viewports select a compact native SVG portrait; static variants support reduced-motion settings on both layouts. SVG connections and grid washes are finite and decorative, never a substitute for visible professional text. The linked text profile provides the portfolio in plain Markdown.

The validator checks each rendered local file, store anchors and exact catalog destinations, URL policy, SVG safety and bounds, claim exclusions, accessible fallback, theme variants and raster frame quality. Verify public store URL status and profile rendering separately when publishing.
