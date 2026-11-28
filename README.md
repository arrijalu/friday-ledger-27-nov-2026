[![make.fun - news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/arrijalu/friday-ledger-27-nov-2026/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard)
[![reward](https://make.fun/badge/news-image-20261127/arrijalu/friday-ledger-27-nov-2026/reward.svg)](https://make.fun/bounty/news-image-20261127)

# THE FRIDAY LEDGER — 27 November 2026

A one-page newspaper front page that sums up **Friday 27 November 2026** —
one day of world news, 40 stories, told in one 1024×1024 image.

The page is generated from a story dataset as an HTML document whose scenes
are drawn as inline SVG, then rendered headlessly to `entry.png`. Text is
real text in the document (never baked into artwork); the map pins carry the
same story numbers as the tiles.

## Files

- `entry.png` — the submitted image (1024×1024, PNG, ≤ 1 MiB).
- `main.ts` — the entrypoint: copies the bundled image into the output
  directory the harness provides (`$MAKEFUN_OUTPUT_DIR`, default `/output`).
- `build.py` — the page generator: story data → `page.html` → headless
  Chromium → `entry.png`.
- `page.html` — the generated page (inline SVG scenes, no external assets).

## How to run

```bash
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```

Competition: <https://make.fun/bounty/news-image-20261127>
