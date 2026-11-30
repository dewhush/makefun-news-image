[![make.fun](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/dewhush/makefun-news-image/rank.svg)](https://make.fun/bounty/news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/dewhush/makefun-news-image/reward.svg)](https://make.fun/bounty/news-image-20261129)

Entry for the make.fun bounty: https://make.fun/bounty/news-image-20261129

# World in One Image — make.fun bounty entry

Entry for the make.fun bounty **"Sum up 29 November's world news in one image"**
($100, 50 paid places). One program, one image: a polished news-poster
infographic rendered entirely with the Python standard library.

## Run

```bash
python3 main.py     # writes ./news.png next to main.py
```

Requirements: Python 3.8+ only. No third-party packages, no network access,
no input files. The PNG is encoded by hand (`zlib` + `struct` + CRC32) and
all drawing (rectangles, circles, lines, icons, text) is done on an RGB
pixel buffer with a built-in 5x7 bitmap font.

## Output spec

| Property   | Value                          |
|------------|--------------------------------|
| File       | `news.png`                     |
| Format     | PNG, RGB8                      |
| Dimensions | 1280 x 1600 px (4:5 portrait)  |
| Size       | well under the 2 MB limit      |
| Determinism| byte-identical on every re-run |

## ⚠️ Swap in real headlines before submitting

The six items baked into `main.py` are **clearly-marked placeholder samples**
(each headline starts with "Sample:"). They exist only to exercise the layout
and are **not real news**. Before submission:

1. Open `main.py` and find the `EDITABLE DATA` block at the top.
2. Replace every entry in `NEWS_ITEMS` with **verified 29 November 2026
   world news** — real headline + a short factual caption (who / what / where
   + one key number). Keep headlines ≤ ~42 characters and captions ≤ ~90
   characters so they fit the cards; the renderer wraps and truncates safely.
3. Categories: `ECONOMY`, `CLIMATE`, `TECHNOLOGY`, `HEALTH`, `SPACE`,
   `SPORT`, `POLITICS`, `CULTURE` (each has its own accent colour + icon
   drawn from primitives). Any other category string still works and falls
   back to a globe icon.
4. Update `TICKER`, `EDITION_DATE`, and the footer "SOURCES:" line in
   `render()` with the real edition text and source names.
5. Re-run `python3 main.py` and eyeball `news.png` before submitting.

## Layout

- Navy gradient poster, red top rule, gold date/edition line
- Centred masthead with rule-flanked subtitle and a globe badge
- 2 x 3 grid of white news cards: number badge, category pill, primitive
  icon (chart, sun, chip, cross, rocket, ball, building, star), bold
  wrapped headline, accent divider, muted caption
- Red "LATEST" ticker bar + footer

## Determinism check

```bash
python3 main.py && sha256sum news.png
python3 main.py && sha256sum news.png   # identical hash
```
