# Deploy your MH profile cards

Designed for the existing public `pksunny/pksunny` profile repository. Do not create a second profile repository. Back up your existing README first. The supplied CV is not bundled or published; the pixel portrait is derived from your supplied photo.

## 1. Install

Clone the existing repository with Git, unzip this package elsewhere, and copy its contents (including hidden `.github`) into the cloned repository. Preserve any existing unrelated files/workflows. On Windows, enable hidden files when copying. Review `profile.json` and the generated README before committing. Node.js 22+ is only needed if regenerating locally; no npm packages are required.

```bash
git clone https://github.com/pksunny/pksunny.git
cd pksunny
# Back up existing README outside this directory, then copy package contents here.
node scripts/generate.mjs
node scripts/validate.mjs
git status
git add README.md profile.json assets generated scripts .github/workflows/profile-cards.yml SETUP.md
git commit -m "Redesign profile with MH engineering cards"
git push
```

## 2. Enable daily refresh

Go to https://github.com/pksunny/pksunny/actions and choose **Profile cards → Run workflow** if the initial push does not trigger it. The workflow also runs daily at 03:23 UTC (08:23 Pakistan time), subject to GitHub scheduling delays. It commits regenerated assets only after a successful REST sync. If write access is blocked, inspect repository Settings → Actions → General → Workflow permissions and branch protection. The workflow needs permission to push to the default branch. A failed REST request leaves the previous committed cards intact.

The included initial snapshot contains only repository and follower counts seen on the public profile on 2026-12-16. The other fields remain unavailable until the API returns them. The default workflow token may not have permission to read the contribution calendar. If that happens, REST statistics still update. An optional `PROFILE_STATS_TOKEN` Actions secret (a personal access token with the least access needed for the GraphQL query) can enable the calendar. Never paste a token into the README, source files, or chat. The calendar is an aggregate of what GitHub returns, which can include anonymized private contributions depending on settings/token. Only enable that token if you are comfortable publishing the aggregate counts. No private repository names are collected. Public stars sum owned non-fork repositories.

## 3. Edit

Edit `profile.json` to update project links, credentials, experience and social links. Design, fixed headlines, evidence metrics, and theme palettes live in `scripts/generate.mjs`. Run the generator and validator after edits. The 40×40 grayscale portrait grid is already included, so no image-processing package is required. To replace the portrait, supply a new 1600-value grayscale grid (0–255), arranged row-major, in `assets/portrait-grid.json`. The raw photo is not bundled; the generated pixel portrait itself will be public.

## Notes

- The README uses GitHub-compatible `<picture>` and native Markdown links. External images contain no JavaScript or external requests. CSS animations are progressive enhancement; a static frame remains readable. Actual GitHub image sanitization, theme selection, caching and animation playback must be tested on the published profile.
- Dark/light palettes are approximated from the portfolio screenshot, not extracted from CSS.
- The CV states 3.5+ years documented experience; the website states 4.5+ years. The cards deliberately use the CV figure. Twelve distinct apps are listed in the CV, rather than the website's 13+ claim. Reported download and performance figures are not independently audited. The old README's +45% user-engagement claim is omitted because it is not supported by the supplied CV.
- All 12 Google Play and two Apple App Store links were extracted directly from the CV's hyperlink annotations; credential and social links were taken from your supplied text. Individual destinations were not independently checked for availability. Google Digital Unlocked details remain pending; no invented credential URL.
- No external hosted statistics services or paid hosting required. The scheduled workflow depends on GitHub Actions and API access. Preview images are static visual exports; they omit the native Markdown project table, credential details and contact links visible on GitHub.
