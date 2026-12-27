"""Recorder evidence rejects stale staged inputs and absent main-source measurement."""

import pytest
from record_publication_inputs import inventory


@pytest.mark.parametrize("defect", [None, "changed", "missing-main", "escape"])
def test_measured_inputs_require_exact_canonical_bytes(tmp_path, defect):
    stage, root = tmp_path / "build", tmp_path / "product"
    canonical = root / "manuscripts/paper"
    for folder in (stage, canonical):
        (folder / "tex").mkdir(parents=True)
        (folder / "figures").mkdir()
        (folder / "tex/main.tex").write_bytes(b"Actual source")
        (folder / "figures/result.pdf").write_bytes(b"Actual figure")
    recorder = stage / "tex/main.fls"
    recorder.write_text("INPUT main.tex\nINPUT ../figures/result.pdf\n", encoding="utf-8")
    if defect == "changed":
        (stage / "figures/result.pdf").write_bytes(b"Altered figure")
    if defect == "missing-main":
        recorder.write_text("INPUT ../figures/result.pdf\n", encoding="utf-8")
    if defect == "escape":
        canonical = tmp_path / "outside"
    if defect:
        with pytest.raises(ValueError):
            inventory(recorder, stage, canonical, root)
    else:
        result = inventory(recorder, stage, canonical, root)
        assert set(result) == {"manuscripts/paper/tex/main.tex", "manuscripts/paper/figures/result.pdf"}
