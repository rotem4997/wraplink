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
- PHerc0139, version 0.2: w023 to w033, the eleven published wraps inward of the ones used before that had not been touched, and the middle 680 slices of the height they share. Rules and code (commit b5e572d) were fixed before.
- PHerc1667, version 0.2, same commit: w028 to w033 at one quarter and three quarters of the height they share (full-size z 12576 to 15296 and 28072 to 30792), seed 11 only.
- Seeds 11, 12 and 13, the settings in [fit_config.py](../examples/fit_config.py), and every threshold.

The rules were kept in our own files, not published in advance.

PHerc1667 has no published umbilicus, so it was computed from the normals. The same method gives points 17 to 97 level-2 voxels from the published umbilicus of PHerc0139.

The code changed once more after the w023 to w033 test: the second vote of every piece, no hint points on rims or where pieces touch, a faster solver with the same answers, and the warnings. These were developed on w036 to w049 and looked at on w023 to w033, so the final 0.2 as a whole has had no clean test. What changed in numbers, one winding per piece without a fit, share right:

| window, full-size z | one vote | with the second vote |
|---|---|---|
| w036 to w049, 10800 to 13520 | 90.4% | 91.5% |
| w036 to w049, 15500 to 18220 | 95.3% | 96.6% |
| w036 to w049, 23200 to 25920 | 85.7% | 88.3% |
| w036 to w049, whole height 9200 to 28200 | 93.4% | 94.2% |
| w023 to w033, 15340 to 18060 | 95.1% | 95.5% |
| w023 to w033, whole height 4300 to 29100 | 92.0% | 92.5% |
| PHerc1667 w028 to w033, whole height 6200 to 37100 | 82.9% | 83.3% |

## Villa's last step

Villa ends a fit by pulling the sheets onto whole windings (`loss_start_patch_dt`). The tests in the README's first two tables were run without it. With it on for the last 200 steps, share right and share of points within 0.15 of a whole winding (chance is 30%), one run each:

| fit | w036 to w049, seed 11 | w023 to w033, seed 11 |
|---|---|---|
| step off | 80%, 15% | 92%, 6% |
| on, hints as in 0.1.0, Villa's settings | 43%, 30% | 86%, 49% |
| on, same hints, `loss_weight_unattached_pcl_dt` 0 | 80%, 50% | 92%, 70% |
| on, hints of 0.2, Villa's settings | DEV1 | 92%, 76% |

The second and third row continue a finished fit by 200 steps, the last row is a whole fit. Seed 12 on w023 to w033 gave 92%, 75% as well.

This took two attempts. First only points on rims and islands were left out. That was enough on w036 to w049, but on w023 to w033 with seed 12 the fit fell to 53%: 94 of 3,231 pairs were still loose. They lay where two pieces touch, and there Villa, which ties points to pieces by position, had taken the other piece. Now points keep 24 full-size voxels away from any other piece, measured across the sheet. On both windows Villa's own code then counts no loose pair.

On w043 to w049, 15468 to 18188 (seed 11, whole fits, hints as in 0.1.0): 90% without the step, 48% with it at Villa's settings, 89% with `loss_weight_unattached_pcl_dt` 0. There the points inside the pieces came to lie within 0.15 of a whole winding for 69% (7% before). Outside the pieces it stayed at 32 to 34%, which is chance.

## The two PHerc1667 windows

| full-size z | fit without hints | with hints | winding per piece, no fit | the same, final 0.2 |
|---|---|---|---|---|
| 12576 to 15296 | 32% | 53% | 90% | 99% |
| 28072 to 30792 | 18% | 40% | 41% | 44% |

The fit is scored on the whole published wraps, the winding per piece only on the pieces, and OneSheet cut away much of this scroll. In the upper window most wraps end up split between two neighbouring numbers.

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
