"""Entry point for a Databricks job task (or any scheduler): run one step of the ontology pipeline.

    python creation/job.py check --passages <path> --sections <path>
    python creation/job.py build --passages <path> --sections <path> [--out <folder for model/>]
    python creation/job.py check --tests ...      # also the rule tests (needs RDFox)

The data paths are given as parameters (in Databricks: a Unity Catalog volume, /Volumes/<catalog>/<schema>/<volume>/...).
The task fails (exit code 1) when the step fails, so the job stops and reports it.
--out copies the built model/ (ontology.ttl, rules.dlog, shapes.ttl, vocabulary.csv, sections.csv, MODEL_VERSION.txt)
to a folder, for example a volume, so other jobs can use it.
The step runs in a temporary copy of this folder, so the code it was started from is never changed.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TEAM = Path(__file__).resolve().parents[1]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("step", choices=["check", "build"])
    p.add_argument("--passages", help="path to passages.parquet (else PASSAGES or data/passages.parquet)")
    p.add_argument("--sections", help="path to sections.jsonl (else SECTIONS or data/sections.jsonl)")
    p.add_argument("--out", help="build only: copy model/ to this folder")
    p.add_argument("--tests", action="store_true", help="check only: also run the rule tests (needs RDFox)")
    p.add_argument("--commit", help="the git commit of the code, for MODEL_VERSION.txt when there is no git (Databricks: ${bundle.git.commit})")
    a = p.parse_args()

    env = dict(os.environ)
    if a.commit:
        env["MODEL_GIT_COMMIT"] = a.commit
    for name, value in (("PASSAGES", a.passages), ("SECTIONS", a.sections)):
        if value:
            if not Path(value).exists():
                print(f"{name}: {value} does not exist")
                return 1
            env[name] = value

    # work in a temporary copy: the steps write files (chunk_links.ttl, model/), and the deployed code must not change
    work = Path(tempfile.mkdtemp(prefix="ontology_job_")) / "ontology"
    shutil.copytree(TEAM, work, ignore=shutil.ignore_patterns("runs", "results", "__pycache__", ".pytest_cache", ".git"))
    script = work / "creation" / ("check.py" if a.step == "check" else "build.py")
    cmd = [sys.executable, str(script)] + (["--tests"] if a.tests and a.step == "check" else [])
    print(f"running in {work}: {' '.join(cmd[1:])}", flush=True)
    code = subprocess.run(cmd, cwd=work, env=env).returncode
    if code != 0:
        print(f"{a.step} failed (exit code {code})")
        return 1

    if a.step == "build" and a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        for f in sorted((work / "model").iterdir()):
            if f.is_file() and not f.name.startswith("."):
                shutil.copy(f, out / f.name)
        print(f"copied model/ to {out}: {', '.join(f.name for f in sorted(out.iterdir()) if f.is_file())}")
    print(f"{a.step}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
