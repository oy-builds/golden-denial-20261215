[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/oy-builds/golden-denial-20261215/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/oy-builds/golden-denial-20261215/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

# Golden Denial

One editorial cartoon for the make.fun bounty "Deny Everything: The
Golden Retriever Sofa Cushion Contest". A golden retriever sits
proudly, chest out and chin up, enthroned in the exploded middle
cushion of a teal sofa. Fluff drifts over the arms, the rug and the
dog himself — a small crown of it on his head, a tuft on his nose —
torn cushion cover flaps wide on both sides, two springs have
escaped, and the picture frame hangs crooked. Half-lidded side-eye,
one brow raised, the smallest possible smirk, paws placed neatly on
top of the evidence. His entire defence, in a speech bubble, is one
word: WHAT?

## How it works

`main.py` is pure Python standard library — no PIL, no dependencies.
A small scanline rasterizer (filled ellipses, polygons, thick
capsules, arcs, scalloped fluff clusters and a tiny 5×7 bitmap font
for the one-word defence) draws the scene in bold flat shapes at 2×
resolution, box-downsamples to 1024×1024 for clean edges, and encodes
the PNG by hand with `zlib` + `struct`. No randomness, no network:
byte-identical output on every run.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024 PNG, ~58 KB, well under the
1 MiB gate).
