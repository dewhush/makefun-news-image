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

## Headlines (verified 29 November 2026, checked 30 Nov 2026)

1. ECONOMY — Black Friday online sales hit $13.1B (Washington Post via NXplace Evening Edition 29 Nov; Cyber Monday forecast record $15.1B, Adobe Analytics)
2. CLIMATE — El Nino floods swamp Ecuador, Peru (AP via weather.com, published 2026-11-29; 34 dead in Ecuador since late August)
3. TECHNOLOGY — Congress to press Nvidia CEO on AI chips (NBC News 29 Nov / CNN via The True Story; Jensen Huang House questioning Tuesday)
4. HEALTH — Ebola deaths pass 6,000 in DR Congo (Al Jazeera 29 Nov via NXplace; 6,025 dead, 12,254 infections)
5. SPACE — First Pakistan astronaut returns to Earth (Deccan Herald / Gulf News via The True Story; Zeeshan Ali, China space station)
6. SPORT — Man City held by Arsenal after VAR row (Sky Sports 29 Nov via NXplace)

Re-run `python3 main.py` and eyeball `news.png` before submitting.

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
