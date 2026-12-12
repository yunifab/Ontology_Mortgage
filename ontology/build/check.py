"""Check that this folder works on this machine, and that the ontology can be rebuilt from its sources.

    python build/check.py            # packages, data, quotes, rebuild proof, RDFox (quick)
    python build/check.py --tests    # also the ~970 rule tests (needs RDFox; about 4 minutes)

The rebuild proof copies the folder to a temporary place, deletes every generated file there, rebuilds them with
build/build.py and compares them byte for byte with the files in this folder. It never changes this folder.
Ends with ALL CHECKS PASSED, or lists what failed and how to fix it.
"""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TEAM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TEAM))
sys.path.insert(0, str(TEAM / "build"))
from paths import PASSAGES, SECTIONS  # noqa: E402

results = []


def report(status: str, what: str, detail: str = "") -> None:
    results.append(status)
    print(f"[{status:4}] {what}" + (f": {detail}" if detail else ""))


def generated(root: Path) -> list[Path]:
    """Every file build.py writes (MODEL_VERSION.txt is left out of the comparison: it has the date and git commit)."""
    m = root / "modelling"
    from chapters import CHAPTERS
    # only registered chapters: a chapter still being built (not yet in chapters.py) is not rebuilt, so not compared
    files = [m / c["folder"] / "chunk_links.ttl" for c in CHAPTERS]
    files += [m / "shared" / "sources.ttl", m / "EXPERT_REVIEW.md", m / "VOCABULARY_SOURCES.md"]
    files += [m / c["folder"] / "shapes.ttl" for c in CHAPTERS if c["shapes"]]
    files += [m / c["folder"] / f for c in CHAPTERS for f in ("RULES.md", "VOCABULARY.md")] + [m / "ch2_applicant" / "vocabulary.ttl"]
    files += [root / "model" / f for f in ("ontology.ttl", "rules.dlog", "shapes.ttl", "vocabulary.csv", "sections.csv")]
    files += [root / "answer" / "translation" / "competency_questions.csv", m / "unlinked_chunks.csv"]
    return sorted(f for f in files if f.exists())


def main() -> None:
    # 1. Python packages
    missing = [p for p in ("rdflib", "pandas", "pyarrow", "httpx", "pytest") if importlib.util.find_spec(p) is None]
    report("ok" if not missing else "FAIL", "Python packages",
           "all installed" if not missing else f"missing {', '.join(missing)}: pip install -r requirements.txt")
    if importlib.util.find_spec("groq") is None:
        report("skip", "groq (only for the LLM translation)", "pip install groq")

    # 2. data
    for name, path in (("passages.parquet", PASSAGES), ("sections.jsonl", SECTIONS)):
        report("ok" if path.exists() else "FAIL", f"data: {name}", str(path) if path.exists() else f"not found at {path}; see data/README.md")
    if not (PASSAGES.exists() and SECTIONS.exists()) or missing:
        return

    # 3. quotes: every rule's policy quote is in its chunk (export_chunk_links stops on the first that is not)
    r = subprocess.run([sys.executable, str(TEAM / "build" / "scripts" / "export_chunk_links.py")], cwd=TEAM,
                       capture_output=True, text=True)
    n = sum(int(l.split(":")[1].split()[0]) for l in r.stdout.splitlines() if " links to " in l)
    report("ok" if r.returncode == 0 else "FAIL", "policy quotes and chunk links",
           f"{n} links, every quote found in its chunk" if r.returncode == 0 else (r.stderr or r.stdout).strip()[-300:])

    # 4. rebuild proof
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "ontology"
        shutil.copytree(TEAM, copy, ignore=shutil.ignore_patterns("__pycache__", "runs", "results", ".pytest_cache"))
        if not (copy / "data" / "passages.parquet").exists():  # data given through environment variables
            (copy / "data").mkdir(exist_ok=True)
            shutil.copy(PASSAGES, copy / "data" / "passages.parquet")
            shutil.copy(SECTIONS, copy / "data" / "sections.jsonl")
        targets = generated(copy)
        for f in targets:
            f.unlink()
        b = subprocess.run([sys.executable, str(copy / "build" / "build.py")], cwd=copy, capture_output=True, text=True,
                           env={k: v for k, v in __import__("os").environ.items() if k not in ("PASSAGES", "SECTIONS", "ONTOLOGY_DATA")})
        if b.returncode != 0:
            report("FAIL", "rebuild from the sources", (b.stderr or b.stdout).strip()[-400:])
        else:
            differ = [str(f.relative_to(copy)) for f in targets
                      if not f.exists() or f.read_bytes() != (TEAM / f.relative_to(copy)).read_bytes()]
            report("ok" if not differ else "FAIL", "rebuild from the sources",
                   f"{len(targets)} generated files deleted and rebuilt: identical to this folder" if not differ
                   else f"differ: {', '.join(differ[:8])}. Run python build/build.py and commit the result")

    # 5. RDFox
    import rdflib  # noqa: F401
    sys.path.insert(0, str(TEAM / "build" / "tests"))
    import rdfox_client
    up = rdfox_client.is_available()
    report("ok" if up else "skip", "RDFox", "running" if up else "not running: the rule tests and the QA pipeline need it")

    # 6. rule tests
    if "--tests" in sys.argv:
        if not up:
            report("FAIL", "rule tests", "RDFox is not running")
        else:
            t = subprocess.run([sys.executable, "-m", "pytest", str(TEAM / "build" / "tests"), "-q", "-p", "no:cacheprovider"],
                               cwd=TEAM, capture_output=True, text=True)
            last = [l for l in t.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l][-1:] or [t.stdout[-200:]]
            report("ok" if t.returncode == 0 else "FAIL", "rule tests", last[0].strip("= "))
    else:
        report("skip", "rule tests", "run with --tests (needs RDFox, about 4 minutes)")


if __name__ == "__main__":
    main()
    print("ALL CHECKS PASSED" if "FAIL" not in results else "SOME CHECKS FAILED: see above")
    sys.exit(1 if "FAIL" in results else 0)
