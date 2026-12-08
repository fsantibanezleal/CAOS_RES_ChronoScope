"""Independently admit complete combination outcomes, paths and temporal schedules."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator
import numpy as np

from source_bindings import fingerprint, implementation_sources
from numerical_provider_identity import combination_fingerprint

ROOT = Path(__file__).resolve().parents[1]
EXPERTS = ("SeasonalNaive", "SES", "Holt", "HoltWinters", "Theta")
METHODS = {*EXPERTS, "AutoETS", "AutoTheta", "ContextMemory", "RecencyMean", "EqualMean",
           "ContextMemoryCV", "ValidationMix"}


def validate_binding(document, *, require_current_sources=False):
    """Admit the complete versioned protocol before reading any numerical inputs."""
    schema = json.loads((ROOT / 'docs/contracts/schemas/combination-run-binding.schema.json').read_text(encoding='utf-8'))
    errors = list(Draft202012Validator(schema).iter_errors(document))
    if errors:
        raise ValueError('Combination binding is invalid: ' + errors[0].message)
    keys = ['protocol', 'datasets', 'code_sha256', 'input_sha256', 'packages']
    legacy = document['schema'] == 'chronoscope.validated-combinations/v1'
    if legacy:
        if require_current_sources:
            raise ValueError('Legacy binding is admitted for rescoring only, not a fresh export')
        receipt = json.loads((ROOT / 'docs/research/provider-migration-source-archive.json').read_text(encoding='utf-8'))
        registered = {value for row in receipt['experiments'].values()
                      for key, value in row.items() if key.startswith('code_binding')}
        if fingerprint(document['code_sha256']) not in registered:
            raise ValueError('Unregistered legacy source inventory in combination binding')
    else:
        keys += ['numerical_provider', 'runtime']
        provider = document['numerical_provider']
        if document['packages']['forecastscope'] != provider['version']:
            raise ValueError('Combination binding provider version differs from its package version')
        for name in provider['files_sha256']:
            if not name.startswith('forecastscope/') or '..' in Path(name).parts or '\\' in name:
                raise ValueError('Unsafe provider path in combination binding')
    expected = combination_fingerprint({key: document[key] for key in keys})
    if document['identity'] != expected:
        raise ValueError('Combination binding identity differs from its recorded protocol and implementation')
    if require_current_sources:
        for name, expected_hash in document['code_sha256'].items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():
                raise ValueError('Combination binding source inventory is unavailable')
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
                raise ValueError('Combination binding source differs from the current exporter: ' + name)
    return {'schema': document['schema'], 'identity': document['identity'], 'legacy_rescoring_only': legacy}


def admit_eligibility(row, y, h, m):
    """Independently reconstruct exclusion reasons and the full outer schedule."""
    expected = [o for o in (len(y) - 3*h, len(y) - 2*h, len(y) - h)
                if o >= max(2*m, 2*h+8, 24)]
    assert row["source_n"] == len(y)
    reason = row.get("excluded")
    if reason == "nonfinite observations or no eligible origin":
        assert not np.isfinite(y).all() or not expected, "Eligible source incorrectly excluded"
        assert not row["origins"]
    elif reason == "unavailable seasonal MASE scale at an outer origin":
        scales = [np.mean(abs(y[max(0, o-512)+m:o] - y[max(0, o-512):o-m])) for o in expected]
        assert any(not np.isfinite(s) or s <= 1e-12 for s in scales), "Valid scale incorrectly excluded"
    elif not reason:
        assert np.isfinite(y).all() and expected
        assert [o["origin"] for o in row["origins"]] == expected, "Incomplete outer schedule"
    return expected


def validate(document, source_root, *, require_current_sources=False):
    from check_forecast_units import boundary
    from run_forecastability_study import series_from_tsf

    validate_binding(document, require_current_sources=require_current_sources)
    assert len(document["series"]) == 1787, "Incomplete source inventory"
    implementation_sources(document["code_sha256"], ROOT)
    methods_checked, origins_checked = 0, 0
    summary = {}
    for dataset, config in document["datasets"].items():
        path = source_root / config["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == document["input_sha256"][dataset]
        source = {name: y for name, _, y in series_from_tsf(path)}
        rows = [r for r in document["series"] if r["dataset"] == dataset]
        assert len(source) == len(rows) == config["count"]
        assert {r["id"] for r in rows} == set(source)
        aggregated = {}
        paths_checked = 0
        flat_paths = Counter()
        h, m = config["horizon"], config["seasonality"]
        for row in rows:
            y = source[row["id"]]
            assert hashlib.sha256(y.astype("<f8").tobytes()).hexdigest() == row["sequence_sha256"]
            admit_eligibility(row, y, h, m)
            if row.get("excluded"):
                assert row["excluded"] in {
                    "exact duplicate",
                    "nonfinite observations or no eligible origin",
                    "unavailable seasonal MASE scale at an outer origin",
                }
                if row["excluded"] == "exact duplicate":
                    other = next(
                        r for r in document["series"] if r["dataset"] + "/" + r["id"] == row["representative"]
                    )
                    assert other["sequence_sha256"] == row["sequence_sha256"]
                continue
            per_series = {}
            for origin in row["origins"]:
                origins_checked += 1
                t = origin["origin"]
                prefix = y[max(0, t - 512) : t]
                actual = y[t : t + h]
                np.testing.assert_array_equal(origin["actual"], actual)
                assert origin["prefix_length"] == len(prefix)
                assert origin["prefix_start"] == t - len(prefix)
                assert origin["prefix_sha256"] == hashlib.sha256(prefix.astype("<f8").tobytes()).hexdigest()
                scale = float(np.mean(abs(prefix[m:] - prefix[:-m])))
                np.testing.assert_allclose(scale, origin["scale"], rtol=1e-12)
                forecasts = {model["name"]: np.asarray(model["quantiles"]) for model in origin["methods"]}
                assert len(origin["methods"]) == len(forecasts) == 12 and set(forecasts) == METHODS
                for model in origin["methods"]:
                    q = forecasts[model["name"]]
                    assert q.shape == (h, 3) and np.isfinite(q).all() and np.all(np.diff(q, axis=1) >= 0)
                    error = abs(actual - q[:, 1])
                    iscore = (
                        q[:, 2]
                        - q[:, 0]
                        + 10 * np.maximum(q[:, 0] - actual, 0)
                        + 10 * np.maximum(actual - q[:, 2], 0)
                    )
                    score = {
                        "mase": float(np.mean(error) / scale),
                        "mae": float(np.mean(error)),
                        "coverage": float(np.mean((actual >= q[:, 0]) & (actual <= q[:, 2]))),
                        "mean_width": float(np.mean(q[:, 2] - q[:, 0])),
                        "msis": float(np.mean(iscore) / scale),
                    }
                    for key, value in score.items():
                        np.testing.assert_allclose(value, model["metrics"][key], rtol=1e-10, atol=1e-10)
                    per_series.setdefault(model["name"], []).append(score)
                    if "weights" in model:
                        weights = np.asarray(model["weights"])
                        assert len(weights) == 5 and np.min(weights) >= 0.01 - 1e-10
                        np.testing.assert_allclose(np.sum(weights), 1, rtol=0, atol=1e-10)
                        mixture = np.tensordot(
                            weights, np.array([forecasts[e] for e in EXPERTS]), axes=(0, 0)
                        )
                        np.testing.assert_allclose(mixture, q, rtol=1e-10, atol=1e-8)
                        assert all(o + h <= len(prefix) for o in model["memory_origins"])
                    if "validation_splits" in model:
                        for split in model["validation_splits"]:
                            assert len(split["train"]) >= 3
                            assert all(
                                model["memory_origins"][j] + h <= split["query"] for j in split["train"]
                            )
                        scored = [
                            c for c in model["validation"] if c["mean_validation_mae_scaled"] is not None
                        ]
                        selected = (
                            min(scored, key=lambda c: c["mean_validation_mae_scaled"])["configuration"]
                            if scored
                            else ["recency", 1.0, 1.0]
                        )
                        assert model["selected"] == list(selected)
                    methods_checked += 1
                observed = [*prefix, *actual]
                paths = [
                    {"name": name, "lower": q[:, 0], "point": q[:, 1], "upper": q[:, 2]}
                    for name, q in forecasts.items()
                ]
                try:
                    advisories = boundary.require_forecast_units(observed, paths)
                except ValueError as error:
                    raise ValueError(f"{dataset}/{row['id']} origin {t}: {error}") from error
                paths_checked += len(paths)
                flat_paths.update(finding["method"] for finding in advisories)
            for name, values in per_series.items():
                aggregated.setdefault(name, []).append(
                    {k: float(np.mean([v[k] for v in values])) for k in values[0]}
                )
        for name, values in aggregated.items():
            expected = document["summaries"][dataset][name]
            assert expected["series"] == len(values)
            for key in values[0]:
                np.testing.assert_allclose(
                    np.mean([v[key] for v in values]), expected[key], rtol=1e-10, atol=1e-10
                )
        summary[dataset] = {
            "inventory": len(rows),
            "admitted": len(next(iter(aggregated.values()))),
            "exclusions": dict(Counter(r["excluded"] for r in rows if r.get("excluded"))),
            "observable_paths_checked": paths_checked,
            "flat_path_advisories_by_method": dict(sorted(flat_paths.items())),
        }
    return {
        "ok": True,
        "origins_checked": origins_checked,
        "method_forecasts_checked": methods_checked,
        "datasets": summary,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(args.document.read_text(encoding="utf-8")), args.source_root), indent=2))


if __name__ == "__main__":
    main()
