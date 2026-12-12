"""Record measured canonical manuscript inputs without replacing a reviewed PDF."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(recorder, stage, canonical, repository):
    """Map actual staged local inputs to byte-identical canonical resources."""
    stage, canonical, repository = stage.resolve(), canonical.resolve(), repository.resolve()
    if not canonical.is_relative_to(repository):
        raise ValueError("Canonical manuscript must be inside the product")
    result = {}
    for line in recorder.read_text(encoding="utf-8").splitlines():
        if not line.startswith("INPUT "):
            continue
        path = Path(line[6:].strip().strip('"'))
        if not path.is_absolute():
            path = stage / "tex" / path
        path = path.resolve()
        if path.is_relative_to(stage) and path.suffix in {".tex", ".pdf", ".svg"}:
            target = canonical / path.relative_to(stage)
            if not target.resolve().is_relative_to(canonical) or digest(path) != digest(target):
                raise ValueError(f"Staged publication input differs: {path.name}")
            result[target.relative_to(repository).as_posix()] = digest(target)
    main = (canonical / "tex/main.tex").relative_to(repository).as_posix()
    if main not in result:
        raise ValueError("Recorder did not measure the canonical main source")
    return dict(sorted(result.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--manuscript", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    stage, canonical, output = args.stage.resolve(), args.manuscript.resolve(), args.output.resolve()
    if any((parent / ".git").exists() for parent in (stage, *stage.parents)):
        raise ValueError("Recorder build must be outside every Git checkout")
    if output.is_relative_to(repository) or not output.parent.is_dir():
        raise ValueError("Use an existing external output directory")
    protected = [stage / "tex/main.pdf", canonical / "main.pdf"]
    before = [digest(path) for path in protected]
    if before[0] != before[1] or digest(stage / "tex/main.tex") != digest(canonical / "tex/main.tex"):
        raise ValueError("Stage must contain the reviewed canonical PDF and main source")
    try:
        subprocess.run(["pdflatex", "-draftmode", "-recorder", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                       cwd=stage / "tex", check=True)
        sources = inventory(stage / "tex/main.fls", stage, canonical, repository)
        output.write_text(json.dumps({"pdf_sha256": before[0], "source_files": sources}, indent=2) + "\n",
                          encoding="utf-8", newline="\n")
        print(f"Recorded {len(sources)} byte-identical canonical inputs; reviewed PDF preserved")
    finally:
        assert before == [digest(path) for path in protected], "A reviewed PDF changed during recorder tracing"


if __name__ == "__main__":
    main()
