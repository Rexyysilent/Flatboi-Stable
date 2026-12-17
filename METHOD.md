# Method and validation

## What changes

A TIFXYZ grid maps a paper-like surface into the scan. Flattening assigns planar coordinates to this geometry. The implementation uses limited-memory quasi-Newton updates on the grid to reduce area-weighted symmetric Dirichlet distortion. It also reduces redundant reads, reuses the raster assignment for multiple metrics and can write four diagnostic maps in parallel. The stock SLIM solver remains selectable. Use an untouched checkout for the stock benchmark because the diff also touches shared reader, rasterization and image code.

Local orientation cannot detect two distant patches folded over one another. The coverage code cancels shared interior edges, sweeps the remaining boundary and checks winding across horizontal slabs. A bounded local recovery step can separate intersecting parts. The export path checks the rounded geometry on the 1/256-pixel grid. Strict convergence refers to the unconstrained solve before this correction. Review both final energy and the coverage record. The floating-point guard can reject an uncertain case. Zero-area touches, correct physical sheet assignment and a nonsingular interpolated CT normal everywhere are outside its guarantee.

## How the six charts were chosen

The [design file](evidence/design.json) lists every member of the existing 35-chart census, with counts and hashes. These geometries were known during development. Within each scroll, sort charts with at most 200,000 referenced vertices by vertex count and then name. Each group has nine eligible members. Pick the smallest, lower median and largest. The cap was a PaStiX memory constraint. The larger PHercParis4-21, an extreme distortion failure in a separate earlier pipeline, was outside that cap. This panel cannot establish performance on such surfaces.

The historical experiment used a shared CPU host with affinity to logical CPUs 0–3, four PaStiX threads and one thread each for OMP and BLAS by default. Stable and Swift explicitly requested four heatmap workers. A 2,700 MiB RSS watchdog and 360 s timeout applied per process. All arms completed. Each chart had an initial separate geometry audit per arm followed by four timed runs per arm in rotating, balanced order.

| Configuration | Iteration cap | Tolerance | Role |
|---|---:|---:|---|
| Stock SLIM | 50 | 1e-5 | Reference |
| Projected Newton | 50 | 1e-10 | Historical control |
| Swift | 180 | 1e-12 | Earlier grid solver |
| Stable | 240 | 1e-12 | Proposed method |

The QA pass checked support, triangle orientation and positive-area overlap in continuous, float32 and snapped coordinates. Each measured run reproduced its own arm's three TIFF hashes, four heatmap hashes and energy trace. Stable and SLIM passed on all six. The original Newton control failed global coverage on PHerc1667-10 at all three precisions, even with positive triangle areas. Its records remain visible. No Newton measurements enter the headline ratio.

## Wall time and local distortion

Each time column reports the median of four full application runs. Compute the speedup within each repetition as SLIM time divided by Stable time, take the median within each chart, then the median across charts. Peak RSS reduction is one minus the median across charts of the ratio of each chart's median Stable RSS to median SLIM RSS.

| Chart | SLIM s | Stable s | Paired speedup | Peak stretch, SLIM → Stable |
|---|---:|---:|---:|---:|
| PHercParis4-11 | 3.98 | 0.59 | 6.85× | 2.201 → 2.087 |
| PHerc1667-9 | 11.58 | 1.49 | 7.90× | 5.878 → 5.699 |
| PHercParis4-20 | 6.70 | 0.88 | 8.09× | 1.203 → 1.189 |
| PHerc1667-14 | 12.79 | 1.68 | 7.61× | **7.905 → 8.115** |
| PHercParis4-12 | 10.59 | 1.03 | 10.34× | 5.607 → 5.500 |
| PHerc1667-10 | 16.11 | 2.44 | 6.56× | 5.800 → 5.317 |

The energy criterion was at most 1e-8 above the reference. All six Stable float32 audit energies were lower. PHerc1667-14 illustrates why a lower average alone cannot establish local quality. These descriptive measurements have no independent replication across hosts. They measure time to each method's accepted endpoint, not time to a common first threshold.

## What can be checked here

The offline verifier reads a reduced export of the historical run records. It checks selection, arm order, binary and input hash consistency, settings, outcome checks, repeated output hashes and the two summary calculations. It cannot remeasure time or reconstruct geometry from checksums. The source patch passed a separate historical clean build and 11 assembly tests. On two controls, default8 and holdout-29, nine files per case matched their reference hashes. The instrumented and clean application hashes differ. Treat the new two-arm runner as an independent follow-up.
