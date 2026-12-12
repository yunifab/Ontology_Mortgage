# Skills: step-by-step procedures for an AI assistant

Each folder holds one `SKILL.md`: what an assistant (Claude Code, or GitHub Copilot in VS Code) does for one task,
in which order, which check it runs, and when it stops for a person. The assistant loads a skill when a request
matches its description, or when you type `/<skill name>`. People can read them too.

The folders must stay one level deep (`.claude/skills/<name>/SKILL.md`), or the tools do not find them. That is why
the groups are in the names, not in subfolders.

## Two groups, like the `ontology/` folder

| group | skill | when |
|---|---|---|
| **build**: policy text -> `model/` | `ontology-build-0-start` | **start here**: start or continue a chapter; reads or creates its `STATUS.md` and says what is next |
| | `ontology-build-1-competency-questions` | step 1 |
| | `ontology-build-2-model` | steps 2-4: vocabulary, conceptual model and FIBO, `core.ttl` |
| | `ontology-build-5-rules` | steps 5-7: rules, chunk links, tests |
| | `ontology-build-8-register` | steps 8-9: register, build, all checks, expert review, build log |
| **answer**: `model/` -> predictions and scores | `ontology-answer-run` | answer and score the 31 ground-truth questions (curated translation), compare with the reference |
| | `ontology-answer-llm-translation` | change and measure the automatic LLM translation |

The number in a build skill's name is the first step of `ontology/build/GUIDE.md` it covers.

## What is where

- **The method** (how to do a step: technique, output, rules, check) is in `ontology/build/prompts/01-07`. To change
  how a step is done, edit its prompt, not the skill.
- **The flow** (read `STATUS.md`, follow the prompt, run the check, update `STATUS.md`, stop for review) is in these
  skills.
- **The state** of a chapter is in `ontology/modelling/<chapter>/STATUS.md`, never in a chat.
- **The rules for working here** are in `ontology/AGENTS.md`.
