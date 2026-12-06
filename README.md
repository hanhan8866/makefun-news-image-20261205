# The World Edition — Saturday, 5 December 2026

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/hanhan8866/makefun-news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/hanhan8866/makefun-news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

A one-page world news front page for 5 December 2026, built for make.fun's
`news-image-20261205` bounty. The entry is a program: `main.py` (Python 3.13,
standard library only) draws the whole page and writes it to
`$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png`).

## The day's news

1. **China tunnel fire toll rises to 26** — a truck caught fire in Ningde, Fujian.
2. **Pakistan concludes Reko Diq rescue** — officials say over 1,000 employees
   were evacuated.
3. **The Gambia votes for president** — voters cast marbles as Adama Barrow
   seeks a third term. (No verified official result was available at the
   time of writing, so no winner is claimed.)
4. **Russian strikes kill at least 12 in Ukraine** — Kyiv and the Kaniv dam were
   targeted.
5. **MI6 chief urges independent AI testing** — at the Doha Forum in Qatar.

## Design

Ivory paper, near-black ink, one cobalt-blue accent used only as a vertical
band behind the Gambia voting drum. The lead story (Fujian) gets the largest
type; urgency comes from size, not red. The Gambia illustration is drawn in
code: a neutral metal drum (the real voting drum is metal; drum colour stands
for the candidate, so the drum stays neutral) with its short tube on top and
a glass marble above the tube opening — the marble is the ballot.

## How it is rendered

Text is drawn from a pre-rendered glyph atlas
(`fonts/front-page-atlas.json.zlib`): the glyphs were rasterised at build
time from DejaVu fonts (a freely licensed font family) and packed into one
grayscale bitmap. The atlas holds rendered glyphs, not font software, so no
font files are distributed. `tools/build_atlas.py` is the build-time
generator (needs Pillow; it is not used at runtime). The illustration, rules
and layout are drawn in code; the PNG is encoded with the standard library
only, so two runs write identical bytes.

Run it locally:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
