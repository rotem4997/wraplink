# How it was measured

## The measure

A fit gives every point a winding. Each published wrap is sampled every 80 full-size voxels, turns are taken off by the point's own angle, and the wrap's sheet number is subtracted. A perfect fit gives the same number everywhere. The score is the largest share of points within one window that is one winding wide.

So a point counts only if it is on the right sheet and all sheets have the right distance. Squeezing windings together, which raises softer measures, lowers this one. The whole published wrap is scored, also the parts OneSheet cut away.

[runs.json](../results/runs.json) has four numbers per run:

- `absolute`: the measure above.
- `own_sheet`: share nearest to its own sheet's median.
- `sheet`: share within one winding of its own sheet's best place. Squeezing can raise it.
- `step`: average winding spacing; 1 is right.

## The answer keys

- **PHerc0139:** AndreasHad's sheet numbers, made without any published trace. They cover 99% or more of the points.
- **PHerc1667:** the numbers of the published wraps. As a check, the sheets between neighbouring wraps were counted with the Lasagna density. 39 to 64% of the counts were near one, against 71 to 82% on PHerc0139 w051 to w055. The weakest pair is w029 to w030.

## What was fixed first

The rules for each test were written down before any fit there:

- PHerc0139: the next six wraps outward of the ones used for development, w050 to w055, and the 680 slices at the middle of the height that all six share. The window turned out to be an easy one, with large pieces and only 22 cuts.
- PHerc1667: the first six consecutive wraps that OneSheet accepts, w028 to w033, and again the middle 680 slices. OneSheet refused w035 to w041 because the normals did not fit them.
- Seeds 11, 12 and 13, the settings in [fit_config.py](../examples/fit_config.py), and every threshold.

The rules were kept in our own files, not published in advance.

PHerc1667 has no published umbilicus, so it was computed from the normals. The same method gives points 17 to 97 level-2 voxels from the published umbilicus of PHerc0139.

## Is the answer leaking into the hints?

- The code reads positions only.
- Adding a random whole turn to every piece, as if nothing was known about which wrap it came from, left every hint the same.
- In the development windows the first version of the hints was also scored without a fit, one winding per piece. Shuffling the hint values between pairs dropped that score from 54, 96 and 48% to 35, 37 and 41%.

## The released code

The tests above were run with research scripts. The code here is a clean rewrite, and it was checked through the commands in the README. One seed each, with hints, right sheet and right spacing:

| window | test | released code |
|---|---|---|
| PHerc0139 w050 to w055 | 93% | 93% |
| PHerc0139 development 1 | 68% | 68% |
| PHerc0139 development 3 | 69% | 72% |
| PHerc1667 w028 to w033 | 72% | 77% |

The 77% does not replace the 72%, which is the result under the rules fixed beforehand. On PHerc1667 the released path differs in two ways: the centre line is fitted to the window alone, and OneSheet's pieces go in as they are, without a further cell being trimmed from their border. Without hints, two runs along this path gave 53% and 51% (seeds 11 and 12), a little higher than the 46% of the test. The third was not finished, so this is one run with hints against two without, not a full before and after.

## Repeat the PHerc1667 test

You need a checkout of [OneSheet](https://github.com/praysimanjuntak/onesheet), and [Villa](https://github.com/ScrollPrize/villa) with `spiral-fitting` and `vc_object_store` working.

~~~bash
# published wraps, cut by OneSheet (OneSheet's author reports that its cutter missed his own bar on this scroll: it throws away too much)
(cd onesheet && uv run --frozen python ../wraplink/bench/prepare_1667.py . ../test)
cd test
cp ../wraplink/examples/inputs-PHerc1667.json inputs.json
wraplink download PHerc1667 lasagna --z 20324 23044
wraplink umbilicus lasagna/*.lasagna.json --z 20324 23044 --out umbilicus.json
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json
# load pieces and hints and fit as in the README; leave the hints out for the comparison
python ../wraplink/bench/score.py path/to/villa out/*/checkpoint_fitted.ckpt umbilicus.json wraps
~~~

One fit takes 15 to 30 minutes on one core.
