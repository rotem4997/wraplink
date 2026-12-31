# wraplink

Tells Villa's spiral fitter how the surface pieces on different sides of a scroll relate to each other. It follows the sheets round the scroll, counts how many lie between two pieces, and writes the counts as relative-winding points. CPU only, no training; a few seconds for a small window, minutes for a large one.

![Two scroll slices before and after. Without hints much of the published wraps lands on the wrong winding, with hints most of it is right](results/before-after.jpg)

A spiral fit starts from circles. Where a scroll is far from round, the same sheet can end up with one winding number on one side and another on the other side, and no local surface piece can correct that. These hints can, because each one links pieces that are far apart.

**Try [sheetwalk](https://github.com/musicowololo-source/sheetwalk) first if your scroll has a public surface prediction.** It came out on 23 December 2026, numbers a whole scroll on an ordinary computer without any surface pieces, and offers the windings of 19 scrolls ready to download. On the same points it was better than a Villa fit with wraplink's hints in four of five places and level in the fifth ([comparison](#next-to-other-methods)).

wraplink is for you if you already have surface pieces, for example from [OneSheet](https://github.com/praysimanjuntak/onesheet), and want Villa's fit to put them on the right windings, or where there is no surface prediction: for PHerc1667 we found no public one. If your scroll has [published tracks](https://dl.ash2txt.org/datasets/spiral_datasets/), look at [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) too. The [winding model](https://huggingface.co/scrollprize/winding_model_9um) of the Scroll Prize team, alone or with [vesuvius-windsync](https://github.com/mevlanayalcin/vesuvius-windsync), did slightly better in the one window where we compared, and it needs no pieces.

## Install and try

Python 3.10 or newer:

~~~bash
pip install .
~~~

A small example, 123 pieces of six wraps of PHerc1667. It downloads about 170 MB and needs no fit:

~~~bash
cd examples/PHerc1667
python -m zipfile -e pieces.zip .
wraplink download PHerc1667 lasagna --z 20324 23044
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json --numbers numbers.csv
~~~

`numbers.csv` then has the winding of every piece, from its one end to the other. For your own scroll see [below](#use-it-on-your-own-scroll).

## Results

**What "without hints" means here:** a reduced Villa fit, not Villa's default. It has no winding model, no traced fibres and no outer shell, and 1,200 steps instead of 30,000, without the last step that pulls the sheets onto whole windings. Both columns have the same fitter, settings and pieces; only the hints differ.

| scroll, wraps, mean of three runs | right sheet **and** right distance: without hints | with hints | on its own sheet: without | with |
|---|---|---|---|---|
| PHerc1667, w028 to w033 | 46% | **72%** | 44% | 80% |
| PHerc0139, w050 to w055 | 60% | **93%** | 88% | 93% |
| PHerc0139, w023 to w033 | 51% | **92%** (spacing, see below) | 90% | 92% |

**Read both halves.** On PHerc1667 the hints move much of the papyrus to the right sheet in these short fits; a [long fit](#at-villas-full-length) does most of that part by itself. The gain also depends on the preparation: with the example files of this repository and hints of 0.2.1 it is 57 to 79%, on their own sheet 64 to 80%. On PHerc0139 about nine in ten points were on their own sheet already, so there the hints mostly repair the distance between the sheets.

**On w023 to w033 one setting does the same without any hint.** With `model_initial_dr_per_winding`, the distance between windings the fit starts from, at 12.8 instead of our 16, the fit without hints reached 92.1, 91.6 and 92.1%. We read 12.8 off the answer key, so it is not something you would know beforehand; wraplink got there without the key. The 51 to 92% is a repair of the spacing, no more. In the other two places it was not so: of up to five starting distances the best without hints gave 59% on w050 to w055, against 93% with hints, and 60% on PHerc1667, against 79%. No other setting was tried. These are fits of 1,200 steps; at [full length](#at-villas-full-length) a starting distance gave about half of the gain on PHerc1667. [Details](docs/results.md#one-setting-instead-of-hints)

The wraps were new to the method, and the rules were written down before the first fit. The pieces were cut from the same published wraps that give the score. The final version was not repeated on them; its own clean test is [the next one](#at-villas-full-length). At two other heights of PHerc1667, one run each, the hints gave 32 to 53% and 18 to 40%.

### At Villa's full length

30,000 steps, with Villa's last step, hints of 0.2.1. Still without winding model, fibres and shell.

**Clean test, one new place on PHercParis4**, windings 15 to 45, rules frozen before the window was opened:

| seed | right sheet and right distance: without hints | with hints | on its own sheet: without | with |
|---|---|---|---|---|
| 11 | 55% | **68%** | 71% | 74% |
| 12 | 55% | **68%** | 72% | 74% |

The hints help here (by a bar we had lowered from 10 to 2 points before opening the window; the lead is 12), but **the result missed the bar we had set for a good one, 80% right.** The two runs are nearly identical, so this is one test of one place. All of the gain lies near the given pieces, 61 to 80%; where no piece is near, 45% was right in both. The window has few pieces, and the hints themselves are only about 80% right there. wraplink's warning before the run named a block that turned out not to be the problem. [Details](docs/results.md#the-clean-test-on-phercparis4)

**Development windows, not clean tests.** Right sheet and right distance:

| window | seed | without hints | with hints |
|---|---|---|---|
| PHerc0139, w043 to w049 | 11 | 73% | **87%** |
| | 12 | 84% | **87%** |
| PHerc0139, w036 to w049, another height | 11 | 41% | **81%** |
| PHerc1667, w028 to w033 | 11 | 34%, and 39% before the last step | **80%** |
| | 12 | 53% | **80%** |
| PHercParis4, windings 15 to 45 | 11 | 85% | **96%** |
| | 12 | 50%, and 77% before the last step | **96%** |

A long fit closes much of the gap by itself: in w043 to w049 it was 56 against 74% after 1,200 steps. On PHerc1667 the fits without hints then had 74 and 75% on their own sheet, against 82% with hints, so at full length most of the gain there is no longer about the sheet: without hints the windings came out 29 to 41% too far apart, with hints 8%. **About half of that gain is one setting:** with a starting distance read off the answer key the fits without hints reached 54 and 74%, against 34 and 53% before and 80 and 80% with hints. In one PHercParis4 fit without hints Villa's last step seems to have moved a block of windings to a wrong number; the fits with hints lost less than a point there. On PHercParis4 the pieces came from traces that nobody had checked, not from the scored surfaces. [Details](docs/results.md#at-villas-full-length)

### Next to other methods

**sheetwalk**, its published windings (release scrolls-1.0.0) against Villa fits with wraplink's hints, on the same points, right winding:

| place | sheetwalk | fit with wraplink | fit without hints |
|---|---|---|---|
| PHercParis4, windings 15 to 45, our clean test | **97.0%** | 67.8% | 55% |
| PHercParis4, windings 15 to 45, development window | **98.4%** | 96.2% | 85, 50% |
| PHerc0139, w036 to w049 (z 10800) | **90.0%** | 81.1% | 41% |
| PHerc0139, w043 to w049 (z 23248) | **94.6%** | 87.0, 87.3% | 73, 84% |
| PHerc0139, w023 to w033, short fits | 93.2% | 92.1% | 51% |

Within 2 points we call it level. None of the five places was new to us when we made this comparison. On PHerc0139 our pieces were cut from the scored wraps, which favours us. We scored the author's finished windings and did not run the tool, and we scored winding numbers only, not how well a surface lies on the papyrus. Whether sheetwalk's output makes a Villa fit better was not tried. [Details](docs/results.md#compared-with-sheetwalk)

**The others**, PHerc0139, right sheet and right distance, the fits with 1,200 steps:

| window | reduced Villa fit | with wraplink | with the team's winding model | lattice-unroll |
|---|---|---|---|---|
| w023 to w033 | 51% | 92.1% | 75% at Villa's weights, **93.3%** at spacing weight 60 | 91% |
| w050 to w055 | 60% | **93%** | | 90.5% |
| w043 to w049, development 2 | 50% | 90% | | **96%** |
| w043 to w049, development 3 (corrected 31 December 2026) | 56% | 74% | | **90.5%** |

- **The winding model** was about a point better than wraplink, and adding the hints to it did not help (92.5%). It was trained on all three scrolls used here, almost surely with these very wraps, and took 3.5 hours on two GPUs. One window; not compared on the other two scrolls.
- **Two newer tools** in the same window w023 to w033, three seeds each. The team's `winding_surface_model_v3` (18 December 2026) was level with wraplink: 92.1% on average, 91.6 to 92.8. [vesuvius-windsync](https://github.com/mevlanayalcin/vesuvius-windsync) by mevlanayalcin, which joins a winding model's rays into one field, was better: 93.5% on the older model's rays and 93.1% on those of v3 (91.2% at Villa's own spacing weight). v3 and windsync need no graphics card: v3 took about 3 hours on a 4-core CPU, windsync at most 2 minutes. We ran v3 through windsync's own bridge, and windsync is meant for whole scrolls, not for one window.
- **lattice-unroll** by Matt Watts is level in the easy windows and clearly better in the two hard ones. It needs published tracks, solves a whole scroll at once and writes surfaces, which also lie closer to the papyrus.
- wraplink had the advantage that its pieces were cut from the wraps that are scored.

We have not compared it with the other tools [listed below](#built-on). [Details on the winding model, and what the output of three methods looks like](docs/results.md#compared-with-the-organisers-winding-model)

### What it means for writing

One winding of a fit of 30,000 steps, PHerc0139 w036 to w049, 32 x 6.5 mm. The papyrus and the ink are the same in both; orange is surface that comes from another sheet. With hints 99% of the pieces' surface comes from one sheet, without hints 40%:

![The same strip of writing with and without hints, after 30,000 steps; without hints more than half of it comes from other sheets](results/writing-full-length.jpg)

A **demonstration, not a test**: a development window and one seed, and a place chosen for its writing before we looked at either fit there. Over all 35 such strips the mean is 98 against 65%. In w043 to w049 a strip that differed after 1,200 steps no longer differed after 30,000. The ink is the output of a model (the Studio model by Priyank Aranke, on AndreasHad's published turns). We claim no reading and no new letters. [More](docs/results.md#what-it-means-for-writing)

## What this does not show

- **It is not an unrolled scroll.** Each test is one window of 680 slices (6.5 mm) with 6 to 31 windings.
- **Where a window is cut can change the answer.** In one hard place of PHerc0139 the numbers without a fit were 52 to 94% right over 18 slightly different cuts, because a block of about a third of the surface came out one winding off in 7 of them. In PHercParis4 the same version held between 89 and 99.5%. Neither the new count correction nor `--as-counted` is safe everywhere. **`--margin 2400`**, new in 0.2.2, helps: it numbers the pieces 2,400 voxels (6 mm) further at both ends and writes hints only inside your range. In development runs the worst of those 18 cuts rose from 52 to 88%, and one window at the crumple of PHerc1667 from 60 to 95%. It is not a full cure. In one easy place of PHerc0139 the share of right hints fell from 95.8 to 94.5%. Above about z 30,300 of PHerc1667 the numbers stay weak (54 to 79%), and two of 32 cuts there got worse, from 74 to 55 and 54%. On PHercParis4 it was no real help: the window of the clean test stayed at 80% of the numbers right, and another went from 91.0 to 92.5%. It has had no clean test, and no fit was run with such hints. [Table](docs/results.md#correcting-the-counts-new-in-021)
- **Beyond a sharp fold a whole block of pieces can come out one winding off.** In our clean test on PHercParis4 this happened on one side of the scroll: on the CT a sheet runs unbroken round the fold, but the tool gave its two sides different numbers. The links that follow a sheet a long way round the fold were wrong in the same direction and outvoted the short ones. There is no fix for it yet that works on all three scrolls. We looked at this after the test, with the numbers drawn on the CT, so it explains the result and does not change it. [More](docs/results.md#the-clean-test-on-phercparis4)
- **Most fits are short.** Only the PHercParis4 clean test ran at full length. In one of the four development windows we ran at full length the gain became much smaller.
- **Between the pieces the surface is not placed closely.** In our 1,200-step fits, even with Villa's last step on, it lay on the papyrus no better than chance where no piece was given.
- **Not every scroll, and not every part.** It needs Lasagna normals that fit the sheets. On the outer wraps of PHerc1667 (w035 to w041) they do not, and nothing was tested there. In the upper window of PHerc1667 the hints themselves are poor.
- **On PHercParis4 only the inner windings.** From 15 to 45 the numbers were good in the two windows used for development, but in the clean test the fit with hints ended at 68%, not at the 96% of a used window. From 45 to 80 only about half agree with the key, and beyond 80 less than a fifth. The key itself may be wrong out there.
- **The answer keys are not perfect.** For PHerc1667 it is only the numbers of the published wraps, and between w029 and w030 it looks doubtful. The one for PHerc0139 is AndreasHad's, and doubtful in places too. The one for PHercParis4 is numbered with the team's own fit.
- **Small pieces are weaker.** With pieces of 2.3 mm a quarter of the numbers is wrong, and no fit was tested with them. Pieces of 4.6 mm were tested in one development window only.
- **Missing wraps can break it.** With 3 or 4 wraps missing between 40 and 97% was right, depending on the place. [What else we tried](docs/results.md#when-it-works-and-when-it-does-not)
- **Single counts are often wrong.** Solving all pairs together changed 20% of them on PHerc1667 and 42% in the hardest window. Do not read one hint as proof that two pieces are n sheets apart.
- **What was cut away stays weak.** OneSheet removes the doubtful parts of a trace. Inside the pieces about 95% ends up right, on the removed parts far less.
- **A piece that itself lies on two sheets stays wrong,** and wraplink does not find such a piece.

[Everything in detail](docs/results.md) · [Every run](results/runs.json) · [How it was measured](docs/tests.md)

## Use it on your own scroll

You need surface pieces as tifxyz folders, in the voxels of a scan that has a public Lasagna prediction. Heights are in full-size voxels of that scan. On 24 December 2026 the download worked for all 23 scrolls with a usable public prediction, tried with one thin layer each.

~~~bash
# 1. the part of the Lasagna prediction that your window needs
wraplink download PHerc1667 lasagna --z 20324 23044

# 2. only if the scroll has no published umbilicus
wraplink umbilicus lasagna/PHerc1667-20251217075048-lasagna-20260724.lasagna.json --z 20324 23044 --out umbilicus.json

# 3. the hints; inputs.json is the file you give to Villa's fitter
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json --pairs hints.csv
~~~

- **Check the direction first.** The two direction fields in `inputs.json` (or `--sense`) must be right for your scan: copy them from the open-data catalog. [examples/inputs-PHerc1667.json](examples/inputs-PHerc1667.json) is a complete file. **A reversed direction can pass without any warning**, so wraplink prints the direction it uses; compare it. In our own example only 59% of the pieces kept the number of the right run. We tried to detect it from the data and could not: [24 cases](docs/tests.md#can-a-reversed-direction-be-detected).
- **`--piece-scale 4`** is for pieces in 9.6 micron voxels, as OneSheet writes them; leave it out when they are in full-size voxels. If you forget it, the message says at which heights the pieces lie and which scale would fit.
- Without an `inputs.json`, give `--lasagna`, `--umbilicus` (in full-size voxels) and `--sense`.
- `hints.json` holds VC3D point collections, `hints.csv` the same as a table.
- `--numbers numbers.csv` also writes one winding per piece, straight from the hints. Only differences inside one group mean something. `support` is the share of a piece's votes that agree with its number. 0.4 to 0.6 is normal; look at pieces below 0.4 yourself.
- Give at least 1,400 voxels of height; we used 2,720. For pieces under 5 mm add `--slice-step 92`. These are voxels of a 2.4 micron scan. In a 9.4 micron scan take a quarter: 350, 680 and 23. All tests above were on 2.4 micron scans.
- **`--margin 2400`** makes the numbers depend less on where you cut ([limits](#what-this-does-not-show)). Download Lasagna for the longer range first, here `--z 17924 25444`, and give pieces that reach that far. Counting takes about 2.8 times as long for a window of 2,720. Without the option the hints are those of 0.2.1.
- wraplink prints how many sheets Lasagna counts for every real one, and corrects it. `--as-counted` leaves the counts as they are, as version 0.2.0 did.
- A large window needs memory: for 6,000 pieces of PHercParis4 the solving alone took 7 GB and 7 minutes.

**Warnings.** wraplink names pieces that the Lasagna normals do not fit, and stops if they fit hardly any. It warns when the pieces seem to jump between sheets, when the nearest pieces are four or more sheets apart, when many pieces get no hint, and when almost nothing ties a large block of pieces to the rest. Take this last one seriously: such a block can be one winding off as a whole. It can still come up with `--margin` where the numbers are right. Over 101 windows it came in 16 of the 19 where less than 85% was right, but also in 9 of the 56 where 95% or more was.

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

**Always set `"loss_weight_unattached_pcl_dt": 0.0`**, as `fit_config.py` does. Late in a fit Villa pulls hint points that it ties to no piece one by one, and that can tear a fit apart: with hints of 0.1.0 one fell from 90 to 48%. Version 0.2.1 leaves few such points, but not none: 96 of 37,944 pairs on PHercParis4. With traced fibres in your fit the setting also turns off their pull. [Details](docs/results.md#villas-last-step-and-loose-points)

To repeat our numbers from the public data, see [bench/README.md](bench/README.md).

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

Four share more of the idea:

- [sheetwalk](https://github.com/musicowololo-source/sheetwalk) by musicowololo-source: gives every sheet of a whole scroll its winding number from the public surface prediction and Lasagna, without a GPU, training or ready pieces, with a confidence at every point. It writes surfaces, and inputs for Villa's fit, relative windings among them.
- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts: takes the published surface tracks, which run round the scroll and along it, counts how often each has gone round, links it to the next track outward, and solves one whole number per track exactly. It writes surfaces.
- The [fibre winding solver](https://github.com/ScrollPrize/villa/tree/main/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d) in Villa, from pull requests [2216](https://github.com/ScrollPrize/villa/pull/2216) and [2546](https://github.com/ScrollPrize/villa/pull/2546) by hendrikschilling: measures how many windings lie between traced fibres with Lasagna, keeps count of the turn along each fibre, and solves one whole number per fibre.
- [HerculeX](https://github.com/adambetka2/HerculeX) by Adam Betka: links neighbouring bits of sheet into patches, links patches to the next wrap along the normals, and solves whole windings exactly. It writes surfaces.

So neither going round the scroll nor solving all windings together is new. What wraplink adds, as far as we found, is the combination: it takes separate surface pieces, follows the Lasagna sheet directions from one to another instead of relying on ready-made tracks, fibres or a surface prediction, and gives the result to Villa's fitter as relative windings. We compared it with [sheetwalk, lattice-unroll, the team's winding models and vesuvius-windsync](#next-to-other-methods) only, not with the others. If we missed earlier work, please tell us.

## Licence

Code: MIT. The pictures in `results/` and the pieces in `examples/PHerc1667/` are not under MIT but under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): they come from scan data of the Vesuvius Challenge, and from sheet numbers and turns by AndreasHad.

Made by Rotem Ashkenazi with Claude, which wrote the code and ran the tests.
