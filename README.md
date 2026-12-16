# Sofa Fluff Denial

[![make.fun](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/moraclem/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/moraclem/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Bounty: https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1

An editorial-cartoon scene drawn entirely in code: a golden retriever sits
upright and proud in a sea of exploded cushion stuffing, one paw raised in
a shrug, eyes slid sideways, a puff of fluff stuck on his head, insisting
"IT WAS LIKE THAT WHEN I GOT HERE." Behind him the teal sofa's right cushion
is torn open and still erupting; the left cushion sits intact for contrast,
and the picture frame hangs crooked.

## How it works

`main.py` is pure Python 3 standard library — no Pillow, no assets, no
network. It rasterises the scene with its own scanline fills (ellipses,
polygons, rounded rectangles, thick lines and arcs) at 2x resolution,
box-downsamples for anti-aliasing, and encodes the PNG by hand with
`zlib`/`struct`, including a tiny built-in bitmap font for the speech
bubble. The output is deterministic: identical bytes on every run.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py out.png    # or pass a path for local testing
```
