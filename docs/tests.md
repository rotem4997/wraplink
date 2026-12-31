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

The code changed once more after the w023 to w033 test: the second vote of every piece, no hint points on rims or where pieces touch, a faster solver with the same answers, and the warnings. These were developed on w036 to w049 and looked at on w023 to w033, so the final 0.2 as a whole has had no clean test on this scroll. What changed in numbers, one winding per piece without a fit, share right:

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

Villa ends a fit by pulling the sheets onto whole windings (`loss_start_patch_dt`). The clean tests and the other heights of PHerc1667 were run without it. With it on for the last 200 steps, share right and share of points within 0.15 of a whole winding (chance is 30%), one run each:

| fit | w036 to w049, seed 11 | w023 to w033, seed 11 |
|---|---|---|
| step off | 80%, 15% | 92%, 6% |
| on, hints as in 0.1.0, Villa's settings | 43%, 30% | 86%, 49% |
| on, same hints, `loss_weight_unattached_pcl_dt` 0 | 80%, 50% | 92%, 70% |
| on, hints of 0.2, Villa's settings | 80%, 50% | 92%, 76% |

The second and third row continue a finished fit by 200 steps, the last row is a whole fit. Seed 12 on w023 to w033 gave 92%, 75% as well.

This took two attempts. First only points on rims and islands were left out. That was enough on w036 to w049, but on w023 to w033 with seed 12 the fit fell to 53%: 94 of 3,231 pairs were still loose. They lay where two pieces touch, and there Villa, which ties points to pieces by position, had taken the other piece. Now points keep 24 full-size voxels away from any other piece, measured across the sheet. On both windows Villa's own code then counts no loose pair, and none on w043 to w049, 23248 to 25968. On PHercParis4, windings 15 to 45, it still counts 96 of the 37,944 pairs of 0.2.1, so keep `loss_weight_unattached_pcl_dt` at 0.

On w043 to w049, 15468 to 18188 (seed 11, whole fits, hints as in 0.1.0): 90% without the step, 48% with it at Villa's settings, 89% with `loss_weight_unattached_pcl_dt` 0. There the points inside the pieces came to lie within 0.15 of a whole winding for 69% (7% before). Outside the pieces it stayed at 32 to 34%, which is chance.

## Villa's full length

The clean test on PHercParis4 is in [results.md](results.md#the-clean-test-on-phercparis4). Its rules were frozen on 24 December 2026 at 21:42 Israel time, when only the public Lasagna rows had been downloaded; the files were built without looking at right or wrong, and the fits ran once on 25 December. Same settings as the PHercParis4 development window below.

First six fits on two development windows of PHerc0139, with hints of 0.2.1 and without. Settings of `fit_config.py`, except three that went back to Villa's defaults: 30,000 steps, learning rate 3e-5, last step from 25,000 on. `loss_weight_unattached_pcl_dt` stayed at 0 in both kinds. Villa at commit ecd2c46, one Tesla T4 per fit, 0.64 to 0.69 hours each. The rules were written down before the first of these fits. Share right, before the last step and at the end:

| window | seed | without hints | with hints |
|---|---|---|---|
| w043 to w049, 23248 to 25968 | 11 | 77.4%, 73.2% | 87.4%, 87.0% |
| w043 to w049, 23248 to 25968 | 12 | 85.3%, 83.7% | 87.6%, 87.3% |
| w036 to w049, 10800 to 13520 | 11 | 40.4%, 41.4% | 81.1%, 81.1% |

At the end 71 to 83% of the points of the fits with hints, and 46 to 77% of those without, lay within 0.15 of a whole winding (chance is 30%). The rule for the last step was that it may cost at most 2 points. With hints it held three times; without hints it failed once (4.2 points).

**PHerc1667.** Four more fits on w028 to w033, full-size z 20324 to 23044, the 123 pieces of the example, 84,769 points of the published wraps; same settings, 0.45 hours each without hints and 0.65 to 0.81 with. Rules written first. Share right before the last step and at the end, seeds 11 and 12: without hints 38.7%, 34.3% and 48.7%, 53.1%; with hints 80.6%, 80.5% and 80.9%, 80.3%.

**PHercParis4.** Four more fits, windings 15 to 45, full-size z 54240 to 56960, 664 pieces, 228,192 points of published turns; 0.6 to 1.2 hours each. Same settings, except the start distance (21), the outer winding (48) and the density factor, which had been set for this scroll on development windows. The rules were again written down first. Right sheet and right spacing, and the share nearest to its own sheet:

| seed | hints | right, before the last step | right, end | own sheet, end |
|---|---|---|---|---|
| 11 | without | 83.1% | 84.5% | 91.5% |
| 11 | with | 96.2% | 96.2% | 98.0% |
| 12 | without | 77.1% | 50.3% | 88.1% |
| 12 | with | 96.1% | 96.2% | 98.0% |

In seed 12 without hints the share nearest to its own sheet was 89.8% before the last step.

By windings, share right at the end:

| seed | hints | 15 to 19 | 20 to 24 | 25 to 29 | 30 to 34 | 35 to 39 | 40 to 44 |
|---|---|---|---|---|---|---|---|
| 11 | without | 95% | 100% | 100% | 100% | 99% | 49% |
| 11 | with | 94% | 100% | 99% | 100% | 99% | 90% |
| 12 | without | 87% | 91% | 80% | 8% | 24% | 40% |
| 12 | with | 94% | 100% | 99% | 100% | 99% | 90% |

Before the last step seed 12 without hints had 90% in windings 30 to 39. So the last step moved these windings against the inner ones; that they moved by one whole winding is our reading of the table, not something we measured. `loss_weight_unattached_pcl_dt` 0 cannot be the cause: Villa uses it only for points that lie on no piece, and a fit without hints has no such points. Other settings that both kinds share could make a fit without hints weaker than Villa's full setup, which also gets tracks, fibres and an outer shell.

Limits: a window used before, not a clean test. Which pieces belong to windings 15 to 45 was read with one whole number from the answer key, the same for both kinds. The hints came from the functions of 0.2.1 fed by our own script (37,944 pairs); the released command gives the same number for every one of these pieces and 36,888 pairs.

The short fits of the PHerc0139 windows had other settings besides the length (learning rate 3e-4, and mostly no last step), and on w043 to w049 hints of 0.1.0, so the two lengths are not compared like with like.

## Correcting the counts

Version 0.2.1 compares every count with what the solved numbers say, in cells of winding, angle and height, and divides by the smoothed ratio. It starts from the counts as they are, or from one scale for the whole window when the links then contradict each other at least a tenth less. It uses no known answer. We tried these rules on known windows before settling: one scale forced; one scale used only from 1.1 up; the local correction started from 1; the local correction started from the one scale. One scale for all is not safe: at z 23200 it dropped the share right from 91 to 51%.

**The clean test.** Rules and code were fixed, then PHerc0139 w056 to w059 were fetched, cut and scored once, in two height ranges, one winding per piece without a fit:

| full-size z | pieces | 0.2.0 | corrected |
|---|---|---|---|
| 4400 to 10700 | 128 | 75.4% | 76.1% |
| 15000 to 29000 | 194 | 91.2% | 91.5% |

The rules were kept in our own files. AndreasHad's key is less sure from winding 59 on; without w059 the numbers are 79.1 to 79.7% and 92.0 to 92.4% (looked at afterwards).

**One rule changed after it.** With four wraps missing, that code fell from 93 to 64% without a warning: long counts across the gap were numbered one off, and pulled the scale until it seemed right. Now only counts of one or two sheets set the scale (three was tried and was not enough). That gives 95% there, with the warnings. The numbers in [results.md](results.md) are from the code after this change.

**Moving the cuts.** Done after the release, on windows used before: one winding per piece without a fit, one order of the pieces, 0.2.1 with `--as-counted` and with the correction. The cuts of one place overlap, so they are not independent tests.

| place | windows | as counted: mean, range | corrected: mean, range | below 70%: as counted, corrected |
|---|---|---|---|---|
| PHerc0139 w036 to w049, around 10800 | 18 | 94.2%, 93.9 to 94.9% | 94.7%, 94.2 to 95.5% | 0, 0 |
| the same, around 15500 | 18 | 97.4%, 97.2 to 97.6% | 97.5%, 97.4 to 97.6% | 0, 0 |
| the same, around 23200 | 18 | 90.0%, 87.2 to 92.7% | 78.9%, 51.5 to 93.6% | 0, 7 |
| PHerc0139 w023 to w033, around 15340 | 18 | 96.0%, 95.6 to 96.1% | 96.1%, 95.9 to 96.5% | 0, 0 |
| PHerc1667 w028 to w033, whole height | 29 | 79.7%, 46.1 to 99.6% | 87.1%, 49.8 to 100% | 10, 5 |

For PHercParis4, windings 15 to 45, 17 cuts of each window, median and range:

| window | as counted | corrected | below 70%: as counted, corrected |
|---|---|---|---|
| first | 66.8%, 63.6 to 86.8% | 91.3%, 89.2 to 91.9% | 9, 0 |
| second | 88.9%, 77.2 to 92.0% | 99.3%, 98.0 to 99.5% | 0, 0 |

In the 7 bad cuts around 23200 the innermost part of the window, about a third of the surface, is numbered one off against the rest. The answer key is least sure just there, but that the answer jumps from cut to cut does not depend on the key. We tried three rules that choose between the two ways or vote over reruns; none removed the bad cuts, so 0.2.1 stays as it is. The two full-length fits of w043 to w049 at z 23248 hardly reach the part that jumps; how much their hints depend on the cut was not tested.

**In the fit.** Hints of 0.2.0 and with the correction, right sheet and right spacing, settings of fit_config.py:

| window | seed | without hints | 0.2.0 | corrected |
|---|---|---|---|---|
| w023 to w033, 15340 to 18060 | 12 | 52% | 92.2% | 92.5% |
| w036 to w049, 10800 to 13520 | 11 | 47% | 80.1% | 81.3% |
| PHerc1667 w028 to w033, 12576 to 15296 | 11 | 31.5% | 53.4% | 52.5% |
| w036 to w049, 10800 to 13520, pieces cut to 4.6 mm | 11 | 16.2% | 67.1% | 73.1% |
| the same, small pieces | 12 | 17.2% | 67.4% | 71.3% |

The first two rows used Villa's last step at its own settings, and hints from before the change above. For the small pieces every piece was cut into tiles of 24 by 24 vertices, 671 in all. That test and its bar (3 points) were written down before the fits, but the window is a development window. In that window the fit without hints and with whole pieces reaches 47%.

**The loose block.** The warning moves the block of pieces that costs least by one winding (a minimum cut) and asks how much the links object. The threshold was set after seeing the values in eight known windows. In two of them the warning comes although 91 and 99.6% is right. The first is the window at z 23200, where the answer turned out to depend on the cut (see above), so there the warning was deserved. Over the 101 windows of the first table above it came in 16 of the 19 with less than 85% right and in 9 of the 56 with 95% or more; it also came in most of those between.

## The two PHerc1667 windows

| full-size z | fit without hints | with hints | with hints of 0.2.1 | winding per piece, no fit | the same, 0.2.0 | the same, 0.2.1 |
|---|---|---|---|---|---|---|
| 12576 to 15296 | 32% | 53% | 52% | 90% | 96% | 100% |
| 28072 to 30792 | 18% | 40% | 42% | 41% | 43% | 43% |

The last two columns are the middle of 12 random orders of the pieces. Ties can fall either way, and the order decides. The table of 0.2.0 had 99 and 44% from one order; in the lower window 0.2.0 gives 96 to 99%. In the upper window 0.2.1 gave 40 to 43% in nine orders and 56% in three. The fit there used hints from one of those three, so its 42% is on the lucky side.

The fit is scored on the whole published wraps, the winding per piece only on the pieces, and OneSheet cut away much of this scroll. In the upper window most wraps end up split between two neighbouring numbers. The normals fit there. All six wraps change number together, by one, at about the same height, so this is one seam and not many errors. 0.2.1 warns about it.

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
| PHerc0139 development 3 | 69%, void | 72%, not checked |
| PHerc1667 w028 to w033 | 72% | 77% |

The 69% is void, see the correction of 31 December 2026 in [results.md](results.md). The log of the 72% is no longer at hand, so we cannot say whether it has the same fault.

The 77% does not replace the 72%, which is the result under the rules fixed beforehand. On PHerc1667 the released path differs in two ways: the centre line is fitted to the window alone, and OneSheet's pieces go in as they are, without a further cell being trimmed from their border. Without hints, two runs along this path gave 53% and 51% (seeds 11 and 12), a little higher than the 46% of the test. The third was not finished, so this is one run with hints against two without, not a full before and after.

A full one came on 25 December 2026, with the example pieces, their public centre line and hints of 0.2.1, three seeds each: 56.1, 57.6 and 58.7% without hints, 78.6, 78.8 and 79.4% with; on their own sheet 64 and 80%.

## Can a reversed direction be detected?
Not reliably. The same landings can be solved with either direction, so we compared how much of the link weight each answer goes against. The rule was written first: warn when the other direction is contradicted at least a tenth less. Eight windows used before, whole and cut in half, 24 cases. With the right direction it never warned. With the reversed one it warned in 11 of 24, in 4 of the 8 whole windows, and in none of PHercParis4. We had asked for all whole windows and nine in ten of all, so it is not in the tool. In one window of PHerc0139 (z 10800 to 13520) the wrong direction even fits slightly better, although it changes a third of the hints. The likely reason is that the direction only matters where links close a ring round the scroll. A second version, with the corrected counts, did no better (11 of 24, 3 of 8). The other PHercParis4 window was not run, because the rule had already failed.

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
