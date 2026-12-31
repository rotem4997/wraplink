# Results in detail

The [README](../README.md) has the summary. Here is everything behind it, with the limits of each number. How the scores are made: [tests.md](tests.md). Every run: [runs.json](../results/runs.json).

"Villa fit" or "without hints" in these tables is a **reduced** Villa fit, not Villa's default. It has no winding model, no traced fibres and no outer shell, and mostly 1,200 steps instead of 30,000. Both sides of every comparison have the same settings.

## The tests of the fits

| scroll, wraps, 1,200 steps, mean of three runs | right sheet and distance, without / with hints | own sheet, without / with | spacing, without / with (1 is right) |
|---|---|---|---|
| PHerc0139, w050 to w055 | 60 / **93%** | 88 / 93% | 0.67 / 0.97 |
| PHerc0139, w023 to w033 | 51 / **92%** | 90 / 92% | 0.80 / 1.01 |
| PHerc1667, w028 to w033 | 46 / **72%** | 44 / 80% | 1.11 / 1.13 |

"Own sheet" is the share of points nearest to the middle of their own sheet, whatever the distance between the sheets. **So on PHerc0139 the hints mostly repair the distance between the sheets.** On PHerc1667 they move much of the papyrus to the right sheet, and leave the spacing as it was.

Below is the first run on w050 to w055 (version 0.1.0), unrolled. Each row is one winding of the fit, each colour one real sheet, so a good row has one colour. Winding 5 with hints still mixes two sheets.

![Rows of colour, one per winding. Without hints most rows mix two or three colours, with hints most rows have one](../results/sheets-per-winding.png)

Version 0.2 was then tested on 11 more wraps, and on two other heights of PHerc1667, again with 1,200 steps:

| scroll, wraps | without hints | with hints |
|---|---|---|
| PHerc0139, w023 to w033, three runs each | 51% | **92%** |
| PHerc1667, w028 to w033, lower window, one run each | 32% | **53%** |
| PHerc1667, w028 to w033, upper window, one run each | 18% | **40%** |

Each is a window of 680 slices. The two PHerc1667 windows are other heights of the wraps used before, not new wraps. In the upper one the hints themselves are poor: they split most wraps between two neighbouring numbers, and the version of that test gave no warning there; 0.2.1 does.

The second vote, the correction of the counts and the new places of the points (steps 5 to 7 in [How it works](../README.md#how-it-works)) came after these tests. The final version as a whole has had one clean test of its fits, on [PHercParis4](#the-clean-test-on-phercparis4), and none on these wraps.

The two scrolls of the first table and w023 to w033 were wraps the method had never seen. For every test the windows, settings, seeds and measure were written down before the first fit.

The method was developed on three other PHerc0139 windows, two seeds each: 23 to 68%, 50 to 90%, and 56 to 74%. Those numbers are not independent evidence, because a mistake in the counting was found there by looking at the known answer.

**Correction, 31 December 2026.** For the third window (full-size z 23248 to 25968) earlier versions of this page said 31 to 69%. Those fits had run without the Lasagna sheet density and normals: the fitter keeps one packed copy per cache folder, ours did not cover this height, and it gives no error. With them, two seeds each, it is 55 and 56% without hints and 74 and 74% with. The gain is 19 points, not 38. The logs of the two clean tests, w050 to w055 and PHerc1667, were checked and are not affected.

## Correcting the counts, new in 0.2.1

**New in 0.2.1: the counts correct themselves.** Lasagna's sheet density counts too many sheets almost everywhere, 3 to 22% in our windows, and not by the same amount in every place. wraplink now reads the error from its own answer, place by place, and corrects it. Winding per piece straight from the hints, no fit, share right:

| window | 0.2.0 | 0.2.1 |
|---|---|---|
| PHerc0139 w036 to w049, three windows | 94, 97, 91% | 94, 98, 91% |
| PHerc0139 w023 to w033, one window | 96% | 96% |
| PHerc1667 w028 to w033, lower, middle, upper window | 96, 97, 43% | 100, 99, 43% |
| PHercParis4, windings 15 to 45, two windows | 83, 86% | 91, 99.5% |
| PHerc0139 w036 to w049, first window, pieces cut to 4.6 mm | 81% | 91% |
| PHerc0139 w036 to w049, first window, only a quarter of the pieces | 74% | 86% |
| PHerc0139 w056 to w059, two height ranges | 75.4, 91.2% | 76.5, 91.5% |

The gain is where it was hard: small pieces, few pieces, and PHercParis4. On ground that was already good it is small, and in the hard upper window of PHerc1667 there is none. Every number is the middle one of several random orders of the pieces (the second PHercParis4 window: one order), because ties can fall either way. In most windows the order changed nothing; in the upper PHerc1667 window 0.2.1 gave 40 to 56%.

All of these were development windows by the end. Only the last row began as a clean test, with the rules written down first: 75.4 to 76.1% and 91.2 to 91.5%. After it we changed one rule (see [docs/tests.md](tests.md#correcting-the-counts)), so the row above is a second look. In whole fits with large pieces the correction changed little, one run each, 0.2.0 to 0.2.1: 92.2 to 92.5% and 80.1 to 81.3% on PHerc0139 (hints from just before that last change), and from 53.4 to 52.5% in the lower window of PHerc1667. With small pieces it helped: with every piece of the first PHerc0139 window cut to 4.6 mm, the fit put 17% on the right sheet without hints, 67% with the hints of 0.2.0 and **72%** with 0.2.1 (two seeds each, within 2 points of each other).

**Where a window is cut can change the answer.** The table for 0.2.1 has one cut of each window. Later we moved the cuts up and down in small steps, in places used before, and counted both ways:

| place | `--as-counted`, the way of 0.2.0 | corrected, the default |
|---|---|---|
| PHerc0139 w036 to w049, around z 23200, 18 cuts | 87 to 93% | 52 to 94% |
| PHercParis4, windings 15 to 45, first window, 17 cuts | 64 to 87% | 89 to 92% |
| PHercParis4, windings 15 to 45, second window, 17 cuts | 77 to 92% | 98 to 99.5% |
| PHerc1667 w028 to w033, 29 windows, mean | 80% | 87% |

In three easier PHerc0139 places the two ways stayed within a point of each other on average. So the correction did better in three of the four places in this table and worse in the first, and neither way is safe everywhere. Around z 23200 it numbered a block of about a third of the surface one winding off in 7 of the 18 cuts; the 91% given for 0.2.1 is from one of the good cuts. On PHerc1667 less than 70% was right in 5 of the 29 windows with it, and in 10 without.

**A tip: number a taller window and use only the middle.** We counted the same cuts again with 800 voxels (2 mm) more at both ends and kept only the numbers between the old ends. This is development experience, mostly from one hard place, with one distance tried. Around z 23200 the 18 cuts, which overlap, went from 52 to 94% to 88 to 93%. The three easier PHerc0139 places and the two PHercParis4 windows stayed level (in PHercParis4 the extra height was not always the full 800 voxels). The mean of the 29 PHerc1667 windows rose from 87.1 to 89.7%, but one window at its crumple fell from 60 to 53%, so the test missed the bar we had set beforehand, which allowed no window to lose more than 5 points. It costs about 1.6 times the counting. No fit was run with such hints.

0.2.2 does this with `--margin`, and 2,400 did better than 800. Numbers right without a fit, mean of the windows, the lowest in brackets. All of it is development, and the cuts overlap:

| place | windows | without | 800 | 2,400 |
|---|---|---|---|---|
| PHerc0139 around z 23200 | 18 | 79% (52) | 90% (88) | 91% (88) |
| PHerc0139, three easier places | 54 | 95 to 98% | 95 to 98% | 95 to 98% |
| PHerc1667, whole height | 29 | 87% (50) | 90% (53) | 94% (70) |
| PHerc1667, cuts around the crumple | 32 | 73% (50) | 75% (48) | 88% (54) |
| PHercParis4, windings 15 to 45 | 4 | 95% | 95% | see below |

2,400 was chosen on PHerc1667 with five cuts known, after 800 had failed there; on PHerc0139 it was run once. The likely reason it helps: a short window shows the tool only part of what Lasagna counts too much. At the crumple it saw 1.03 sheets for every real one alone, and 1.21 with the margin.

On PHercParis4 the margin of 2,400 is no real help. Tried once in each window, numbers only: 91.0 to 92.5% in the first development window, and 80.3 to 79.9% in the window of the [clean test](#the-clean-test-on-phercparis4), where the block behind a sharp fold stays shifted. The second development window needed more memory than we have.

**Take the warning "almost nothing ties ... pieces" seriously.** It came in all 18 cuts around z 23200. Over 101 windows of PHerc0139 and PHerc1667 it came in 16 of the 19 where less than 85% was right, but also in 9 of the 56 where 95% or more was. We looked at it last, with no bar set beforehand.

## At Villa's full length

### The clean test on PHercParis4

One new window, full-size z 26240 to 28960 (scan 20260411134726), windings 15 to 45, hints of 0.2.1, 30,000 steps with Villa's last step. The rules were frozen before any piece, hint or key of the window existed, and each fit was run once:

| | seed | right sheet and distance, before / after the last step | own sheet | step | near a piece | no piece near |
|---|---|---|---|---|---|---|
| without hints | 11 | 54 / 55% | 71% | 1.02 | 61% | 45% |
| without hints | 12 | 53 / 55% | 72% | 1.02 | 61% | 45% |
| with hints | 11 | 68 / **68%** | 74% | 1.09 | 80% | 45% |
| with hints | 12 | 68 / **68%** | 74% | 1.09 | 80% | 45% |

By windings, at the end, without / with, seed 11: 15 to 20 42 / 50%, 20 to 25 28 / 29%, 25 to 30 36 / 70%, 30 to 35 78 / 89%, 35 to 40 84 / 87%, 40 to 45 31 / 51%.

**Two questions were fixed beforehand.** Do the hints help, that is, are they ahead by at least 2 points in both seeds? Yes, by 12. Is the fit with hints good, at least 80% right on average? **No, 68%.** The first bar had been 10 points. We lowered it to 2 before the window was opened, but after we had seen one full-length result on another window; the lead passes both.

What to know with it. The seeds are nearly identical, so the second adds little. The windings had the right overall spacing without hints and are a little too wide with them, so the gain is not one of overall spacing; we did not look for what it is. The window has 224 pieces in these windings, against 664 in the development window below. Before the run wraplink had warned that a block of 26% of the surface might be one winding off.

Looked at afterwards, so not a test: that block is not what holds the score down. It holds under 3% of the scored points in these windings, and 83% of them are right. The numbers wraplink gives the pieces are right for 80% of the points on pieces, the same as the fit near a piece, so the numbers are the likely limit there. Most of the wrong ones are one winding off, many in windings 40 to 45, and nearly all in the lower half of the window: from bottom to top, in steps of 500 voxels, 33, 46, 58, 71, 87, 94, 94 and 95% are right. The height is only where it shows: these pieces are one block, 200 to 290 degrees round the scroll, behind a sharp fold. On the CT, read with the numbers drawn on it and so not blind, one sheet runs unbroken round the fold and has a different number of ours on each side. Of the links there that follow a sheet for less than 50 sheet distances most were right (1,231 against 510), of the longer ones most were wrong (2,604 against 5,882), all in the same direction, and they outvoted the short ones. sheetwalk, which does not use our pieces, agrees with the key there. We have no fix that works on all three scrolls. The other 36% of the points have no piece near, and the hints did nothing for them. The key is patches checked by people and numbered with the team's own fit, and the pieces come from traces nobody had checked.

### Development windows

The first tests ran for 1,200 steps. Villa's own default is 30,000, so we ran two development windows of PHerc0139, one of PHerc1667 and one of PHercParis4 at that length, with Villa's learning rate (3e-5) and its last step from 25,000 on. Same measure, hints of 0.2.1:

| wraps, full-size z | seed | without hints | with hints |
|---|---|---|---|
| w043 to w049, 23248 to 25968 | 11 | 73% | **87%** |
| w043 to w049, 23248 to 25968 | 12 | 84% | **87%** |
| w036 to w049, 10800 to 13520 | 11 | 41% | **81%** |

The hints still help, but a long fit can close much of the gap by itself. In w043 to w049 it was 56 against 74% after 1,200 steps (hints of 0.1.0). In w036 to w049 the fit without hints gained nothing from the length.

In w043 to w049 (seed 11) we also looked at the surface the fit itself writes. Inside the pieces 81% of it lies on the right sheet without hints and 86% with them; between the pieces, up to 2 mm away from one, 59 and 68%.

On PHerc1667, w028 to w033 (full-size z 20324 to 23044), the window of the first test and so not a clean one:

| | seed | right sheet and distance, before / after the last step | own sheet | step (1 is right) |
|---|---|---|---|---|
| without hints | 11 | 39 / 34% | 74% | 1.41 |
| without hints | 12 | 49 / 53% | 75% | 1.29 |
| with hints | 11 | 81 / **80%** | 82% | 1.08 |
| with hints | 12 | 81 / **80%** | 82% | 1.09 |

In the short fits the hints brought the own sheet from 44 to 80% (64 to 80% with the example files). The long fit without hints reaches about 75% alone, so of that part 7 to 8 points are left. What remains large is the distance between the windings, which comes out 29 to 41% too wide without hints. A better starting distance alone gives [about half of the gain](#one-setting-instead-of-hints).

On PHercParis4, windings 15 to 45 (full-size z 54240 to 56960), Villa's last step mattered, so both numbers are given:

| seed | without hints, before / after the last step | with hints, before / after |
|---|---|---|
| 11 | 83% / 85% | **96% / 96%** |
| 12 | 77% / 50% | **96% / 96%** |

Taking the better of the two numbers without hints, the hints add 12 and 19 points. In seed 11 all of that lies in windings 40 to 45, where 49% was right without hints and 90% with; up to winding 40 the long fit managed alone. In one of the two runs without hints the last step made things worse. It looks as if it moved a block of about ten windings to a wrong whole number: the points stayed on their own sheet almost as often as before (88%, 90% before), but the count between the sheets broke. With hints this did not happen.

These are not clean tests: all four windows were used while the method was developed, and w036 to w049 has one seed. The rules were written down before the runs. Both kinds of fit got the same pieces and settings, and `loss_weight_unattached_pcl_dt` was 0 in both (see [below](#villas-last-step-and-loose-points)). Neither got tracks, fibres or the winding model, so this is not a comparison with Villa's fit at its best. A fit took 40 to 70 minutes on one T4 card.

## What it means for writing

Both pictures in this section show one winding of a fit, laid flat. The papyrus and the ink are the same with and without hints; only the winding on which the fit puts each piece differs. Orange is surface that comes from another sheet.

**At Villa's full length**, w036 to w049, 32 x 6.5 mm. With hints 99% of the pieces' surface there comes from one sheet, without hints 40%:

![The same strip of writing with and without hints, after 30,000 steps; without hints more than half of it comes from other sheets](../results/writing-full-length.jpg)

This is a **demonstration, not a test**: a development window and one seed. The strip was chosen for its writing from the published ink map, before we looked at either fit there. Over all 35 overlapping strips of this size with enough papyrus the mean is 98% with hints and 65% without, and the hints were ahead in every one. The strips lie where the pieces are good, so both numbers are higher than for the whole window (81 and 41%, table above).

**It is not like this everywhere.** In w043 to w049 we had shown a strip from fits of 1,200 steps, 97% from one sheet with hints and 44% without. In fits of 30,000 steps (seed 11) the same strip lies more than 99% on one sheet with the hints **and without them**. Over that whole window the hints still help at full length.

<details><summary>That strip after 1,200 steps, with two ink models</summary>

![The same strip of writing with and without hints, after 1,200 steps; without hints most of it is mixed with other sheets](../results/writing-before-after.jpg)

32 x 6.8 mm, picked because writing is visible there. In this window lattice-unroll numbers the sheets better than wraplink 0.1.0.

![The same strip with Reader V5, after 1,200 steps](../results/writing-reader-v5.jpg)

The same strip and fits, read by us from the scan. Reader V5 by Domenico Russo, run on the published wraps w043 and w044. It was partly trained on this scroll, and we chose the direction of its layers by looking.

</details>

The ink is model output: in the first two pictures the Studio model by Priyank Aranke, on AndreasHad's published turns. We claim no reading and no new letters. The pictures show the input pieces at the place the fit gives them, not a surface written by the fitter. lattice-unroll was not run on the full-length strip.

## One setting instead of hints

Added on 25 December 2026, with the rules written first. In the test on PHerc0139 w023 to w033 the fit without hints put the windings too close together: a step of one winding came out as 0.80. So we asked whether a plain setting repairs that. Same window, pieces and seeds (11, 12, 13), 1,200 steps, no hints in the first three rows:

| fit | right sheet and right distance | mean | on its own sheet | step (1 is right) |
|---|---|---|---|---|
| no hints, as in the test | 51.5, 52.0, 48.9% | 50.8% | 90% | 0.80 |
| sheet density divided by 1.07 | 50.3, 51.0, 47.5% | 49.6% | 90% | 0.79 |
| **starting distance 12.8 instead of 16** | 92.1, 91.6, 92.1% | **91.9%** | 92% | 0.97 |
| wraplink hints, starting distance 16 | 92.0, 92.1, 92.2% | 92.1% | 92% | 1.01 |

**So one setting explains the whole gain in this window.** The 12.8 is 16 times the step we had measured with the answer key, so this arm was helped by the answer. It is not the real distance between these wraps either, which is about 20 in the same units; it is a starting value that happens to lead there. We tried no other value here, so we do not know how easily a good one is found. The hints reach the same result without the key.

**In the other two places it does not.** Same question, rules written first, 1,200 steps, seeds 11, 12 and 13. For PHerc1667 we used the example files of this repository and hints of 0.2.1:

| place, fit | right sheet and right distance | mean | on its own sheet | step |
|---|---|---|---|---|
| PHerc1667 w028 to w033, no hints, start 16 | 56.1, 57.6, 58.7% | 57.5% | 64% | 1.10 |
| no hints, start 17.64 (16 times the step) | 59.8, 58.9, 59.8% | 59.5% | 65% | 1.04 |
| wraplink hints, start 16 | 78.6, 78.8, 79.4% | **78.9%** | 80% | 1.08 |
| PHerc0139 w050 to w055, no hints, start 16 | 58.3, 59.7, 59.7% | 59.2% | 88% | 0.66 |
| no hints, start 10.67 (16 times the step) | 43.3, 41.8, 42.2% | 42.4% | 81% | 0.54 |
| wraplink hints, start 16, from the test | | **92.7%** | 93% | 0.97 |

Because the second recipe made w050 to w055 worse, we tried more values with one seed each. PHerc1667: 20 gave 58.9% and 24 gave 53.6%. At 20 the mean spacing was right (1.00), and still only 58.9%, so mean spacing alone is not what the hints repair there. w050 to w055: 12.8 gave 51.1%, 20 gave 53.5%, 24 gave 42.0%. The gain on w050 to w055 is still mostly spacing, but no starting distance we tried repairs it. That is at most five values in each place and no other setting, so it does not show that no setting could.

**At Villa's full length, PHerc1667 w028 to w033: about half.** Rules written first, 30,000 steps, seeds 11 and 12, the pieces and hints of the [full-length fits](#at-villas-full-length). Both starting distances were read off the answer key: 21.6 is 16 times the step of the fits without hints, 24.4 the mean distance between these wraps.

| fit | right sheet and right distance | mean | on its own sheet | step |
|---|---|---|---|---|
| no hints, start 16 | 34.3, 53.1% | 43.7% | 74, 75% | 1.41, 1.29 |
| no hints, start 21.6 | 57.4, 56.3% | 56.9% | 82, 81% | 1.21, 1.21 |
| no hints, start 24.4 | 53.5, 73.7% | 63.6% | 78, 81% | 1.18, 1.13 |
| wraplink hints, start 16 | 80.5, 80.3% | **80.4%** | 82, 82% | 1.08, 1.09 |

The better value gives 54% of the gain, by our rule "part of it". Its two runs are 20 points apart, those with hints less than one. On the own sheet the start of 21.6 comes within a point of the hints, so at this length the hints are not needed for that. What they add is mostly the two innermost wraps, w028 and w029. Two values were tried, which does not show that no setting could do it.

At full length this has not been tested on PHerc0139. On PHercParis4 both arms already had a starting distance set for that scroll.

## Compared with the organisers' winding model

The Scroll Prize team's own way to space the windings is a trained network, `winding_model_9um`, and Villa's fit uses it by default. We gave it to the same reduced fit in place of Lasagna's sheet density: PHerc0139 w023 to w033, full-size z 15340 to 18060, the same pieces, 1,200 steps without Villa's last step, the same 123,373 points, seeds 11, 12 and 13.

| added to the reduced fit | right sheet and distance, three seeds | own sheet |
|---|---|---|
| nothing | 51.5, 52.0, 48.9% | 90% |
| the team's fibre directions, weight 100 | 51.3, 51.3, 46.0% | 89% |
| winding model, Villa's own weights | 75.4, 74.4, 75.0% | 92% |
| winding model, spacing weight 60 | **93.3, 93.3, 93.4%** | 93% |
| wraplink 0.2 hints | 92.0, 92.1, 92.2% | 92% |
| winding model at Villa's weights, and hints | 92.2, 92.2, 92.2% | |
| winding model at weight 60, and hints | 92.6, 92.5, 92.5% | 93% |

**So wraplink did not beat the model.** At the same spacing weight as ours, 60, the model is about a point ahead in every seed, and adding the hints to it made it slightly worse. At Villa's own weights the hints did help it. Weight 60 was written into the plan before the model was run, because our fits have it; the last row was planned after the others had been seen. Fibre directions at weight 10, tried afterwards, gave 43.8, 43.6 and 51.4%.

The two fail in the same places: 69% of wraplink's errors are errors of the model too. Where the two fits agree, 95% of the points, 95.5% is right.

What to know with it. Villa's tutorial says the model was trained on PHerc0139, PHerc1667 and PHercParis4, so on this very scan and almost surely with these wraps, which favours it. The settings of the fit were chosen for wraplink, which favours the hints, and the pieces were cut from the wraps that are scored. The model needed 3.5 hours on two T4 cards for this window and no pieces; wraplink takes seconds, but needs ready surface pieces. One window of one scroll. Traced fibres were not tested, because none are published for this scroll. Villa asks for an outer shell with this model, so those fits got a plain wide cylinder with no weight.

**Two newer tools**, added on 25 December 2026, same window, pieces, points and seeds, rules written first:

| added to the reduced fit | right sheet and distance, three seeds | own sheet |
|---|---|---|
| the team's `winding_surface_model_v3` (18 December 2026) | 91.6, 92.0, 92.8% | 93% |
| [vesuvius-windsync](https://github.com/mevlanayalcin/vesuvius-windsync) on the rays of `winding_model_9um` | **93.4, 93.5, 93.5%** | 93% |
| windsync on the rays of v3 | 93.1, 93.1, 93.1% | 93% |
| windsync on the rays of v3, Villa's own spacing weight | 91.1, 91.1, 91.3% | 92% |

Version 3 is level with wraplink (92.0, 92.1, 92.2%), and windsync is about a point better, on either model. v3 took about 3 hours on a CPU with four cores, so **working without a graphics card is no advantage over the team's model.** windsync took 17 seconds and 109 seconds, also on a CPU. It works on a model's rays, not on surface pieces. Its adapter adds a second loss of the same weight, so its rows carry about twice the spacing weight of the others; that is its published way of use. Villa has no published way from v3 to the fit, so we took windsync's bridge. windsync is meant for a whole scroll and got one window of 6.5 mm here. The training scrolls of v3 are not named; this one is probably among them. We used windsync at commit ab979e4 and did not try it together with wraplink's hints.

## Compared with sheetwalk

[sheetwalk](https://github.com/musicowololo-source/sheetwalk) numbers every sheet of a whole scroll from the public surface prediction and Lasagna. We took its finished windings (release scrolls-1.0.0) and scored them on the points of our own tests, with rules written first. One whole shift per place is allowed, as for our fits. A point with no sheetwalk surface within 10 voxels (9.6 microns each) counts as wrong; it has one for more than 99% of the points.

| place | sheetwalk | fit with wraplink hints | fit without | near a piece: sheetwalk / fit | elsewhere: sheetwalk / fit |
|---|---|---|---|---|---|
| PHerc0139 w023 to w033, short fits, three seeds | 93.2% | 92.0, 92.1, 92.2% | 51% | 94 / 92% | 66 / 61% (1% of the points) |
| PHerc0139 w036 to w049, z 10800 to 13520, one seed | **90.0%** | 81.1% | 41% | 92 / 88% | 82 / 49% |
| PHerc0139 w043 to w049, z 23248 to 25968, two seeds | **94.6%** | 87.0, 87.3% | 73, 84% | 95 / 90% | 94 / 63% |
| PHercParis4 15 to 45, z 54240 to 56960, two seeds | **98.4%** | 96.2, 96.2% | 85, 50% | | |
| PHercParis4 15 to 45, z 26240 to 28960, clean test, two seeds | **97.0%** | 67.8, 67.8% | 55, 55% | 98 / 80% | 95 / 45% |

**sheetwalk is better in four of the five places and level in one**, and it needs no pieces. Its lead is largest where no piece is near. Within 4 voxels instead of 10 it has 82 to 87% on PHerc0139 and 96 to 97% on PHercParis4.

What to know with it. On PHerc0139 our pieces were cut from the scored wraps, which favours the fits. One key for each scroll, and it can be wrong too: around w033 to w037 of PHerc0139 sheetwalk counts two windings more than the key, in the very wraps where we had found the key giving two layers one number. The PHercParis4 key owes nothing to sheetwalk, but its author set a few constants with the same patches on other slices. sheetwalk gives surfaces, a fit gives a computed winding for every point; only the winding number is scored here, not the surface and not the ink. We did not run sheetwalk ourselves and did not try its output in a Villa fit.

The two make partly different mistakes. In the three PHerc0139 places, where they agree they are right for 96 to 98% of the points. We found no simple mix that beats sheetwalk by more than a point.

For PHerc1667 we found no public surface prediction, so there was nothing to compare. That does not mean sheetwalk cannot be used there: the model that makes such predictions is public.

## Compared with lattice-unroll

[lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts solves a whole scroll from the published surface tracks and writes surfaces, without a fit. We ran it, unmodified and with the options of its README, on three PHerc0139 windows. The measure is the one above, on the same points of the published wraps. A point with no surface within 10 voxels counts as wrong.

| PHerc0139 window | Villa fit, 1,200 steps | fit with wraplink 0.1.0, 1,200 steps | lattice-unroll |
|---|---|---|---|
| w050 to w055 | 60% | **93%** | 90.5% |
| w043 to w049, development 2 | 50% | 90% | **96%** |
| w043 to w049, development 3 (corrected 31 December 2026) | 56% | 74% | **90.5%** |

On this scroll lattice-unroll is about level in the easy window and clearly better in the two hard ones. The conditions favoured wraplink: it was developed on those two windows, and its pieces were cut from the wraps that are scored. lattice-unroll also solved about 110 sheets at once, in 8 to 11 minutes on one CPU core.

We then compared the new version with lattice-unroll on wraps that were fresh for both tools: PHerc0139 w023 to w033, 11 wraps, 680 slices, scored on the same 123,373 points.

| PHerc0139 window | Villa fit, 1,200 steps | fit with wraplink 0.2, 1,200 steps | lattice-unroll |
|---|---|---|---|
| w023 to w033 | 51% | 92% | 91% |

The two are level there. wraplink again had the advantage that its pieces were cut from the wraps that are scored. The fits are the mean of three runs, lattice-unroll is one run.

Limits: one scroll, one lattice-unroll run per window, two or three fits. The score is about winding numbers, not about how closely a surface follows the papyrus. The rules were written down before the runs, in our own files.

**Which one to use.** If the scroll has [published tracks](https://dl.ash2txt.org/datasets/spiral_datasets/), try lattice-unroll first. wraplink is for when you already have surface pieces and want Villa's fit to put them on the right windings. It needs a Lasagna prediction, not tracks.

## What the output looks like, next to other methods

![One winding of PHerc0139 as three methods output it](../results/surface-three-methods.jpg)

One winding of PHerc0139, once round, as output by the Villa spiral fit alone, the same fit with wraplink hints (1,200 steps each), and lattice-unroll. Top: one XY slice of the scan. Below: the same winding laid flat, 54 x 6 mm, with the scan sampled on each tool's own output surface.

| | Villa alone | Villa + wraplink hints | lattice-unroll |
|---|---|---|---|
| shown winding, on its own sheet | 65% | 92% | 96% |
| all windings that hold w023-w033, on their own sheet | 66% | 81% | 93% |
| shown winding, on papyrus | 39% | 46% | 59% |

The hints move most of the winding onto the right sheet. lattice-unroll lies closer to the papyrus than either Villa fit. It uses published tracks; both Villa fits got surface pieces cut from the published wraps w023-w033.

This is an illustration from one fit each (seed 11) at one slice, not a new test. The hints are the ones of the w023 to w033 test above, made before the final 0.2. The slice and the winding were set by a rule written before looking; the whole-turn view was added after the close-ups below had been seen. Both Villa fits were continued for 200 steps with the snap to papyrus on and `loss_weight_unattached_pcl_dt` set to 0.

![Close-up of a typical and a weak place](../results/close-up-two-places.jpg)

Close-ups, 5 x 5 mm. Top: the sector with the median gain from the hints. Bottom: the sector where the hints are right least often (71%, against 63% without them and 86% for lattice-unroll). At this scale the two Villa fits look much alike, and both often cross air.

Scan and published wraps: Vesuvius Challenge and EduceLab, CC BY-NC 4.0. Traced turns and numbering key: AndreasHad. Villa spiral fit: ScrollPrize/villa. lattice-unroll: Matt Watts. The pictures are CC BY-NC 4.0.

## When it works and when it does not

Winding per piece straight from the hints, no fit, share right in one PHerc0139 window that was used for development:

| situation | right | warning |
|---|---|---|
| 14 wraps, 253 pieces, 2,720 voxels high | 94% | |
| 1 to 3 wraps in a row without pieces | 95 to 96% | |
| 4 wraps in a row without pieces | 95% | yes |
| 5 wraps in a row without pieces | 71% | yes |
| only half of the pieces | 94% | |
| only a quarter of the pieces | 86% | yes |
| only 2 or 3 wraps | 92 to 94% | with 2 |
| pieces cut to 4.6 mm | 91% | yes |
| pieces cut to 2.3 mm, `--slice-step 92` | 75% | yes |
| only 1,400 / 900 / 600 voxels high | 85 / 77 / 71% | yes |
| published wraps, not cut into pieces | 53% | yes |
| wrong `--sense` | 73% | only the general one about a loose block |
| umbilicus 200 or 500 voxels off | 94% | |

**A reversed direction can pass in silence.** On the PHerc1667 example of the README, with one direction field turned round, wraplink finished without any warning and wrote 4,224 pairs. Only 59% of the pieces kept the number of the right run. Since 0.2.2 wraplink at least prints the direction it uses.

**Missing wraps depend on where they are.** The README of 0.2.0 said that 1 to 4 missing wraps leave 93 to 95% right. That was one place. We then took out 3 or 4 wraps at 22 other places in four windows: between 40 and 97% was right, 83% in the middle case. Wherever less than 80% was right wraplink gave a warning, but two places with 83 and 84% came without one. In two places of one hard window 0.2.1 was clearly worse than 0.2.0 (58 to 47% and 54 to 40%); both versions warn there.

One window. Take it as a guide, not as a promise. The middle one of five random orders of the pieces; they differed by a point at most, except for the uncut wraps (41 to 57%).

## Villa's last step and loose points

Late in a fit Villa pulls the sheets onto whole windings. Hint points that it ties to no piece are then pulled one by one, and that can tear a fit apart: with hints from wraplink 0.1.0, where about 1% of the points were loose, the share on the right sheet fell from 80 to 43%, from 90 to 48% and from 92 to 86%. Version 0.2 keeps its points away from the rims of the pieces and from places where two pieces touch. In the three PHerc0139 windows we checked, Villa found no loose point left, and two whole fits of w023 to w033 with Villa's own setting of this step ended at 92%, with 75% of the points close to a whole winding (chance is 30%; 6% without the step).

**Always set `"loss_weight_unattached_pcl_dt": 0.0`**, as `fit_config.py` does. It switches that pull off. Version 0.2.1 can still leave a few loose points: on PHercParis4, windings 15 to 45, Villa counted 96 loose pairs of 37,944. With traced fibres in your fit the setting also turns off their pull. In our 1,200-step fits it cost nothing. In five fits with hints at Villa's full 30,000 steps the last step changed the share right by less than half a point; we have not tried Villa's own setting at that length.
