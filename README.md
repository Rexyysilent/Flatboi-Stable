# Flatboi Stable

**Faster CPU flattening for full-resolution TIFXYZ surfaces.** This opt-in path for [ScrollPrize Villa](https://github.com/ScrollPrize/villa/tree/659e2fadb836d44063ed831d85517154ec852f11) adds a grid L-BFGS solver and checks the flattened surface for overlap before export. It keeps the local TIFXYZ workflow and four diagnostic heatmaps.

On six preselected surfaces from PHerc. 1667 and PHerc. Paris 4, Stable ran **7.75× faster at the median** than the pinned stock SLIM application and used **77.4% less peak memory** at the median. All six retained full support and had lower area-weighted distortion. Worst local stretch increased on one chart.

![Paired CPU timings and peak memory for all six surfaces](figures/benchmark.png)

The largest chart in this comparison, PHerc1667-10, had 197,004 referenced vertices. Median elapsed time fell from 16.11 s to 2.44 s. The Stable audit found one crossing before repair and passed coverage after repair and rounding. This is why the implementation checks the exported geometry as well as the optimizer's progress.

## Try it in under a minute

From this directory, run the following offline checks. The first requires only Python 3.10 or later. The second requires a C++20 compiler on Linux. Neither downloads a scan.

```sh
sha256sum -c SHA256SUMS
python3 -B tools/verify.py
python3 -B tools/smoke.py
```

The verifier recomputes timing and memory statistics from [120 recorded runs](evidence/measurements.json). The C++ smoke test extracts the actual coverage header from the patch, checks its digest, then runs eight synthetic cases. Two cases demonstrate why testing each triangle's orientation alone misses overlap.

## Use Stable on a local surface

Build both applications using the [build and reproduction guide](REPRODUCE.md). In the following example, replace the input path with a local surface directory and use a new output directory.

```sh
mkdir demo
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PASTIX_NUM_THREADS=4 FLATBOI_HEAT_THREADS=4
work/stable-build/bin/flatboi /path/to/input.tifxyz \
  --output="$PWD/demo/surface.tifxyz" --keep=100 240 \
  symmetric_dirichlet --tol=1e-12 --grid-lbfgs
```

Require success, the XYZ triplet, the energy trace, all four heatmaps and a valid `demo/surface.tifxyz_endpoint.json`. Check `strictly_converged=true`, `iteration_limit_accepted=false`, `coverage_after_snap="passed"` and positive `snap_min_signed_det`. An incomplete run should be discarded. Retain the original input. If the guard refuses an output, review the diagnostics or run stock SLIM separately.

## What the timing covers

The measurement includes process startup, reading the full surface, optimization, any recovery, diagnostics, rasterization and file output. The separate geometry audit and CT rendering are outside the clock. The median paired ratios range from **6.56× to 10.34×** on the six charts. These are measurements of two application configurations with different stopping policies. The solver, reader and diagnostic improvements contribute together.

The experiment used instrumented builds. The [standalone patch](flatboi-stable-v1.patch) has separate clean-build controls. A new build can differ across compilers and libraries. See the [method, chart selection and failure analysis](METHOD.md), [full precision table](evidence/summary.csv) and [source notes](SOURCES.md).

The work addresses the cost of flattening an existing segmentation. It does not establish better text recognition, segmentation accuracy or full-scroll throughput.
