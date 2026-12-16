"""Archive published bytes and stage a reader-reviewed revision; never publish.

Default is a read-only plan. Pass --reviewed-pdf SLUG=SHA256 for each revision,
after independent reader acceptance, and --apply to promote those exact inputs.
All source/PDF/companion bindings are checked before any file changes. Historical
archives are immutable; a failed write restores every previous target byte.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import os
from urllib.parse import quote, unquote, urlsplit, urlunsplit
from datetime import date as CalendarDate
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SLUGS = ("product-report", "context-memory")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def relocate_guide(data, source, destination, draft, canonical, root):
    """Keep local resource identities when a guide moves out of next/.

    External URLs and fenced code stay unchanged. Literal parent-relative
    resource paths in prose become explicit repository-relative paths.
    """

    def target(uri):
        parts = urlsplit(uri)
        if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
            return None
        path = (source.parent / unquote(parts.path)).resolve()
        if not path.is_relative_to(root.resolve()) or not path.exists():
            raise ValueError(f"Reproduction resource is missing or escapes the product: {uri}")
        if path.is_relative_to(draft.resolve()):
            path = canonical / path.relative_to(draft.resolve())
        return parts, path

    def link(match):
        uri = match["uri"]
        angle = uri.startswith("<") and uri.endswith(">")
        actual = uri[1:-1] if angle else uri
        resolved = target(actual)
        if resolved is None:
            return match[0]
        parts, path = resolved
        relative = Path(os.path.relpath(path, destination.parent)).as_posix()
        moved = urlunsplit(("", "", quote(relative, safe="/._-~"), parts.query, parts.fragment))
        return match["prefix"] + ("<" + moved + ">" if angle else moved) + match["tail"]

    def literal(match):
        uri = match[1]
        if not uri.startswith(("../", "./")) or not re.search(r"\.(?:json(?:\.gz)?|md|py|tex|pdf|csv)$", uri):
            return match[0]
        resolved = target(uri)
        return "`" + resolved[1].relative_to(root.resolve()).as_posix() + "`"

    lines, fence = [], None
    for line in data.decode("utf-8").splitlines(keepends=True):
        mark = re.match(r"^\s*(`{3,}|~{3,})", line)
        if mark:
            if fence is None:
                fence = mark[1][0]
            elif mark[1][0] == fence:
                fence = None
        elif fence is None:
            line = re.sub(r"(?P<prefix>\]\()(?P<uri><[^>]+>|[^)\s]+)(?P<tail>[^)]*\))", link, line)
            line = re.sub(r"(?<!`)`([^`\n]+)`(?!`)", literal, line)
        lines.append(line)
    return "".join(lines).encode("utf-8")


def plan(root, reviews, date):
    """Return a complete validated write set without altering the source tree."""
    if not reviews or set(reviews) - set(SLUGS):
        raise ValueError("Name only the reviewed report/context revisions")
    CalendarDate.fromisoformat(date)
    changes, summaries = {}, []
    manifest = load(root / "manuscripts/publication-candidates.json")
    product = load(root / "product.json")
    for slug, expected in reviews.items():
        if not re.fullmatch("[0-9a-f]{64}", expected):
            raise ValueError("An exact independently reviewed PDF digest is required")
        folder = root / "manuscripts" / slug
        draft = folder / "next"
        if folder.is_symlink() or draft.is_symlink() or not draft.resolve().is_relative_to(root.resolve()):
            raise ValueError("Manuscript sources must remain inside the product tree")
        state, build = load(draft / "revision-status.json"), load(draft / "build-receipt.json")
        if state.get("state") != "working-revision" or state.get("published") is not False:
            raise ValueError("Expected an unpublished forward revision")
        if sha((draft / "main.pdf").read_bytes()) != expected or build.get("pdf_sha256") != expected:
            raise ValueError("The draft PDF differs from the independently reviewed bytes")
        if str((draft / "tex/main.tex").relative_to(root)).replace("\\", "/") not in build.get(
            "source_files", {}
        ):
            raise ValueError("The build receipt must bind the main source")
        for key in ("source_files", "companion_files"):
            for rel, digest in build.get(key, {}).items():
                path = (root / rel).resolve()
                if not path.is_relative_to(draft.resolve()) or sha(path.read_bytes()) != digest:
                    raise ValueError(f"Reviewed input changed: {rel}")
        old = load(folder / "publication.json")
        if state["version"] == old["version"]:
            raise ValueError("A reviewed revision must differ from the published version")
        if b"\\path{next/" in (draft / "tex/main.tex").read_bytes():
            raise ValueError("Use canonical repository-relative resources in the reviewed manuscript")
        candidates = [c for c in manifest["candidates"] if c["pdf"] == f"manuscripts/{slug}/main.pdf"]
        if len(candidates) != 1:
            raise ValueError("Expected exactly one canonical publication candidate")
        candidate = candidates[0]
        # Reuse the real publication binding verifier, including every local TeX/figure input.
        import check_publication_bindings as bindings

        original_root = bindings.ROOT
        try:
            bindings.ROOT = root
            bindings.verify(folder, candidate)
        finally:
            bindings.ROOT = original_root
        prefix = folder.relative_to(root)
        tracked = subprocess.check_output(
            ["git", "ls-files", "--", str(prefix)], cwd=root, text=True
        ).splitlines()
        originals = {}
        for rel in tracked:
            path = root / rel
            within = path.relative_to(folder)
            if within.parts[0] in {"next", "history"}:
                continue
            if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
                raise ValueError("Published source aliases are not admitted")
            originals[rel] = path.read_bytes()
        if str(prefix / "main.pdf").replace("\\", "/") not in originals:
            raise ValueError("The published PDF must be tracked before promotion")
        stream = io.BytesIO()
        with ZipFile(stream, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
            for rel, data in sorted(originals.items()):
                item = ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
                item.compress_type = ZIP_DEFLATED
                archive.writestr(item, data)
        archive_bytes = stream.getvalue()
        history = folder / "history"
        historical = {
            history / f"source-v{old['version']}.zip": archive_bytes,
            history / f"source-v{old['version']}.json": encoded(
                {
                    "state": "historical-published-source-and-pdf",
                    "version": old["version"],
                    "doi": old["doi"],
                    "archive": f"source-v{old['version']}.zip",
                    "archive_sha256": sha(archive_bytes),
                    "files": {rel: sha(data) for rel, data in sorted(originals.items())},
                }
            ),
            history / f"publication-v{old['version']}.json": (folder / "publication.json").read_bytes(),
            history / f"candidate-v{old['version']}.json": encoded(candidate),
        }
        for path, data in historical.items():
            if path.exists() and path.read_bytes() != data:
                raise ValueError(f"Historical archive collision: {path.name}")
            changes[path] = data
        incoming = subprocess.check_output(
            ["git", "ls-files", "--", str(draft.relative_to(root))], cwd=root, text=True
        ).splitlines()
        for rel in incoming:
            source = root / rel
            if source.name in {"build-receipt.json", "revision-status.json"}:
                continue
            if source.is_symlink() or not source.resolve().is_relative_to(draft.resolve()):
                raise ValueError("Forward source aliases are not admitted")
            destination = folder / source.relative_to(draft)
            data = source.read_bytes()
            if source.suffix == ".md":
                data = relocate_guide(data, source, destination, draft, folder, root)
            changes[destination] = data
        metadata = load(folder / "zenodo.json")
        metadata["metadata"].update(
            title=state["title"],
            version=state["version"],
            publication_date=date,
            version_notes="Clarify numerical provenance and historical execution limits; describe every current contract, "
            "correct unsupported runtime wording and improve result-table and interval-figure presentation. "
            "Retained forecast experiments and numerical outcomes are unchanged.",
        )
        changes[folder / "zenodo.json"] = encoded(metadata)
        state.update(independent_reader_review="accepted", reviewed_pdf_sha256=expected)
        changes[draft / "revision-status.json"] = encoded(state)
        changes[folder / "revision-status.json"] = encoded(state)
        changes[folder / "publication.json"] = encoded(
            {
                "state": "working-revision",
                "published": False,
                "version": state["version"],
                "concept_doi": old["concept_doi"],
                "predecessor_doi": old["doi"],
                "independently_reviewed_working_pdf_sha256": expected,
                "scope": "Reviewed source transition only; DOI reservation and publication remain pending",
            }
        )
        source_hash = sha((draft / "tex/main.tex").read_bytes())
        candidate.clear()
        candidate.update(
            kind="technical-report" if slug == "product-report" else "manuscript",
            version=state["version"],
            state="working-revision",
            pdf=f"manuscripts/{slug}/main.pdf",
            source=f"manuscripts/{slug}/tex/main.tex",
            sha256=expected,
            source_sha256=source_hash,
            concept_doi=old["concept_doi"],
            predecessor_doi=old["doi"],
            independent_reviewed_working_pdf_sha256=expected,
        )
        match = [entry for entry in product["manuscripts"] if entry["concept_doi"] == old["concept_doi"]]
        if len(match) != 1:
            raise ValueError("The product must declare exactly this manuscript concept")
        match[0].update(title=state["title"], version=state["version"])
        summaries.append(
            {
                "slug": slug,
                "previous_doi": old["doi"],
                "version": state["version"],
                "reviewed_pdf_sha256": expected,
                "historical_archive_sha256": sha(archive_bytes),
            }
        )
    changes[root / "product.json"] = encoded(product)
    changes[root / "manuscripts/publication-candidates.json"] = encoded(manifest)
    return changes, summaries


def write_all(root, changes):
    before = {}
    for path in changes:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("A promotion target escapes the product tree")
        before[path] = path.read_bytes() if path.exists() else None
    try:
        for path, data in changes.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    except OSError:
        for path, data in before.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(data)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed-pdf", action="append", required=True, metavar="SLUG=SHA256")
    parser.add_argument("--date", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    pairs = [item.split("=", 1) for item in args.reviewed_pdf]
    if any(len(pair) != 2 for pair in pairs) or len(dict(pairs)) != len(pairs):
        parser.error("Each unique reviewed slug needs one digest")
    changes, summary = plan(ROOT, dict(pairs), args.date)
    if args.apply:
        write_all(ROOT, changes)
    print(
        json.dumps(
            {
                "state": "staged-not-published" if args.apply else "planned",
                "files": len(changes),
                "revisions": summary,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
