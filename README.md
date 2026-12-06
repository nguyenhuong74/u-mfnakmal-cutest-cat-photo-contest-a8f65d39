# Cutest Cat Photo Contest

[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/nguyenhuong74/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/nguyenhuong74/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

A waving ginger kitten: big glossy amber eyes, a flower tucked by one
ear, a teal collar with a gold bell, one paw raised to show its pink
toe beans, and a ball of yarn at its feet — drawn from scratch in code,
with no external assets.

`main.py` renders the illustration with a small hand-written rasterizer
(ellipses, polygons and stroked Bézier paths, supersampled 2x for
anti-aliasing) and encodes the PNG itself using only the Python
standard library (`zlib` + `struct`). The output is a deterministic
1024x1024 PNG written to `$OUTPUT_DIR/entry.png` (default `/output`).

## Run it

```sh
python3 main.py
```
