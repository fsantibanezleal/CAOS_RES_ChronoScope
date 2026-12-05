# Which local shapes repeat in the break case?

**Level:** 1. **Prerequisites:** Basic Python and reading charts. **Reading time:** 30 minutes.

**Question:** Can we identify repeated windows without confusing their original positions with a reduced display axis? This lesson follows the structural-break case from its complete observations to a Matrix Profile, a motif pair and candidate segmentation boundaries. The question concerns similarity of local shapes. It does not ask whether an unusual value is dangerous, whether a boundary is a proven change in the generator, or whether an online detector could have issued an alarm at that position.

## Objectives

Keep a window start on the original axis, distinguish shape distance from amplitude and inspect an independently computed profile. Explain why a requested regime count is not a discovered count of true changes.

## Setup

Create an isolated environment and install the exact lesson dependencies below. These package versions identify the numerical environment used for the committed outputs. The lesson reads the small admitted case artifact and performs its own diagnostic calls; it does not download the full benchmark corpus or require a model checkpoint. Keep the source sequence and its observation indices together when comparing the calculated windows with the plotted data.

```sh
{{PINS}}
```

<!-- code: setup -->

## Data

The mechanism illustration is the synthetic BRKV_level_shift sequence in `data/derived/BRKV_level_shift/analysis.json`, generated with seed 42 by ChronoScope's `data-pipeline/engine/cases/forecast_cases.py` under MIT. Its field sequence.values retains all 300 generated observations and their original index. Its boundaries are retrospective diagnostics, not measured change-point labels. A second actual API run below uses the authentic UCI MT_010 electricity excerpt (`data/examples/electricity_sample.csv`, https://doi.org/10.24432/C58C86, CC BY 4.0): y sums four 15-minute power readings, in kW-sum source units, per hourly label.

<!-- code: data -->

## Method

The case contains three hundred original observations. A window of twenty-four observations moves one position at a time, producing 277 window starts. Every window is centered and divided by its own population standard deviation before distance is measured. Consequently, two windows can have similar normalized shapes even when their absolute levels differ substantially. A change in level is not automatically a shape discord under this definition, and an amplitude threshold would answer a different question.

<!-- code: profile -->

The self-join excludes nearby trivial matches within a radius of six starts. Without that exclusion, a window could choose itself or a heavily overlapping shifted copy, creating a misleadingly small distance. The motif pair additionally requires non-overlapping windows. Discord candidates are selected by large nearest-neighbor distances, with their query windows separated from one another. Their rank is descriptive: a distance has no calibrated false-alarm probability attached to it.

<!-- code: profile_reference -->

The independent library call exposes the same exact distance profile. Agreement here checks the product adapter's distance extraction on an actual case; the small exhaustive-distance test in the repository supplies a separate numerical oracle. This lesson does not replace that test with an assertion about an attractive picture. Inspect both the distance vector and the integer start positions when considering whether two highlighted windows really refer to the intended observations.

<!-- code: sequence -->

FLUSS reads nearest-neighbor arcs and constructs a corrected arc curve. The product asks for three candidate regimes and reports their internal boundaries. It is given a count, not the generator's known break locations. This distinction matters: the requested number of regimes must not be presented as an estimate of how many true changes exist. The boundaries use the complete sequence and therefore describe a retrospective analysis rather than information available at an earlier prediction origin.

A second window of twelve observations tests sensitivity to the declared local shape scale. It is a diagnostic comparison, not a search for the most favorable annotation.

<!-- code: sensitivity -->

### Sensitivity to window length

Write $z_i(k)$ for observation $k$ in the window beginning at $i$, centered and scaled using that window. For nonconstant windows the profile at start $i$ is

$$
P_m(i)=\min_{|i-j|>\lceil m/4\rceil}
\sqrt{\sum_{k=0}^{m-1}(z_i(k)-z_j(k))^2}.
$$

Each candidate distance adds $m$ squared differences. The following figure divides $P_m$ by $\sqrt m$, so its vertical axis represents root mean square disagreement per normalized observation. Both curves use original start indices. Their eligible matches still differ because changing the window changes the sampled shape, the exclusion radius and how many complete windows fit before the record ends.

<!-- code: profile_scale_plot -->

Read large differences between curves as sensitivity to the representation. For a minimum that moves, inspect both matching raw intervals and ask whether a short fragment of a longer pattern is repeating elsewhere. For a maximum that moves, inspect whether part of a long window straddles a level change. Neither movement establishes which window is preferable. In operational data the useful duration is chosen from the action, such as detecting a recurring hour of machine behavior. Fix the time scale, segmentation settings and allowed missingness before testing on a reserved sequence. If a detection is meant to be online, at each timestamp use only the windows already available then. A retrospective pattern can be confirmed before or after the event of interest, so record that information boundary.

Save the match index together with the distance. A close numerical distance alone cannot identify which two raw intervals a reader should compare.

## Results

**Answer:** The selected motif windows start at 112 and 232 on the original axis. FLUSS proposes boundaries at 104 and 239 for the requested three regimes. These candidates describe the observed shapes; their positions do not establish known generator breaks or a prospective alarm.

<!-- code: pattern_plot -->

The upper panel keeps the original observation axis and shows the motif intervals against the raw values. The lower panel assigns a distance to each window start, so its final index is smaller than the raw sequence's final index. Read the interval width before comparing a profile feature with a point in the upper panel. A minimum identifies a close eligible neighbor; a maximum identifies a window whose best available neighbor is relatively distant under the declared normalization.

Answer: twenty-four-observation windows generate 277 profile positions from 300 original observations. The printed motif and discord records give the candidate locations for this particular run, while the reference-distance difference verifies their numerical source. These observations support a reproducible description of repeated shapes. They do not establish that a particular discord caused a forecast error, nor that FLUSS recovered every level change. A different window length would define different local patterns and requires a separately described comparison.

### Limitations

Normalization removes mean and scale information intentionally. A rare absolute value may therefore have an ordinary shape match, and a common local pattern may occur at an operationally important level. Near-constant windows need the library's stated convention. The complete constant-sequence case is reported as unavailable because it cannot discriminate shapes. The app's original-axis annotations and window tables retain these distinctions instead of resampling positions into an apparently more precise boundary.

## Summary

A window is an interval with a declared normalization and exclusion policy. Original positions, reference distances and retrospective boundaries together make the pattern claim inspectable.

### Reproduce

Run the notebook from top to bottom in the pinned environment. Compare the printed start positions with the admitted sequence artifact and inspect the repository's exhaustive profile and planted-transition tests. Do not substitute a decimated trace for the original observations: that would change both the local shapes and the units of a window length.

## References

Yeh et al., Matrix Profile I, DOI 10.1109/ICDM.2016.0179. Gharghabi et al., Matrix Profile VIII, DOI 10.1109/ICDM.2017.21. The STUMPY exact self-join and FLUSS tutorials document normalization, exclusion and candidate segmentation behavior.

[STUMPY exact profile tutorial](https://stumpy.readthedocs.io/en/latest/Tutorial_STUMPY_Basics.html).
