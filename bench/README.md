# Repeat our numbers from the public data

These scripts download; nothing is copied into this repository. They are not part of the installed tool, and wraplink reads none of the answers.

| script | what it does | runs in |
|---|---|---|
| `prepare_1667.py`, `prepare_0139.py` | get the published wraps and cut them with OneSheet | OneSheet |
| `prepare_paris4.py` | gets OneSheet's own pieces of the unchecked PHercParis4 traces | OneSheet |
| `keys.py` | points with a known winding: published wraps of PHerc0139 by AndreasHad's sheet numbers, or checked patches of PHercParis4 by the organisers' fit | wraplink |
| `choose_paris4.py` | keeps the pieces and hints of some windings only, as in our PHercParis4 fits | wraplink |
| `score_numbers.py` | scores `--numbers` on PHerc0139, without a fit | wraplink |
| `score.py`, `score_points.py` | score a fit: by the numbers of the published wraps, or by the points of `keys.py` | Villa's spiral-fitting |

You need checkouts of [OneSheet](https://github.com/praysimanjuntak/onesheet) and [Villa](https://github.com/ScrollPrize/villa), and for PHerc0139 also of [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled) (about 600 MB). PHerc1667 is described in [docs/tests.md](../docs/tests.md#repeat-the-pherc1667-test). The commands start from a folder that holds the checkouts `onesheet`, `villa`, `pherc139-unrolled` and `wraplink`.

## PHerc0139

Wraps w023 to w033, full-size z 15340 to 18060. For the other windows change the wraps and heights.

~~~bash
(cd onesheet && uv run --frozen python ../wraplink/bench/prepare_0139.py . ../t139 23 33)   # up to an hour
cd t139
wraplink download PHerc0139 lasagna --z 15340 18060
wraplink hints pieces/ --inputs inputs.json --z 15340 18060 --piece-scale 4 --out hints.json --numbers numbers.csv
python ../wraplink/bench/score_numbers.py ../pherc139-unrolled numbers.csv umbilicus.json 15340 18060
python ../wraplink/bench/keys.py 0139 ../pherc139-unrolled wraps 15340 18060 points.npz
# load pieces and hints and fit as in the README; leave the hints out for the comparison
python ../wraplink/bench/score_points.py ../villa out/*/checkpoint_fitted.ckpt umbilicus.json points.npz
~~~

Ties can fall either way and the order of the pieces decides them, so a window can come out a little different from the tables, which give the middle of several orders.

## PHercParis4

Windings 15 to 45 of the window of our long fits. `prepare_paris4.py` counts height in 9.6 micron voxels, everything else in full-size ones.

~~~bash
(cd onesheet && uv run --frozen python ../wraplink/bench/prepare_paris4.py . ../tp4 13400 14400)
cd tp4
wraplink download PHercParis4 lasagna --z 53600 57600
python ../wraplink/bench/choose_paris4.py . downloads 53600 57600 54240 56960 15 45   # about 11 GB of memory, 10 minutes
python ../wraplink/bench/keys.py paris4 downloads 54240 56960 15 45 points.npz
# load chosen/ (not pieces/) and hints.json and fit z 54240 to 56960
python ../wraplink/bench/score_points.py ../villa out/*/checkpoint_fitted.ckpt umbilicus.json points.npz
~~~

For that fit change three settings in `examples/fit_config.py`, with and without hints: `model_initial_dr_per_winding` 21, `shell_outer_winding_idx` 48, `dense_grad_mag_factor` 0.25 / 1.16.

## What was checked

On 25 December 2026, with wraplink 0.2.2, on windows used before:

- PHerc0139: the pieces of w029 and w030 come out as ours, byte for byte. Our stored points of w023 to w033 get the same 124,130 sheet numbers. `score_numbers.py` gives 94.4, 97.5 and 90.6% for the three windows of w036 to w049 and 96.2% for w023 to w033, as in the tables, on pieces cut earlier.
- PHercParis4: the same 6,148 pieces, the same 228,192 points, 99.5% of the pieces' area right without a fit in windings 15 to 45, and the 664 pieces of our fits. It writes 36,888 point pairs; our fits had 37,944, from the same functions fed by our own script.
- `score_points.py` gives two stored long fits (w043 to w049, seed 11) their published 73.2 and 87.0%.

No fit was run again for this.

## Whose data

Scans, traces, wraps, checked patches and the fit are the Vesuvius Challenge's, OneSheet's pieces are praysimanjuntak's, the sheet numbers of PHerc0139 are AndreasHad's. All of it is CC BY-NC 4.0. Please credit them if you use it.
