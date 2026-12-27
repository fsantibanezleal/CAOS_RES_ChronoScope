"""Stage a compact browser index, per-series paths and complete compressed audit."""

from __future__ import annotations

import argparse
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data-pipeline"))
for variable in ('NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ.setdefault(variable, '1')
from numerical_provider_identity import (  # noqa: E402
    capture_cold_provider, numerical_dependency_versions,
    numerical_runtime_profile, require_external_path, verify_numerical_provider)  # noqa: E402

_CLI_PROVIDER_BASELINE = capture_cold_provider() if __name__ == '__main__' else None
_OUTPUT_ROOT = None
_EXPORT_ENVIRONMENT = None

import numpy as np  # noqa: E402
from engine.model.context_memory import fit_context_memory  # noqa: E402
from engine.model.forecasters import METHODS, gaussian_quantiles  # noqa: E402
from engine.model.validated_combination import fit_validated  # noqa: E402
from engine.reevaluation import metrics  # noqa: E402
from accelerate_expert_loops import enable  # noqa: E402
from check_combination_study import validate  # noqa: E402


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_export_provider():
    if _CLI_PROVIDER_BASELINE is None:
        raise ValueError('Scientific export requires a cold CLI process, not in-process module reuse')
    verify_numerical_provider(_CLI_PROVIDER_BASELINE)
    if _EXPORT_ENVIRONMENT is not None and capture_export_environment() != _EXPORT_ENVIRONMENT:
        raise ValueError('Exporter numerical dependency or runtime profile changed')


def capture_export_environment():
    return {'packages': numerical_dependency_versions(), 'runtime': numerical_runtime_profile(1)}


def verify_study_environment(document):
    actual = capture_export_environment()
    if actual['packages'] != document['packages']:
        raise ValueError('Exporter numerical dependency versions differ from the external study')
    if actual['runtime'] != {**document['runtime'], 'workers': 1}:
        raise ValueError('Exporter numerical runtime profile differs from the external study')
    return actual


def staged_path(path):
    resolved = require_external_path(path, ROOT, 'Export destination')
    if _OUTPUT_ROOT is None or not resolved.is_relative_to(_OUTPUT_ROOT):
        raise ValueError('Export destination escapes its staging root')
    return resolved


def write(path, value):
    verify_export_provider()
    path = staged_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = staged_path(path.with_suffix(path.suffix + '.tmp'))
    temporary.write_text(
        json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )
    verify_export_provider()
    staged_path(path)
    temporary.replace(path)


def selected_cases():
    comparison = json.loads((ROOT / "data/derived/reevaluation.json").read_text(encoding="utf-8"))
    rows = []
    for case in comparison["cases"]:
        y, actual = np.array(case["history"]), np.array(case["actual"])
        m, h = case["seasonality"], case["horizon"]
        forecasts = []
        for name, _, fn in METHODS:
            q = gaussian_quantiles(*fn(y, m, h), (0.1, 0.5, 0.9))
            forecasts.append(
                {
                    "name": name,
                    "quantiles": q.tolist(),
                    "metrics": metrics(y, actual, q[:, 1], q[:, 0], q[:, 2], m),
                }
            )
        for name, mode in [
            ("ContextMemory", "context"),
            ("RecencyMean", "recency"),
            ("EqualMean", "uniform"),
            ("ContextMemoryCV", None),
            ("ValidationMix", None),
        ]:
            fit = (
                fit_context_memory(y, m, h, mode=mode)
                if mode
                else fit_validated(y, m, h, stacking=name == "ValidationMix")
            )
            q = fit.quantiles
            model = {
                "name": name,
                "quantiles": q.tolist(),
                "metrics": metrics(y, actual, q[:, 1], q[:, 0], q[:, 2], m),
                "weights": fit.weights.tolist(),
                "memory_origins": list(fit.origins),
            }
            if mode is None:
                model.update(
                    selected=fit.selected, validation=fit.candidates, validation_splits=fit.validation_splits
                )
            forecasts.append(model)
        rows.append(
            {
                "id": case["case_id"],
                "dataset": "selected_cases",
                "source_n": len(y) + h,
                "sequence_sha256": sha(np.r_[y, actual].astype("<f8").tobytes()),
                "origins": [
                    {
                        "origin": len(y),
                        "prefix_start": 0,
                        "prefix_length": len(y),
                        "prefix_sha256": sha(y.astype("<f8").tobytes()),
                        "scale": float(np.mean(abs(y[m:] - y[:-m]))),
                        "actual": actual.tolist(),
                        "methods": forecasts,
                    }
                ],
                "seasonality": m,
                "horizon": h,
            }
        )
    return rows


def cohort(rows):
    admitted = [r for r in rows if not r.get("excluded")]
    names = [m["name"] for m in admitted[0]["origins"][0]["methods"]]
    summary = []
    for name in names:
        values = []
        for row in admitted:
            scores = [next(m["metrics"] for m in o["methods"] if m["name"] == name) for o in row["origins"]]
            values.append(
                {
                    k: float(np.mean([s[k] for s in scores]))
                    for k in ["mase", "mae", "coverage", "mean_width", "msis"]
                }
            )
        summary.append(
            {
                "name": name,
                "series": len(values),
                **{k: float(np.mean([v[k] for v in values])) for k in values[0]},
            }
        )
    selected = Counter()
    for row in admitted:
        for origin in row["origins"]:
            for model in origin["methods"]:
                if "selected" in model:
                    selected[model["name"] + ":" + str(tuple(model["selected"]))] += 1
    return {
        "inventory": len(rows),
        "admitted": len(admitted),
        "excluded": len(rows) - len(admitted),
        "exclusion_reasons": dict(Counter(r["excluded"] for r in rows if r.get("excluded"))),
        "origins": sum(len(r["origins"]) for r in admitted),
        "summary": summary,
        "selection_counts": dict(selected),
    }


def main():
    global _OUTPUT_ROOT, _EXPORT_ENVIRONMENT
    verify_export_provider()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--source-root", type=Path, required=True)
    p.add_argument("--output-root", type=Path, required=True)
    args = p.parse_args()
    args.output_root = require_external_path(args.output_root, ROOT, 'Export output')
    if args.output_root.exists() and any(args.output_root.iterdir()):
        raise ValueError('Export staging root must be empty; choose a fresh external destination')
    _OUTPUT_ROOT = args.output_root
    raw = args.results.read_bytes()
    document = json.loads(raw)
    provider = document.get('numerical_provider')
    if not provider:
        raise ValueError('Study has no numerical-provider binding; use its archived exporter and environment')
    verify_numerical_provider(provider)
    if provider != _CLI_PROVIDER_BASELINE:
        raise ValueError('Study differs from the exporter cold numerical-provider baseline')
    if document.get('packages', {}).get('forecastscope') != provider['version']:
        raise ValueError('Study package version differs from its numerical-provider binding')
    receipt = validate(document, args.source_root, require_current_sources=True)
    _EXPORT_ENVIRONMENT = verify_study_environment(document)
    os.environ.setdefault("NUMBA_CACHE_DIR", str(args.output_root / "numba-cache"))
    enable()
    rows = document["series"] + selected_cases()
    verify_export_provider()
    names = {
        "m4_weekly": "M4 Weekly",
        "m3_monthly": "M3 Monthly",
        "selected_cases": "Selected development cases",
    }
    index = {
        "schema": "chronoscope.combination-index/v1",
        "complete": True,
        "identity": document["identity"],
        "protocol": document["protocol"],
        "code_sha256": document["code_sha256"],
        "export_code_sha256": sha(Path(__file__).read_bytes()),
        "packages": document["packages"],
        'numerical_provider': provider,
        'runtime': document['runtime'],
        'selected_case_execution': _EXPORT_ENVIRONMENT,
        "selected_case_source_sha256": sha((ROOT / "data/derived/reevaluation.json").read_bytes()),
        "cohorts": [
            {"id": k, "name": name, **cohort([r for r in rows if r["dataset"] == k])}
            for k, name in names.items()
        ],
        "cases": [],
        "sources": {},
        "browser_forecast_decimals": 8,
    }
    for dataset, config in document["datasets"].items():
        source = args.source_root / config["file"]
        archive = source.with_suffix(".zip")
        index["sources"][dataset] = {
            "doi": f"10.5281/zenodo.{config['record']}",
            "license": "CC-BY-4.0",
            "tsf_sha256": sha(source.read_bytes()),
            "zip_sha256": sha(archive.read_bytes()),
            "horizon": config["horizon"],
            "seasonality": config["seasonality"],
        }
    for row in rows:
        path = f"combinations/{row['dataset']}/{row['id']}.json"
        entry = {k: row[k] for k in ["id", "dataset", "source_n"]}
        entry.update(path=path, origins=len(row["origins"]))
        if row.get("excluded"):
            entry["excluded"] = row["excluded"]
        index["cases"].append(entry)
        compact = {k: v for k, v in row.items() if k not in ["seconds", "start_timestamp"]}
        compact["schema"] = "chronoscope.combination-case/v1"
        compact["origins"] = []
        for original in row["origins"]:
            origin = {k: v for k, v in original.items() if k not in ["methods", "warning_categories"]}
            origin["methods"] = []
            for original_model in original["methods"]:
                model = {
                    k: v for k, v in original_model.items() if k not in ["validation", "validation_splits"]
                }
                model["quantiles"] = np.round(model["quantiles"], 8).tolist()
                if "validation" in original_model:
                    model["validation_blocks"] = original_model["validation"][0]["validation_blocks"]
                origin["methods"].append(model)
            compact["origins"].append(origin)
        write(args.output_root / "data/derived" / path, compact)
    evidence = Path("manuscripts/context-memory/evidence/external-evaluation.json.gz")
    payload = gzip.compress(raw, compresslevel=9, mtime=0)
    audit = staged_path(args.output_root / evidence)
    audit.parent.mkdir(parents=True, exist_ok=True)
    temporary = staged_path(audit.with_suffix(audit.suffix + '.tmp'))
    temporary.write_bytes(payload)
    verify_export_provider()
    staged_path(audit)
    temporary.replace(audit)
    index["audit"] = {
        "path": evidence.as_posix(),
        "sha256": sha(payload),
        "uncompressed_sha256": sha(raw),
        "scope": "Complete external per-origin forecasts, candidate validation scores, temporal splits and weights.",
    }
    write(args.output_root / "data/derived/validated-combinations.json", index)
    write(args.output_root / "admission.json", receipt)
    print(
        json.dumps(
            {
                "ok": True,
                "cases": len(rows),
                "compressed_audit_bytes": len(payload),
                "cohorts": index["cohorts"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
