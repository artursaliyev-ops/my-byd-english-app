# PROTOTYPE: trial Word lesson (throwaway)

Built for the ticket `.scratch/word-lessons/issues/05-trial-word-lesson.md`. Not the real pipeline: the spec decides that.

- `piper_say.py` runs in `tools/out/piper_venv`, `kokoro_say.py` in `tools/out/kokoro_venv`; both read jobs as JSON on stdin.
- `build.py` runs in `tools/.venv`: `samples` makes English voice samples, `lesson` builds `Words_NN.mp3` + `.json` from a `words/*.json` (the trial was the 24-word 1.5 Grammar, since split into `words/12-…` and `words/13-…`).
- Output goes to `tools/out/words_trial/`.
