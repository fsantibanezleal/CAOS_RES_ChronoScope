# Reproduce temporally validated combinations

The [fixed protocol](../design/features/validated-combinations/requirements.md) was
committed before the new external outcomes. ContextMemoryCV chooses context shrinkage
and temperature; ValidationMix also considers regularized convex stacking. Both use
only completed historical targets for selection. The original ContextMemory result
remains a separate, unchanged experiment.

## Source and environment identities

New provider-bound runs use the exact CPU dependencies in `requirements-combinations.txt`,
including ForecastScope 0.1.5 and the schema validator. The retained historical audit records
NumPy 2.4.6, SciPy 1.15.3, StatsForecast 2.0.3 and Numba 0.68.1. Its original
Python/platform context was not retained. The current qualified preflight context is a
separate observation. No GPU, neural training or pretrained inference is used in this study.
Recursive reference loops are compiled without fast-math transformations; independent
expert parity tests protect their equations, grids and initialization.

Acquire the CC BY 4.0 ZIPs from the official Monash records:

| Collection | Record | Source identities | Horizon | Seasonal lag |
|---|---|---|---|---|
| M4 Weekly | [4656522](https://zenodo.org/records/4656522) | 359 | 13 | 52 |
| M3 Monthly | [4656298](https://zenodo.org/records/4656298) | 1,428 | 18 | 12 |

The [study index](../../data/derived/validated-combinations.json) retains the exact
ZIP/TSF SHA-256 values and source provenance. Verify the downloaded and extracted
bytes before running. Keep raw inputs, per-series caches and full candidate output
outside the repository. The runner binds TSF bytes, scientific source hashes,
protocol and package versions into its cache identity. The fixed protocol also requires
the two TSF hashes retained by the admitted study; a different same-count collection
cannot acquire those collections' identity by reusing their filenames.

The new v2 binding adds the complete installed ForecastScope package payload, Python
and platform versions, CPU worker count and thread limits. It hashes the actual provider,
the TSF parser and the local orchestration sources. Local import shims alone are not a
numerical implementation identity. These new records describe new runs; the published
historical audit keeps its original source/dependency receipt and schema.

Every scientific command starts in a fresh process. Before importing ForecastScope,
it captures the installed source inventory and installs a provider-specific source loader.
That loader compiles the exact bound Python source rather than accepting a timestamp-valid
cached bytecode file. Every worker uses the same cold spawn path. Import locations,
provider bytes and the parent binding are checked before and after per-series work and
before result publication. Existing provider caches are preserved. The current provider
is pure Python over its numerical dependencies; an unsupported compiled provider module
is refused until its execution binding is separately designed and reviewed.

The checks detect persistent source changes at these boundaries. They do not lock every
file against other processes, and do not establish protection against a transient
change-and-restore or arbitrary in-memory mutation. NumPy, SciPy, StatsForecast and Numba
are recorded by distribution version; this is not a per-binary hash of the whole Python
environment. The declared precision, algorithm and independent numerical tests remain
necessary alongside provenance.

The forward index scopes its `packages` and `runtime` fields to the external study.
Before recomputing selected development cases, the exporter requires the same numerical
dependency versions and Python/platform/configured-thread profile. It records a separate
`selected_case_execution` with its actual serial worker setting. The exporter checks that
profile again before publication; a changed environment cannot inherit another run's labels.

## Execute and independently admit

Substitute external paths in these commands, from the repository root:

```text
python -m pip install -r requirements-combinations.txt
python scripts/run_combination_study.py --source-root <external-tsf-folder> --cache <external-cache> --output <external-result.json> --workers 4 --preflight-only
python scripts/run_combination_study.py --source-root <external-tsf-folder> --cache <external-cache> --output <external-result.json> --workers 4
python scripts/check_combination_study.py <external-result.json> --source-root <external-tsf-folder>
```

Completion requires the explicit `COMBINATION_STUDY_COMPLETE` marker and a successful
checker exit. A method failure stops the run. Every source identity remains admitted
or excluded with a reason; no difficult method or series is silently removed.
The recorded reason for all 65 weekly exclusions is the combined category
`nonfinite observations or no eligible origin`; a finer breakdown requires source-specific evidence.
Six exact monthly duplicates retain their representatives. The final inventory has
1,716 admitted series, 4,429 origins and 53,148 twelve-method forecasts.

The full numerical audit is also retained at
`manuscripts/context-memory/evidence/external-evaluation.json.gz`. Decompress it into
external scratch and run the same checker with the checksum-identified TSF sources.
It reconstructs prefixes, targets, scales, exclusions and temporal schedules, recomputes
every score, reconstructs mixtures from expert paths/weights, checks historical candidate
selection and aggregates origins within series before weighting series equally.

## Browser, lessons and interpretation

The app loads a compact index and only the selected per-series document. Browser paths
retain eight decimal places; the compressed audit retains full floating-point output.
`frontend/scripts/check-combinations-ui.mjs`, with `GATE_URL` set to the preview or
canonical origin, exercises each collection, first/last admitted series, every available
origin and every method in both languages/themes at phone and desktop widths. It compares
displayed MASE values with the served numerical records and checks excluded inventories.
The complete shell browser matrix is a separate release check.

The new English and Spanish temporal-validation lessons fit the algorithms on all
fifteen development prefixes. All eighteen retained lessons are executed and independently
reproduced with `scripts/run_notebooks.py --check --tmp <external-scratch>`. The lessons
distinguish these reused development cases from the external weekly/monthly study.

Both variants improve point error against RecencyMean in each external collection.
AutoTheta remains better on monthly point error and both collections' interval scores.
Changing context shrinkage, temperature and validation together does not isolate a
benefit of context similarity. These finite-collection results establish neither
population superiority, calibrated uncertainty, operational benefit nor priority for
established forecast-combination principles. The [published manuscript set](../../manuscripts/README.md)
reports the complete comparisons and limitations.
