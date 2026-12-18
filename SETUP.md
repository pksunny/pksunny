# Maintain your GitHub profile grid

The public profile lives in the existing `pksunny/pksunny` repository. Edit a fresh checkout rather than an older ZIP export. `README.md` and `generated/` are generated; change `profile.json` and `scripts/generate.py` instead, then regenerate.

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
