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

Both tests used wraps the method had never seen. The windows, settings, seeds and measure were written down before the first fit, and nothing was changed for the second scroll.

The method was developed on three other PHerc0139 windows, two seeds each: 23 to 68%, 50 to 90%, and 31 to 69%. Those numbers are not independent evidence, because a mistake in the counting was found there by looking at the known answer.

[Every run](results/runs.json) · [How it was measured](docs/tests.md)

### What this does not show

- **It is not an unrolled scroll.** Each test is one window of 680 slices (6.5 mm) with six wraps.
- **Two scrolls, not all scrolls.** It needs Lasagna normals that fit the sheets. On the outer wraps of PHerc1667 (w035 to w041) they do not, and nothing was tested there.
- **The PHerc1667 answer key is weaker.** It is only the numbers of the published wraps, and between w029 and w030 it looks doubtful. Some of the missing 28% may be errors in the key.
- **On PHerc0139 w050 to w055 the hints mostly repair the spacing.** Without hints 88% was already nearest to its own sheet, with hints 93%.
- **Single counts are often wrong.** Solving all pairs together changed 20% of them on PHerc1667 and 42% in the hardest window. Do not read one hint as proof that two pieces are n sheets apart.
- The pieces came from [OneSheet](https://github.com/praysimanjuntak/onesheet). Uncut traces that jump between sheets were not tested.
- All fits ran on the CPU with 1,200 steps. A longer or larger fit may gain more or less.

## Use it

Python 3.10 or newer:

~~~bash
pip install .
~~~

You need surface pieces as tifxyz folders, in the voxels of a scan that has a public Lasagna prediction. Heights are in full-size voxels of that scan.

~~~bash
# 1. the part of the Lasagna prediction that your window needs
wraplink download PHerc1667 lasagna --z 20324 23044

# 2. only if the scroll has no published umbilicus
wraplink umbilicus lasagna/PHerc1667-20251217075048-lasagna-20260724.lasagna.json --z 20324 23044 --out umbilicus.json

# 3. the hints; inputs.json is the file you give to Villa's fitter
wraplink hints pieces/ --inputs inputs.json --z 20324 23044 --piece-scale 4 --out hints.json --pairs hints.csv
~~~

- `--piece-scale 4` is for pieces in 9.6 micron voxels, as OneSheet writes them. Leave it out when they are in full-size voxels.
- [examples/inputs-PHerc1667.json](examples/inputs-PHerc1667.json) is a complete `inputs.json`. The two direction fields must be right for your scan: copy them from the open-data catalog. Without an `inputs.json`, give `--lasagna`, `--umbilicus` and `--sense`.
- `hints.json` holds VC3D point collections, `hints.csv` the same as a table.
- Give at least three slices' worth of height (about 450 voxels); we used 2,720.

Then load pieces and hints into one object store and fit. `--scale-factor` is 0.25 for pieces in 9.6 micron voxels and 1 for the hints:

~~~bash
NS=6ba7b811-9dad-11d1-80b4-00c04fd430c8   # any fixed UUID
for d in pieces/*/; do   # OneSheet writes one folder of pieces per trace
  vc_object_ingest --db store.vcobj --author you --volume-uuid 20251217075048 --scale-factor 0.25 --derive-uuids $NS --surface "$d"
done
vc_object_ingest --db store.vcobj --author you --volume-uuid 20251217075048 --scale-factor 1 --derive-uuids $NS --point-collections hints.json
VILLA=path/to/villa PYTHON=python bash examples/fit.sh inputs.json store.vcobj 20324 23044 11 out
~~~

**The settings matter.** With Villa's default scaling in a small window like ours only three relative-winding pairs were drawn per step, so hints would hardly count. [examples/fit_config.py](examples/fit_config.py) draws 500 and lists everything else we set. We used Villa at commit `ecd2c46e`.

To repeat the PHerc1667 test from the public data, see [docs/tests.md](docs/tests.md#repeat-the-pherc1667-test).

## How it works

1. In every 184th slice, start on the pieces and follow the sheet direction that the Lasagna normals give, both ways round the scroll, up to 0.45 of a turn.
2. Where the path passes beside another piece, count the sheets between the two with Lasagna's sheet density.
3. Every pair of pieces needs at least 15 such landings in three slices, and 60% of them must agree on one whole number.
4. Solve all pairs together, one winding per piece, by weighted least absolute deviation. This corrects counts that contradict the rest.
5. Write up to three point pairs per hint, placed well inside the pieces.

Only positions are used. Piece names, wrap numbers and known answers play no part, and a test checks that order and names do not matter.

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

So neither going round the scroll nor solving all windings together is new. What wraplink adds, as far as we found, is the combination: it takes separate surface pieces, follows the Lasagna sheet directions from one to another instead of relying on ready-made tracks or fibres, and gives the result to Villa's fitter as relative windings. We have not compared it with these tools. If we missed earlier work, please tell us.

## Licence

Code: MIT. The picture shows scan data of the Vesuvius Challenge and is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

Made by Rotem Ashkenazi with Claude, which wrote the code and ran the tests.
