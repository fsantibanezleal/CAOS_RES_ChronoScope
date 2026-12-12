# ChronoScope: time-series diagnostics and forecast evaluation

[![CI](https://img.shields.io/github/actions/workflow/status/fsantibanezleal/CAOS_RES_ChronoScope/ci.yml?branch=main&label=CI)](https://github.com/fsantibanezleal/CAOS_RES_ChronoScope/actions)
[![License](https://img.shields.io/github/license/fsantibanezleal/CAOS_RES_ChronoScope)](LICENSE)
[![Version](https://img.shields.io/github/v/tag/fsantibanezleal/CAOS_RES_ChronoScope?label=version&sort=semver)](https://github.com/fsantibanezleal/CAOS_RES_ChronoScope/tags)
[![App](https://img.shields.io/badge/app-online-2ea44f)](https://chronoscope.fasl-work.com)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.21508920-blue)](https://doi.org/10.5281/zenodo.21508920)

**Live app: <https://chronoscope.fasl-work.com>**

Current software candidate: **0.27.002**. The updated technical report v0.27.002 ([DOI 10.5281/zenodo.24891064](https://doi.org/10.5281/zenodo.24891064)) and forecast-combination manuscript v0.4 ([DOI 10.5281/zenodo.24891130](https://doi.org/10.5281/zenodo.24891130)) document numerical provenance and the retained results. Software release acceptance and deployment of this candidate remain pending.

Preprint (CC-BY-4.0): *"Prequential Evaluation of Adaptive Prediction Intervals:
A Fifteen-Series Replay Study"*, concept DOI
[10.5281/zenodo.21508920](https://doi.org/10.5281/zenodo.21508920) (source in
[`manuscripts/prequential-streaming-conformal/`](manuscripts/prequential-streaming-conformal/)).

ChronoScope lets readers inspect time-series structure and compare forecasts on reproducible cases.
It exposes diagnostic families, including stationarity, autocorrelation, decomposition,
change points, volatility, distribution, complexity and bivariate relationships. The default
comparison replays **22 forecast variants evaluated on common final holdouts** with original
contiguous histories, pinned packages and checkpoint revisions. The earlier comparison
remains available through the study selector.

The [technical report](https://doi.org/10.5281/zenodo.24891064) documents the procedures, data contracts
and validation. The separate [Timestral study](https://github.com/fsantibanezleal/CAOS_RES_ChronoScope/tree/a9b83ea22cbedd1856ab6b5839d95f2caa7f4e4e/docs/research/timestral-v1) evaluates four checkpoint
sizes on fifteen selected blocks and retains all 60 forecast paths.
ContextMemory did not improve mean MASE
over its recency-only ablation. Every case and the negative result remain available. Two further combinations, ContextMemoryCV
and ValidationMix, select settings through causal historical validation. On eligible, deduplicated series from full M4 Weekly
and M3 Monthly inventories, both improve point error against RecencyMean on each admitted
collection. AutoTheta remains better on monthly point error and both collections' interval scores.
The app exposes all twelve methods and 53,148 independently rescored external forecasts.

The [implementation reassessment](docs/research/2026-11-01-method-reevaluation.md) records the
HoltWinters seasonal-phase and finite-history Theta corrections, original unequal rolling-origin
budgets, method provenance and the limits of the comparison. Diagnostic associations do not establish
a causal explanation of model rankings.

- **15 committed cases** (seeded synthetic across regimes + CC-BY real data: UCI Electricity, Beijing
  PM2.5, two real M4/Monash series + noise controls), each baked with the full ladder, the diagnostic
  analysis panel, and a prequential streaming bench.
- **Pretrained reference models**: Chronos-Bolt, Chronos-2, TimesFM 2.5 (pinned Apache-2.0 checkpoints; execution devices recorded per experiment) and
  the retained TiRex-2 0.1.1 reference through Linux/WSL CUDA inference. Newer upstream versions have separate runtime requirements.
  TimesFM 3.0 is [reviewed separately](docs/research/2026-11-22-foundation-update.md); its weights and outputs are not deployed here.
- **Prequential streaming evaluation**: predict, score, then ingest, with an explicit covariate-arrival
  policy and adaptive interval rules (ACI-style / PID-style), implemented through
  the published PyPI package [`preqts`](https://pypi.org/project/preqts/).
- **The web app replays the committed artifacts** (nothing heavy runs in the browser) while five TypeScript rules
  and a fixed normalized linear ONNX graph run in-browser, checked against their Python implementations.

The sequence research extension adds exact Matrix Profile motifs/discords and FLUSS candidates
on original observation indices, multiscale entropy, binary Lempel-Ziv complexity and time-reversal
asymmetry. A separate complete M4 Daily study uses three final origins, forty prefix-only features,
BY correction and disjoint discovery/confirmation series. Its selector is assessed against a
discovery-selected constant and a future-informed oracle. See the [executed protocol and limits](docs/research/2026-11-02-sequence-evidence.md)
and the [bilingual lessons](notebooks/README.md). The [temporal-combination reproduction guide](docs/guides/validated-combinations.md) supplies the separate CPU environment, complete external audit and browser-control checks.

## Quickstart

Copy `.env.example` to `.env` and configure the absolute external environment, data, model and temporary roots before initialization. See [reference setup](docs/guides/notebook-references.md) for the separate seven-model teaching runtime.

```bash
# Numbered scripts have PowerShell equivalents in scripts/local.
./scripts/local/00_install-prereqs.sh
./scripts/local/01_init.sh
# Existing admitted artifacts are sufficient for development.
./scripts/local/03_dev.sh
# Optional generation creates an external candidate; promotion is explicit.
CAOS_TEMP_ROOT=/your/external/scratch ./scripts/local/02_generate-data.sh
```

See [local workflows](scripts/local/README.md) for staged generation and
[fresh model execution](docs/guides/fresh-reevaluation.md) for the separate Linux/GPU
runtime. The default generation path verifies the admitted fresh experiment; it does not
pretend to rerun foundation models. Local scientific tests, notebook reproduction,
frontend checks and the browser matrix are recorded separately from remote delivery.

The [manuscript set](manuscripts/README.md) contains the detailed report, the
forecast-combination paper and the streaming study. The latest published versions
are technical report v0.27.002, combination preprint v0.4 and streaming revision
v2.6, each with a DOI and a bound PDF checksum. Unpublished working revisions under
each manuscript's `next/` folder are labeled separately and do not replace those
published records.


## Areas

| Area | Folder | Status | What it holds |
|---|---|---|---|
| Web | [frontend/](frontend/) | active | Interactive atlas and static app shell integration |
| API | [app/](app/) | dormant: static Pages deployment serves committed artifacts | Optional read-only FastAPI service |
| Core pipelines | [data-pipeline/](data-pipeline/) | active | Forecasting engines analysis stages and artifact export |
| Packages | [ForecastScope on PyPI](https://pypi.org/project/forecastscope/0.1.5/) and [preqts on PyPI](https://pypi.org/project/preqts/) | active | Reusable diagnostics, forecasts, combinations and prequential evaluation; exact versions are pinned |
| Notebooks | [notebooks/](notebooks/) | active | Eighteen English and Spanish forecasting, sequence, corpus, temporal-combination and information-timing lessons |
| Data | [data/](data/) | active | Case inputs provenance and committed derived artifacts |
| Contracts | [docs/contracts/](docs/contracts/) | active | Artifact schemas compatibility and boundary records |
| Documentation | [docs/](docs/) | active | Methods cases architecture and user guides |
| Tests and gates | [tests/](tests/) [scripts/](scripts/) | active | Python TypeScript and artifact validation gates |
| Deploy | [deploy/](deploy/) | active | GitHub Pages target and deployment notes |

## The two data contracts

1. **Ingestion contract: `raw to pipeline`** (`data-pipeline/engine/io/contract.py`): schema, dtypes, missing
   policy, and the per-source **license verdict** (`data-pipeline/engine/data/provenance.py`). The export stage
   enforces it: a local-only-licensed source ships aggregate metrics only, never raw values.
2. **Artifact contract: `pipeline to web`** (`chronoscope.trace/v2`, `chronoscope.analysis/v1`,
   `chronoscope.streaming/v1` + per-case manifests): mirrored in TypeScript
   (`frontend/src/lib/contract.types.ts`); a schema divergence breaks the build, and
   `scripts/check_artifacts.py` (CI) fails on any byte/ladder/feature drift.

## Repo map

| Path | What lives there |
|---|---|
| `data-pipeline/engine/` | path tooling: stages and published diagnostic adapters, engines (statsforecast, mlforecast, neuralforecast, torch-direct, Chronos/TimesFM/TiRex), provenance registry |
| `data/derived/` | the committed per-case artifacts (trace + analysis + streaming + manifests), seed-deterministic, never hand-edited |
| `frontend/` | the React SPA (shared `@fasl-work/caos-app-shell`, uPlot workbench, onnxruntime-web live tier) |
| `docs/` | the wiki: research dossiers, per-family analysis theory, architecture, per-case write-ups, guides |
| `tools/tirex2_wsl/` | the WSL2 lane for TiRex-2 (CUDA-in-WSL bake bridge) |
| `tests/` | Scientific, contract, numerical parity, fresh admission, notebook, guard and planted-defect checks |

## Hard rules

- **Evidence boundaries**: baked artifacts record what is unavailable rather than faking it; the white-noise
  and near-random-walk cases provide limited baseline checks, not proof against all leakage; n_windows per
  method is recorded; local-only data never ships.
- **Reproduction**: seeded lightweight numerical artifacts and notebook outputs have byte checks.
  Fresh GPU runs record packages, checkpoints and execution timings; cross-runtime bitwise identity
  and identical hardware timing are not promised.
- **Tests never write canonical artifacts** (sandboxed via `CHRONOSCOPE_DERIVED_DIR`).

## License

[MIT](LICENSE). Third-party model weights and data keep their own terms: Chronos / TimesFM / TiRex
checkpoints used by the retained experiments are Apache-2.0; UCI Electricity, Beijing PM2.5 and Monash/M4 excerpts ship under CC-BY 4.0
with attribution. Timestral checkpoints retain their Modified MIT terms (see the [dated model review](docs/research/2026-11-22-foundation-update.md) and `docs/data/provenance.md`).
