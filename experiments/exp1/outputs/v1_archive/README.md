# V1 archive

V1 run files deleted from `outputs/runs/` during report preparation, restored from git history on 2026-11-29. Not used by the v1 report tables; kept for the v1/v2 differences report.

- `experiment_pre_436cce9.db`: `experiment.db` as of commit `436cce9^` (2026-01-30). Holds all runs below plus gold and silver metrics.
- `runs/`: run JSONs deleted in commit `436cce9`.

| Runs | Count | Notes |
|------|-------|-------|
| L-01 PDP standard (GPT OSS 120b) | 5 | multi-run pilot; the 6th run is in `outputs/runs/` |
| L-02 PDP standard (Llama 4 Maverick) | 5 | multi-run pilot; the 6th run is in `outputs/runs/` |
| L-03 PDP standard (Claude Haiku 4.5) | 1 | earlier run, superseded |
| L-05 CDTL standard (Gemini Flash 3) | 1 | superseded |
| L-06 PDP standard (Claude Sonnet 4.5) | 2 | gold F0.5 0.556 and 0.546, $6.71 each; absent from the current DB |
| L-07 CDTL standard (Gemini Pro 3) | 1 | superseded |

Exp2 equivalents (2 superseded PDP runs from commit `2705d6e`) are in `experiments/exp2/outputs/v1_archive/runs/`.
