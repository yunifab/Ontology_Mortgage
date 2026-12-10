"""Where everything is. All paths are relative to this folder, so the folder can be copied anywhere (for example into
the team repo as ontology/). Data that is not in git is found through environment variables, or in data/.

    PASSAGES   the policy chunks (passages.parquet, chunking structure-v2)   default: data/passages.parquet
    SECTIONS   the policy sections with their text (sections.jsonl)          default: data/sections.jsonl
"""

import os
from pathlib import Path

TEAM = Path(__file__).resolve().parent          # this folder
MODELLING = TEAM / "modelling"                  # the sources, per chapter (edited by people / an assistant)
MODEL = TEAM / "model"                          # the combined ontology (generated from modelling/)
CREATION = TEAM / "creation"
SCRIPTS = CREATION / "scripts"                  # check and build scripts
TESTS = CREATION / "tests"                      # rule tests (need RDFox)
DATA = Path(os.getenv("ONTOLOGY_DATA", TEAM / "data"))
PASSAGES = Path(os.getenv("PASSAGES", DATA / "passages.parquet"))
SECTIONS = Path(os.getenv("SECTIONS", DATA / "sections.jsonl"))
