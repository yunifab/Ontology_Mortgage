"""Where everything is: the one place that names the folders. All paths are relative to this folder, so the folder
can be copied anywhere (for example into the team repo as ontology/). Data that is not in git is found through
environment variables, or in data/.

The folders follow the flow:

    data/        1  input: the policy text (not in git)
    modelling/   2  BUILD sources, one folder per chapter (edited by people, with an LLM's draft)
    build/       3  BUILD tools: guide, prompts, build, checks, tests
    model/       4  the hand-off: the combined ontology, generated from modelling/ by build/
    answer/      5  ANSWER: question -> prediction (reads model/ only)
    evaluation/  6  scores and experiments on the answers
    notebooks/      walk-throughs of the above

    PASSAGES   the policy chunks (passages.parquet, chunking structure-v2)   default: data/passages.parquet
    SECTIONS   the policy sections with their text (sections.jsonl)          default: data/sections.jsonl
"""

import os
import sys
from pathlib import Path

TEAM = Path(__file__).resolve().parent          # this folder (the root of the ontology)
ROOT = TEAM

# 1 input
DATA = Path(os.getenv("ONTOLOGY_DATA", TEAM / "data"))
PASSAGES = Path(os.getenv("PASSAGES", DATA / "passages.parquet"))
SECTIONS = Path(os.getenv("SECTIONS", DATA / "sections.jsonl"))

# 2-3 build
MODELLING = TEAM / "modelling"                  # the sources, per chapter
BUILD = TEAM / "build"
CREATION = BUILD                                # old name of build/, kept for scripts that still say CREATION
SCRIPTS = BUILD / "scripts"                     # build and export scripts
TESTS = BUILD / "tests"                         # rule tests (need RDFox)

# 4 hand-off
MODEL = TEAM / "model"                          # the combined ontology (generated from modelling/)

# 5 answer
ANSWER = TEAM / "answer"
QUESTIONS = ANSWER / "questions"                # ground truth and the curated translation
TRANSLATION = ANSWER / "translation"            # LLM translation: prompts, competency questions, dev set

# 6 evaluation
EVALUATION = TEAM / "evaluation"
RESULTS = EVALUATION / "results"                # delivered results (in git)
RUNS = EVALUATION / "runs"                      # experiment runs (local, not in git)


def use_code() -> None:
    """Make the code folders importable (answer/, evaluation/, build/), for notebooks and scripts in other folders."""
    for p in (TEAM, ANSWER, EVALUATION, BUILD):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
