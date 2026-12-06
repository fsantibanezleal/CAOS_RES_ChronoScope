"""Evaluate fixed prefix-validated combinations on complete new external corpora.

Raw sources and resumable per-series audits live outside the repository. A cache
identity binds source bytes, protocol, implementation and dependency versions.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import warnings

for variable in ("NUMBA_NUM_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(variable, "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))

from numerical_provider_identity import (  # noqa: E402
    capture_cold_provider, numerical_dependency_versions,
    numerical_provider_identity, numerical_runtime_profile, require_external_path, verify_numerical_provider)  # noqa: E402

# A scientific CLI and every spawned worker capture disk bytes before engine imports.
# Importing this module remains useful for pure helper tests, not scientific execution.
_CLI_PROVIDER_BASELINE = capture_cold_provider() if __name__ in {'__main__', '__mp_main__'} else None
_ACTIVE_PROVIDER = None
_ACTIVE_ENVIRONMENT = None

import numpy as np  # noqa: E402
from engine.model.context_memory import fit_context_memory  # noqa: E402
from engine.model.forecasters import METHODS, gaussian_quantiles  # noqa: E402
from engine.model.validated_combination import fit_validated  # noqa: E402
from engine.reevaluation import metrics  # noqa: E402
from run_forecastability_study import series_from_tsf  # noqa: E402
from accelerate_expert_loops import enable as accelerate  # noqa: E402
from check_combination_study import validate_binding  # noqa: E402

DATASETS = {
    "m4_weekly": {"record": 4656522, "file": "m4_weekly_dataset.tsf", "count": 359, "horizon": 13, "seasonality": 52},
    "m3_monthly": {"record": 4656298, "file": "m3_monthly_dataset.tsf", "count": 1428, "horizon": 18, "seasonality": 12},
}
PROTOCOL = {"context_cap": 512, "max_origins": 3, "scale": "seasonal difference of the supplied prefix",
            "loop_execution": "unchanged recursive expert loops compiled by Numba without fastmath; reference parity tested",
            "primary": "ValidationMix versus RecencyMean mean series MASE, separately per dataset",
            "selection": "completed historical targets only; no outer target selects a configuration"}
SOURCE_FILES = ["scripts/run_combination_study.py", "data-pipeline/engine/model/validated_combination.py",
                "scripts/numerical_provider_identity.py",
                "scripts/run_forecastability_study.py",
                "scripts/accelerate_expert_loops.py",
                "data-pipeline/engine/model/context_memory.py", "data-pipeline/engine/model/forecasters.py",
                "data-pipeline/engine/reevaluation.py"]
NAMES = [*(name for name, _, _ in METHODS), "AutoETS", "AutoTheta", "ContextMemory", "RecencyMean", "EqualMean", "ContextMemoryCV", "ValidationMix"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_provider_state(expected=None):
    if _CLI_PROVIDER_BASELINE is None:
        raise ValueError('Scientific execution requires a cold CLI process, not in-process module reuse')
    expected = expected or _ACTIVE_PROVIDER or _CLI_PROVIDER_BASELINE
    if _CLI_PROVIDER_BASELINE != expected:
        raise ValueError('Worker cold provider baseline differs from the parent study')
    verify_numerical_provider(expected)
    if _ACTIVE_ENVIRONMENT is not None:
        if numerical_dependency_versions() != _ACTIVE_ENVIRONMENT['packages']:
            raise ValueError('Numerical dependency versions changed during the study')
        if numerical_runtime_profile(_ACTIVE_ENVIRONMENT['runtime']['workers']) != _ACTIVE_ENVIRONMENT['runtime']:
            raise ValueError('Numerical runtime profile changed during the study')


def initialize_worker(expected, environment):
    global _ACTIVE_PROVIDER, _ACTIVE_ENVIRONMENT
    _ACTIVE_ENVIRONMENT = environment
    verify_provider_state(expected)
    _ACTIVE_PROVIDER = expected


def write(path, value):
    verify_provider_state()
    path = require_external_path(path, ROOT, 'Study destination')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = require_external_path(path.with_suffix('.tmp'), ROOT, 'Study temporary destination')
    temporary.write_text(json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    verify_provider_state()
    require_external_path(path, ROOT, 'Study destination')
    temporary.replace(path)


def schedule(length, horizon, seasonality):
    minimum = max(2 * seasonality, 2 * horizon + 8, 24)
    return tuple(o for o in (length - j * horizon for j in (3, 2, 1)) if o >= minimum)


def evaluate(job):
    verify_provider_state()
    result = _evaluate(job)
    verify_provider_state()
    return result


def _evaluate(job):
    dataset, name, timestamp, y, destination = job
    if not isinstance(name, str) or Path(name).name != name or name in {'.', '..'}:
        raise ValueError('Unsafe series identifier for a cached forecast')
    path = require_external_path(Path(destination) / dataset / (name + '.json'), ROOT, 'Cached forecast')
    if path.parent != (Path(destination) / dataset).resolve():
        raise ValueError('Cached forecast escapes its dataset namespace')
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    accelerate()
    spec = DATASETS[dataset]
    h, m = spec["horizon"], spec["seasonality"]
    row = {"id": name, "dataset": dataset, "start_timestamp": timestamp, "source_n": len(y),
           "sequence_sha256": hashlib.sha256(np.asarray(y, dtype="<f8").tobytes()).hexdigest(), "origins": []}
    origins = schedule(len(y), h, m)
    if not np.isfinite(y).all() or not origins:
        row["excluded"] = "nonfinite observations or no eligible origin"
        write(path, row)
        return row
    started = time.perf_counter()
    for origin in origins:
        prefix = np.asarray(y[max(0, origin-PROTOCOL["context_cap"]):origin])
        actual = np.asarray(y[origin:origin+h])
        scale = float(np.mean(abs(prefix[m:] - prefix[:-m])))
        if not np.isfinite(scale) or scale <= 1e-12:
            row["excluded"] = "unavailable seasonal MASE scale at an outer origin"
            write(path, row)
            return row
        result = {"origin": origin, "prefix_start": max(0, origin-len(prefix)), "prefix_length": len(prefix),
                  "prefix_sha256": hashlib.sha256(prefix.astype('<f8').tobytes()).hexdigest(),
                  "scale": scale, "actual": actual.tolist(), "methods": []}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            forecasts = {}
            for name_, _, fn in METHODS:
                forecasts[name_] = (gaussian_quantiles(*fn(prefix, m, h), (.1, .5, .9)), {})
            from statsforecast.models import AutoETS, AutoTheta
            for model_name, model_class in (("AutoETS", AutoETS), ("AutoTheta", AutoTheta)):
                model = model_class(season_length=m)
                model.fit(prefix)
                p = model.predict(h, level=[80])
                forecasts[model_name] = (np.column_stack([p['lo-80'], p['mean'], p['hi-80']]), {})
            for model_name, mode in (("ContextMemory", "context"), ("RecencyMean", "recency"), ("EqualMean", "uniform")):
                fit = fit_context_memory(prefix, m, h, mode=mode)
                forecasts[model_name] = (fit.quantiles, {"weights": fit.weights.tolist(), "memory_origins": list(fit.origins)})
            for model_name, stacking in (("ContextMemoryCV", False), ("ValidationMix", True)):
                fit = fit_validated(prefix, m, h, stacking=stacking)
                forecasts[model_name] = (fit.quantiles, {"weights": fit.weights.tolist(), "selected": fit.selected,
                    "validation": fit.candidates, "validation_splits": fit.validation_splits, "memory_origins": fit.origins})
            for model_name in NAMES:
                q, details = forecasts[model_name]
                assert q.shape == (h, 3) and np.isfinite(q).all() and np.all(np.diff(q, axis=1) >= 0), model_name
                score = metrics(prefix, actual, q[:, 1], q[:, 0], q[:, 2], m)
                result["methods"].append({"name": model_name, "quantiles": q.tolist(), "metrics": score, **details})
            result["warning_categories"] = sorted({type(w.message).__name__ for w in caught})
        row["origins"].append(result)
    row["seconds"] = time.perf_counter()-started
    write(path, row)
    return row


def summary(rows):
    result = {}
    admitted = [r for r in rows if not r.get("excluded")]
    for name in NAMES:
        values = []
        for row in admitted:
            origins = [next(m["metrics"] for m in o["methods"] if m["name"] == name) for o in row["origins"]]
            values.append({k: float(np.mean([o[k] for o in origins])) for k in ("mase", "mae", "coverage", "mean_width", "msis")})
        result[name] = {"series": len(values), **{k: float(np.mean([v[k] for v in values])) for k in values[0]}} if values else {"series": 0}
    return result


def main():
    global _ACTIVE_PROVIDER, _ACTIVE_ENVIRONMENT
    verify_provider_state()
    _ACTIVE_PROVIDER = _CLI_PROVIDER_BASELINE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument('--preflight-only', action='store_true', help='Verify source/protocol/provider bindings without forecasts or result writes')
    args = parser.parse_args()
    args.source_root = require_external_path(args.source_root, ROOT, 'Source root')
    args.cache = require_external_path(args.cache, ROOT, 'Cache')
    args.output = require_external_path(args.output, ROOT, 'Result output')
    if args.workers < 1:
        raise ValueError('Worker count must be positive')
    source_hashes = {p: digest(ROOT/p) for p in SOURCE_FILES}
    input_hashes = {k: digest(args.source_root/v["file"]) for k, v in DATASETS.items()}
    provider = numerical_provider_identity()
    versions = numerical_dependency_versions()
    if versions['forecastscope'] != provider['version']:
        raise ValueError('Numerical provider metadata changed during study initialization')
    runtime = numerical_runtime_profile(args.workers)
    _ACTIVE_ENVIRONMENT = {'packages': versions, 'runtime': runtime}
    binding = {"protocol": PROTOCOL, "datasets": DATASETS, "code_sha256": source_hashes,
               "input_sha256": input_hashes, "packages": versions, "numerical_provider": provider,
               'runtime': runtime}
    identity = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    validate_binding({'schema': 'chronoscope.validated-combinations/v2', 'identity': identity, **binding},
                     require_current_sources=True)
    if getattr(args, 'preflight_only', False):
        print(json.dumps({'ok': True, 'exit': 'COMBINATION_PREFLIGHT_COMPLETE', 'identity': identity,
                          'numerical_provider': provider, 'runtime': runtime, 'forecast_origins': 0}), flush=True)
        return
    cache = args.cache / identity
    os.environ["NUMBA_CACHE_DIR"] = str(args.cache / "numba-cache")
    jobs, duplicate_rows, seen = [], [], {}
    for dataset, config in DATASETS.items():
        inventory = list(series_from_tsf(args.source_root/config["file"]))
        assert len(inventory) == config["count"], (dataset, len(inventory))
        for name, timestamp, y in inventory:
            sequence = hashlib.sha256(np.asarray(y, dtype='<f8').tobytes()).hexdigest()
            if sequence in seen:
                duplicate_rows.append({"id": name, "dataset": dataset, "source_n": len(y), "sequence_sha256": sequence,
                                       "excluded": "exact duplicate", "representative": seen[sequence], "origins": []})
            else:
                seen[sequence] = dataset + "/" + name
                jobs.append((dataset, name, timestamp, y, str(cache)))
    rows = list(duplicate_rows)
    print(json.dumps({"identity": identity, "inventory": sum(c['count'] for c in DATASETS.values()),
                      "unique_jobs": len(jobs), "duplicates": len(duplicate_rows)}), flush=True)
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context('spawn'),
                             initializer=initialize_worker,
                             initargs=(provider, _ACTIVE_ENVIRONMENT)) as pool:
        futures = {pool.submit(evaluate, job): job[:2] for job in jobs}
        for n, future in enumerate(as_completed(futures), 1):
            row = future.result()  # a method failure fails the run; no silent comparator removal
            rows.append(row)
            if n % 20 == 0 or n == len(jobs):
                print(f"{n}/{len(jobs)} series completed; latest {row['dataset']}/{row['id']}", flush=True)
    rows.sort(key=lambda r: (r['dataset'], r['id']))
    output = {"schema": "chronoscope.validated-combinations/v2", "identity": identity, **binding,
              "summaries": {k: summary([r for r in rows if r['dataset'] == k]) for k in DATASETS}, "series": rows}
    write(args.output, output)
    print(json.dumps({"ok": True, "exit": "COMBINATION_STUDY_COMPLETE", "output": str(args.output),
                      "series": len(rows), "summaries": output['summaries']}), flush=True)


if __name__ == "__main__":
    main()
