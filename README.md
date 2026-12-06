[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/hanhan8866/makefun-news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/hanhan8866/makefun-news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

# The World Edition — Saturday, 5 December 2026

A deterministic 1024 × 1024 world news front page for make.fun's Dec 5 bounty.
The default render contains 28 stories and six illustrations. The newspaper
leads with the Fujian tunnel fire and shows the Gambian marble ballot beside
the election headline. All illustrations are drawn by the renderer.

The dated reporting, exact headlines, and timing notes are in
[SOURCE-LEDGER.md](SOURCE-LEDGER.md).

## Render

Use Python 3.13. The renderer uses the standard library and the bundled
glyph atlas. It needs no fonts, packages, credentials, or network access.

```sh
MAKEFUN_OUTPUT_DIR=out python3.13 main.py
```

The script writes `entry.png` under the supplied output directory. With no
`MAKEFUN_OUTPUT_DIR`, it writes `/output/entry.png`.

The comparison layouts can be reproduced from the same code:

```sh
MAKEFUN_OUTPUT_DIR=out-23 python3.13 main.py --stories 23 --pictures 6
MAKEFUN_OUTPUT_DIR=out-28-9 python3.13 main.py --stories 28 --pictures 9
```

## Rebuild the atlas

```sh
python3.13 tools/build_atlas.py
```

The atlas builder uses only the standard library. It reads the bundled
grayscale glyph masks rasterized from DejaVu fonts and packs the glyphs
used by the layouts. The font attribution is in `fonts/DEJAVU-LICENSE.txt`.
The generator errors on missing glyphs and the renderer errors on horizontal
text overflow.

## Thumbnail check

Three fresh AI readers viewed each comparison edition once at 512 × 512
without zoom. All three readers in each group identified the date, lead,
and ballot illustration in context and correctly read all six sampled
briefs. The two lowest populated rows were represented in the stretch
edition samples. In the nine-picture trial, all three readers recognized
the football pitch, but inferred both the barrel and the landslide scene
from the text. The six-picture edition is the default.
