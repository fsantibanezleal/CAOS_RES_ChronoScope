"""Promotion preserves old publication bytes and refuses stale reviewed inputs."""

import io
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pytest

from promote_reviewed_manuscripts import encoded, plan, sha, write_all


@pytest.fixture
def source_tree(tmp_path):
    root = tmp_path / "publication-fixture"
    root.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=root, check=True)
    folder = root / "manuscripts/product-report"
    draft = folder / "next"
    old_pdf, new_pdf = b"%PDF-published-fixture", b"%PDF-reviewed-fixture"
    old_tex, new_tex = b"Published DOI 10.5281/zenodo.1\n", b"New reviewed mathematical source\n"

    def put(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else encoded(data))

    put(folder / "tex/main.tex", old_tex)
    put(folder / "main.pdf", old_pdf)
    put(folder / "zenodo.json", {"metadata": {"version": "1"}})
    source = "manuscripts/product-report/tex/main.tex"
    publication = {
        "state": "published",
        "version": "1",
        "doi": "10.5281/zenodo.1",
        "concept_doi": "10.5281/zenodo.0",
        "bytes": len(old_pdf),
        "md5": hashlib.md5(old_pdf).hexdigest(),
        "sha256": sha(old_pdf),
        "source": source,
        "source_sha256": sha(old_tex),
        "source_files": {source: sha(old_tex)},
    }
    put(folder / "publication.json", publication)
    candidate = {
        "state": "published",
        "version": "1",
        "pdf": "manuscripts/product-report/main.pdf",
        "sha256": sha(old_pdf),
        "reviewed_pdf_sha256": sha(old_pdf),
        "source_sha256": sha(old_tex),
        "reviewed_source_sha256": sha(old_tex),
        "version_doi": publication["doi"],
    }
    put(root / "manuscripts/publication-candidates.json", {"candidates": [candidate]})
    put(
        root / "product.json",
        {"manuscripts": [{"concept_doi": publication["concept_doi"], "title": "Old", "version": "1"}]},
    )
    put(draft / "tex/main.tex", new_tex)
    put(draft / "main.pdf", new_pdf)
    put(
        draft / "revision-status.json",
        {"state": "working-revision", "published": False, "version": "2", "title": "New"},
    )
    put(
        draft / "build-receipt.json",
        {
            "pdf_sha256": sha(new_pdf),
            "source_files": {"manuscripts/product-report/next/tex/main.tex": sha(new_tex)},
        },
    )
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    return root, folder, draft, sha(new_pdf)


def files(root):
    return {
        p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts
    }


def test_promotion_archives_exact_published_pdf_and_source_without_claiming_publication(source_tree):
    root, folder, draft, digest = source_tree
    original = files(root)
    changes, _ = plan(root, {"product-report": digest}, "2026-12-06")
    assert files(root) == original, "planning is read-only"
    archive_path = folder / "history/source-v1.zip"
    with ZipFile(io.BytesIO(changes[archive_path])) as archive:
        for name in archive.namelist():
            assert archive.read(name) == original[Path(name)]
        assert (
            archive.read("manuscripts/product-report/main.pdf")
            == original[Path("manuscripts/product-report/main.pdf")]
        )
    write_all(root, changes)
    assert (folder / "main.pdf").read_bytes() == (draft / "main.pdf").read_bytes()
    assert json.loads((folder / "publication.json").read_text())["state"] == "working-revision"
    assert (
        json.loads((root / "manuscripts/publication-candidates.json").read_text())["candidates"][0]["state"]
        == "working-revision"
    )


@pytest.mark.parametrize("mutation", ["pdf", "source", "missing-main-binding", "history-collision"])
def test_stale_or_colliding_inputs_refuse_before_any_promotion_write(source_tree, mutation):
    root, folder, draft, digest = source_tree
    if mutation == "pdf":
        (draft / "main.pdf").write_bytes(b"%PDF-unreviewed")
    if mutation == "source":
        (draft / "tex/main.tex").write_bytes(b"changed after review")
    if mutation == "missing-main-binding":
        (draft / "build-receipt.json").write_bytes(encoded({"pdf_sha256": digest, "source_files": {}}))
    if mutation == "history-collision":
        (folder / "history").mkdir()
        (folder / "history/source-v1.zip").write_bytes(b"earlier immutable evidence")
    before = files(root)
    with pytest.raises(ValueError):
        plan(root, {"product-report": digest}, "2026-12-06")
    assert files(root) == before


def test_interrupted_promotion_restores_all_previous_bytes(source_tree, monkeypatch):
    root, _, _, digest = source_tree
    changes, _ = plan(root, {"product-report": digest}, "2026-12-06")
    before = files(root)
    original = Path.write_bytes
    calls = 0

    def fail_once(path, data):
        nonlocal calls
        calls += 1
        if calls == 4:
            raise OSError("simulated storage interruption")
        return original(path, data)

    monkeypatch.setattr(Path, "write_bytes", fail_once)
    with pytest.raises(OSError):
        write_all(root, changes)
    assert files(root) == before


def test_guide_relocation_preserves_actual_targets_and_leaves_code_and_external_urls(source_tree):
    root, folder, draft, digest = source_tree
    (root / "docs").mkdir()
    (root / "docs/manual.md").write_text("Actual manual", encoding="utf-8")
    (folder / "evidence").mkdir()
    (folder / "evidence/paths.json.gz").write_bytes(b"fixture archive")
    guide = "[manual](../../../docs/manual.md) and `../evidence/paths.json.gz`.\n[site](https://example.com/path)\n```text\n../not-a-real-file.json\n```\n"
    (draft / "REPRODUCING.md").write_text(guide, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    changes, _ = plan(root, {"product-report": digest}, "2026-12-06")
    text = changes[folder / "REPRODUCING.md"].decode("utf-8")
    assert "[manual](../../docs/manual.md)" in text
    assert "`manuscripts/product-report/evidence/paths.json.gz`" in text
    assert "[site](https://example.com/path)" in text
    original = (draft / "REPRODUCING.md").read_bytes().decode("utf-8")
    assert text.split("```text", 1)[1] == original.split("```text", 1)[1], "fenced code bytes stay unchanged"


@pytest.mark.parametrize("target", ["../../../missing.md", "../../../../outside.md"])
def test_missing_or_escaping_guide_resources_refuse_before_writes(source_tree, target):
    root, _, draft, digest = source_tree
    (draft / "REPRODUCING.md").write_text(f"[resource]({target})\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    before = files(root)
    with pytest.raises(ValueError, match="resource"):
        plan(root, {"product-report": digest}, "2026-12-06")
    assert files(root) == before


def test_an_already_published_version_cannot_be_reused(source_tree):
    root, _, draft, digest = source_tree
    state = json.loads((draft / "revision-status.json").read_text(encoding="utf-8"))
    state["version"] = "1"
    (draft / "revision-status.json").write_bytes(encoded(state))
    before = files(root)
    with pytest.raises(ValueError, match="published version"):
        plan(root, {"product-report": digest}, "2026-12-06")
    assert files(root) == before
