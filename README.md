# wraplink

Tells Villa's spiral fitter how the surface pieces on different sides of a scroll relate to each other. It follows the sheets round the scroll, counts how many lie between two pieces, and writes the counts as relative-winding points. CPU only, no training, a few seconds per window.

![Two scroll slices before and after. Without hints much of the published wraps lands on the wrong winding, with hints most of it is right](results/before-after.jpg)

A spiral fit starts from circles. Where a scroll is far from round, the same sheet can end up with one winding number on one side and another on the other side, and no local surface piece can correct that. These hints can, because each one links pieces that are far apart.

## Results

Share of the published wraps that a fit puts on the right sheet **and** at the right distance from the other sheets, mean of three runs. Same fitter, settings and pieces; only the hints differ. The runs of one kind lie within 2 points of each other.

| scroll, wraps | without hints | with hints |
|---|---|---|
| PHerc0139, w050 to w055 | 60% | **93%** |
| PHerc1667, w028 to w033 | 46% | **72%** |

The picture shows the first run of each kind, in one slice.

Below is the same first run on w050 to w055 (version 0.1.0), unrolled. Each row is one winding of the fit, each colour one real sheet, so a good row has one colour. Winding 5 with hints still mixes two sheets.

![Rows of colour, one per winding. Without hints most rows mix two or three colours, with hints most rows have one](results/sheets-per-winding.png)

Version 0.2 was then tested on 11 more wraps, and on two other heights of PHerc1667:

| scroll, wraps | without hints | with hints |
|---|---|---|
| PHerc0139, w023 to w033, three runs each | 51% | **92%** |
| PHerc1667, w028 to w033, lower window, one run each | 32% | **53%** |
| PHerc1667, w028 to w033, upper window, one run each | 18% | **40%** |

Each is a window of 680 slices. The two PHerc1667 windows are other heights of the wraps used before, not new wraps. In the upper one the hints themselves are poor: they split most wraps between two neighbouring numbers, and wraplink gives no warning there.

The second vote (step 5 below), the correction of the counts (step 6) and the new places of the points (step 7) came after these tests. The final version as a whole has not had a clean test of its fits.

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

All of these were development windows by the end. Only the last row began as a clean test, with the rules written down first: 75.4 to 76.1% and 91.2 to 91.5%. After it we changed one rule (see [docs/tests.md](docs/tests.md#correcting-the-counts)), so the row above is a second look. In whole fits with large pieces the correction changed little, one run each, 0.2.0 to 0.2.1: 92.2 to 92.5% and 80.1 to 81.3% on PHerc0139 (hints from just before that last change), and from 53.4 to 52.5% in the lower window of PHerc1667. With small pieces it helped: with every piece of the first PHerc0139 window cut to 4.6 mm, the fit put 17% on the right sheet without hints, 67% with the hints of 0.2.0 and **72%** with 0.2.1 (two seeds each, within 2 points of each other).

The two scrolls of the first table and w023 to w033 were wraps the method had never seen. For every test the windows, settings, seeds and measure were written down before the first fit.

The method was developed on three other PHerc0139 windows, two seeds each: 23 to 68%, 50 to 90%, and 31 to 69%. Those numbers are not independent evidence, because a mistake in the counting was found there by looking at the known answer.

[Every run](results/runs.json) · [How it was measured](docs/tests.md)

### What it means for writing

One winding of a fit, 32 x 6.8 mm. Both strips use the same papyrus and the same ink; only the winding on which the fit puts each piece differs. With hints 97% of the pieces' surface there comes from one sheet, without hints 44%, and the rest (orange) comes from other sheets, so two lines of writing fall on top of each other.

![The same strip of writing with and without hints; without hints most of it is mixed with other sheets](results/writing-before-after.jpg)

This is a **demonstration, not a test**: the place is in a development window and was picked because writing is visible there. The ink is model output (the Studio model by Priyank Aranke, on AndreasHad's published turns). We claim no reading and no new letters. The picture shows the input pieces at the place the fit gives them, not a surface written by the fitter. In this window lattice-unroll numbers the sheets better than wraplink 0.1.0.

<details><summary>The same strip, read by us from the scan with another ink model</summary>

![The same strip with Reader V5](results/writing-reader-v5.jpg)

Reader V5 by Domenico Russo, run on the published wraps w043 and w044. It was partly trained on this scroll, and we chose the direction of its layers by looking.

</details>

### What this does not show

- **It is not an unrolled scroll.** Each test is one window of 680 slices (6.5 mm) with 6 or 11 wraps.
- **Between the pieces the surface is not placed closely.** Even with Villa's last step on, the fitted surface lies on the papyrus no better than chance where no piece was given.
- **Two scrolls, not all scrolls.** It needs Lasagna normals that fit the sheets. On the outer wraps of PHerc1667 (w035 to w041) they do not, and nothing was tested there.
- **On PHercParis4 only the inner windings.** From winding 15 to 45 the numbers look good (table above), counted against published turns. From 45 to 80 only about half agree with that key, and beyond 80 less than a fifth. The key itself may be wrong out there, so we cannot say which of the two fails.
- **Not shown to work on very small pieces.** With pieces of 2.3 mm a quarter of the numbers is wrong (table below), and no fit was tested with them. Pieces of 4.6 mm were tested in one development window only.
- **The PHerc1667 answer key is weaker.** It is only the numbers of the published wraps, and between w029 and w030 it looks doubtful. Some of the missing 28% may be errors in the key.
- **On PHerc0139 w050 to w055 the hints mostly repair the spacing.** Without hints 88% was already nearest to its own sheet, with hints 93%.
- **Single counts are often wrong.** Solving all pairs together changed 20% of them on PHerc1667 and 42% in the hardest window. Do not read one hint as proof that two pieces are n sheets apart.
- **What was cut away stays weak.** OneSheet removes the doubtful parts of a trace. Inside the pieces about 95% ends up right, on the removed parts far less, and the hints cannot help there.
- **A piece that itself lies on two sheets stays wrong.** No number is right for all of it, and wraplink does not find such a piece.
- All fits ran on the CPU with 1,200 steps. A longer or larger fit may gain more or less.

### Compared with lattice-unroll

[lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts solves a whole scroll from the published surface tracks and writes surfaces, without a fit. We ran it, unmodified and with the options of its README, on three PHerc0139 windows. The measure is the one above, on the same points of the published wraps. A point with no surface within 10 voxels counts as wrong.

| PHerc0139 window | Villa fit | fit with wraplink 0.1.0 | lattice-unroll |
|---|---|---|---|
| w050 to w055 | 60% | **93%** | 90.5% |
| w043 to w049, development 2 | 50% | 90% | **96%** |
| w043 to w049, development 3 | 31% | 69% | **90.5%** |

On this scroll lattice-unroll is about level in the easy window and clearly better in the two hard ones. The conditions favoured wraplink: it was developed on those two windows, and its pieces were cut from the wraps that are scored. lattice-unroll also solved about 110 sheets at once, in 8 to 11 minutes on one CPU core.

We then compared the new version with lattice-unroll on wraps that were fresh for both tools: PHerc0139 w023 to w033, 11 wraps, 680 slices, scored on the same 123,373 points.

| PHerc0139 window | Villa fit | fit with wraplink 0.2 | lattice-unroll |
|---|---|---|---|
| w023 to w033 | 51% | 92% | 91% |

The two are level there. wraplink again had the advantage that its pieces were cut from the wraps that are scored. The fits are the mean of three runs, lattice-unroll is one run.

Limits: one scroll, one lattice-unroll run per window, two or three fits. The score is about winding numbers, not about how closely a surface follows the papyrus. The rules were written down before the runs, in our own files.

**Which one to use.** If the scroll has [published tracks](https://dl.ash2txt.org/datasets/spiral_datasets/), try lattice-unroll first. wraplink is for when you already have surface pieces and want Villa's fit to put them on the right windings. It needs a Lasagna prediction, not tracks.

### What the output looks like, next to other methods

![One winding of PHerc0139 as three methods output it](results/surface-three-methods.jpg)

One winding of PHerc0139, once round, as output by the Villa spiral fit alone, the same fit with wraplink hints, and lattice-unroll. Top: one XY slice of the scan. Below: the same winding laid flat, 54 x 6 mm, with the scan sampled on each tool's own output surface.

| | Villa alone | Villa + wraplink hints | lattice-unroll |
|---|---|---|---|
| shown winding, on its own sheet | 65% | 92% | 96% |
| all windings that hold w023-w033, on their own sheet | 66% | 81% | 93% |
| shown winding, on papyrus | 39% | 46% | 59% |

The hints move most of the winding onto the right sheet. lattice-unroll lies closer to the papyrus than either Villa fit. It uses published tracks; both Villa fits got surface pieces cut from the published wraps w023-w033.

This is an illustration from one fit each (seed 11) at one slice, not a new test. The hints are the ones of the w023 to w033 test above, made before the final 0.2. The slice and the winding were set by a rule written before looking; the whole-turn view was added after the close-ups below had been seen. Both Villa fits were continued for 200 steps with the snap to papyrus on and `loss_weight_unattached_pcl_dt` set to 0.

![Close-up of a typical and a weak place](results/close-up-two-places.jpg)

Close-ups, 5 x 5 mm. Top: the sector with the median gain from the hints. Bottom: the sector where the hints are right least often (71%, against 63% without them and 86% for lattice-unroll). At this scale the two Villa fits look much alike, and both often cross air.

Scan and published wraps: Vesuvius Challenge and EduceLab, CC BY-NC 4.0. Traced turns and numbering key: AndreasHad. Villa spiral fit: ScrollPrize/villa. lattice-unroll: Matt Watts. The pictures are CC BY-NC 4.0.

## Use it

Python 3.10 or newer:

~~~bash
pip install .
~~~

Try it on the small example first, 123 pieces of six wraps of PHerc1667. It downloads about 170 MB and needs no fit:

~~~bash
cd examples/PHerc1667
python -m zipfile -e pieces.zip .
wraplink download PHerc1667 lasagna --z 20324 23044
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json --numbers numbers.csv
~~~

`numbers.csv` then has the winding of every piece, from its one end to the other.

For your own scroll you need surface pieces as tifxyz folders, in the voxels of a scan that has a public Lasagna prediction. Heights are in full-size voxels of that scan. On 24 December 2026 the download worked for all 23 scrolls with a usable public prediction, tried with one thin layer each.

~~~bash
# 1. the part of the Lasagna prediction that your window needs
wraplink download PHerc1667 lasagna --z 20324 23044

# 2. only if the scroll has no published umbilicus
wraplink umbilicus lasagna/PHerc1667-20251217075048-lasagna-20260724.lasagna.json --z 20324 23044 --out umbilicus.json

# 3. the hints; inputs.json is the file you give to Villa's fitter
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json --pairs hints.csv
~~~

- `--piece-scale 4` is for pieces in 9.6 micron voxels, as OneSheet writes them. Leave it out when they are in full-size voxels.
- [examples/inputs-PHerc1667.json](examples/inputs-PHerc1667.json) is a complete `inputs.json`. The two direction fields must be right for your scan: copy them from the open-data catalog. Without an `inputs.json`, give `--lasagna`, `--umbilicus` (in full-size voxels) and `--sense`.
- `hints.json` holds VC3D point collections, `hints.csv` the same as a table.
- `--numbers numbers.csv` also writes one winding per piece, straight from the hints. Only differences inside one group mean something. `support` is the share of a piece's votes that agree with its number. 0.4 to 0.6 is normal; look at pieces below 0.4 yourself.
- If the Lasagna normals do not fit a piece, wraplink names it. If they fit hardly any, it stops.
- Give at least 1,400 voxels of height; we used 2,720. For pieces under 5 mm add `--slice-step 92`. These are voxels of a 2.4 micron scan. In a 9.4 micron scan take a quarter: 350, 680 and 23.
- wraplink fits its own distances to the scan: 2.4 micron scans have Lasagna voxels of 16 full-size voxels, 9.4 micron ones of 4. All our tests of the results were on 2.4 micron scans; on coarser ones only the arithmetic was tested.
- wraplink prints how many sheets Lasagna counts for every real one, and corrects it. `--as-counted` leaves the counts as they are, as version 0.2.0 did.
- A large window needs memory: for 6,000 pieces of PHercParis4 the solving alone took 7 GB and 7 minutes.
- wraplink warns when the pieces seem to jump between sheets, when the nearest pieces are four or more sheets apart, when many pieces get no hint, and when almost nothing ties a large block of pieces to the rest. Such a block can be one winding off as a whole, as in the upper PHerc1667 window. This last warning often comes when nothing is wrong: it also came in the lower PHerc1667 window, where 99.6% was right. It names the pieces to look at.

Then load pieces and hints into one object store and fit. `--scale-factor` is 0.25 for pieces in 9.6 micron voxels and 1 for the hints:

~~~bash
NS=6ba7b811-9dad-11d1-80b4-00c04fd430c8   # any fixed UUID
for d in pieces/*/; do   # OneSheet writes one folder of pieces per trace
  vc_object_ingest --db store.vcobj --author you --volume-uuid 20251217075048 --scale-factor 0.25 --derive-uuids $NS --surface "$d"
done
vc_object_ingest --db store.vcobj --author you --volume-uuid 20251217075048 --scale-factor 1 --derive-uuids $NS --point-collections hints.json
VILLA=path/to/villa PYTHON=python bash examples/fit.sh inputs.json store.vcobj 20324 23044 11 out
~~~

**The settings matter.** With Villa's default scaling in a small window like ours only three relative-winding pairs were drawn per step, so hints would hardly count. [examples/fit_config.py](examples/fit_config.py) asks for 500, which Villa scales to 36 per step in 680 slices, and lists everything else we set.

**Villa's last step and loose points.** Late in a fit Villa pulls the sheets onto whole windings. Hint points that it ties to no piece are then pulled one by one, and that can tear a fit apart: with hints from wraplink 0.1.0, where about 1% of the points were loose, the share on the right sheet fell from 80 to 43%, from 90 to 48% and from 92 to 86%. Version 0.2 keeps its points away from the rims of the pieces and from places where two pieces touch. In the two windows we checked Villa found no loose point left, and two whole fits of w023 to w033 with Villa's own setting of this step ended at 92%, with 75% of the points close to a whole winding (chance is 30%; 6% without the step).

Set `"loss_weight_unattached_pcl_dt": 0.0` all the same, as `fit_config.py` does. It switches that pull off, and in our fits it cost nothing. It is needed with hints from 0.1.0 or loose points of your own. With traced fibres in your fit it also turns off their pull. All these were fits of 1,200 steps; nobody has checked it at Villa's full 30,000.

To repeat the PHerc1667 test from the public data, see [docs/tests.md](docs/tests.md#repeat-the-pherc1667-test).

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

**Missing wraps depend on where they are.** The README of 0.2.0 said that 1 to 4 missing wraps leave 93 to 95% right. That was one place. We then took out 3 or 4 wraps at 22 other places in four windows: between 40 and 97% was right, 83% in the middle case. Wherever less than 80% was right wraplink gave a warning, but two places with 83 and 84% came without one. In two places of one hard window 0.2.1 was clearly worse than 0.2.0 (58 to 47% and 54 to 40%); both versions warn there.

One window. Take it as a guide, not as a promise. The middle one of five random orders of the pieces; they differed by a point at most, except for the uncut wraps (41 to 57%).

## How it works

1. In every 184th slice, start on the pieces and follow the sheet direction that the Lasagna normals give, both ways round the scroll, up to 0.45 of a turn.
2. Where the path passes beside another piece, count the sheets between the two with Lasagna's sheet density.
3. Every pair of pieces needs at least 15 such landings in three slices, and 60% of them must agree on one whole number.
4. Solve all pairs together, one winding per piece, by weighted least absolute deviation. This corrects counts that contradict the rest.
5. Let every piece vote once more with all its landings, now that its neighbours have a number. This reaches small pieces that had too few landings for step 3.
6. Compare the counts with the answer, place by place, correct them by what Lasagna counts too much or too little there, and repeat steps 3 to 5, four times. Only counts of one or two sheets take part in the comparison.
7. Write up to three point pairs per hint, placed well inside the part of each piece that Villa's fit works on and away from other pieces.

Only positions are used. Piece names, wrap numbers and known answers play no part. The order of the pieces can decide a tie, which matters only where the links leave the answer open.

## Built on

- [Villa](https://github.com/ScrollPrize/villa): the spiral fitter, VC3D and Lasagna, and the open data of the [Vesuvius Challenge](https://scrollprize.org).
- [OneSheet](https://github.com/praysimanjuntak/onesheet) by praysimanjuntak cut all the pieces.
- [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled) by AndreasHad is the answer key for PHerc0139.

Others worked on relative windings before this:

- [windings](https://github.com/SirProdigle/windings) by SirProdigle: a network counts along rays, and one number per patch goes into the fit as relative constraints.
- [scrolls](https://github.com/tf-kelly/scrolls) by tf-kelly: winding numbers per patch by least absolute deviation, exported to the fitter.
- [winding-phase](https://github.com/millerandmuller/winding-phase) by millerandmuller: relative windings from Lasagna's normals and density.
- [windcon](https://github.com/praysimanjuntak/windcon) by praysimanjuntak: follows sheets through slices of the scan to link pieces.
- [Villa pull request 2367](https://github.com/ScrollPrize/villa/pull/2367) by ChaseHendrick: walks from sheet to sheet along the normal inside a box and checks the steps with the sheet density.
- [vesuvius-scrolling](https://github.com/Jashann/vesuvius-scrolling) by Jashanjot Singh Gill and Nhat Nam Tran: counts wraps between points in several ways from one Lasagna prediction, keeps the counts that agree, and gives them to the fitter.
- [windcert](https://github.com/Raj037/windcert) by Raj037: counts along rays with Lasagna, checks neighbouring rays against each other in small closed loops, and writes relative windings for the fitter.
- [vesuvius-spiral-chains](https://github.com/CanadaApollo6/vesuvius-spiral-chains) by CanadaApollo6: chains of sheet crossings along rays, written as relative windings for the fitter.
- [scroll-interferometry](https://github.com/ianonuska/scroll-interferometry) by Ian Onuska: solves one winding map per slice from the scan.
- [winding-field](https://github.com/LimeGS/winding-field) by LimeGS: solves a continuous winding field from sheet directions and traced fibres; its [command line tool](https://github.com/LimeGS/winding-field-cli) exports relative windings for the fitter.
- [vesuvius-windsync](https://github.com/mevlanayalcin/vesuvius-windsync) by mevlanayalcin: joins winding counts along rays into one field for the whole scroll and exports same and relative windings for the fitter.
- [wsm-winding-constraints-0332](https://github.com/TAUIL-Abd-Elilah/wsm-winding-constraints-0332) by TAUIL Abd-Elilah: turns the winding surface model of the Scroll Prize team into constraints along rays for the fitter.

Three share more of the idea:

- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts: takes the published surface tracks, which run round the scroll and along it, counts how often each has gone round, links it to the next track outward, and solves one whole number per track exactly. It writes surfaces.
- The [fibre winding solver](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d) in Villa, from pull requests [2216](https://github.com/ScrollPrize/villa/pull/2216) and [2546](https://github.com/ScrollPrize/villa/pull/2546) by hendrikschilling: measures how many windings lie between traced fibres with Lasagna, keeps count of the turn along each fibre, and solves one whole number per fibre.
- [HerculeX](https://github.com/adambetka2/HerculeX) by Adam Betka: links neighbouring bits of sheet into patches, links patches to the next wrap along the normals, and solves whole windings exactly. It writes surfaces.

So neither going round the scroll nor solving all windings together is new. What wraplink adds, as far as we found, is the combination: it takes separate surface pieces, follows the Lasagna sheet directions from one to another instead of relying on ready-made tracks or fibres, and gives the result to Villa's fitter as relative windings. We compared it with [lattice-unroll](#compared-with-lattice-unroll) only, not with the others. If we missed earlier work, please tell us.

## Licence

Code: MIT. The pictures in `results/` and the pieces in `examples/PHerc1667/` are not under MIT but under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): they come from scan data of the Vesuvius Challenge, and from sheet numbers and turns by AndreasHad.

Made by Rotem Ashkenazi with Claude, which wrote the code and ran the tests.
