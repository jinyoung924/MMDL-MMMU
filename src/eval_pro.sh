#!/usr/bin/env bash
# MMMU-Pro, one setting: smoke test -> GRPO v2 -> base -> paired comparison, all on THIS GPU
# (base and v2 must share a machine: same seed on RunPod vs local matched only 2/60 responses).
#   bash src/eval_pro.sh <standard|vision> <out dir> <GRPO v2 r019 adapter dir> [seed, default 5]
# Finished parts are skipped on re-run. AFTER_SEED (set by cloud/runpod.sh) pushes each finished part.
set -euo pipefail
SRC="$(dirname "$0")"
SETTING=$1; OUT=$2; ADAPTER=$3; SEED=${4:-5}
push() { if [ -n "${AFTER_SEED:-}" ]; then "$AFTER_SEED" "$1"; fi; }

# smoke: 4 questions through the adapter path (the riskier one), ~3 min incl. engine start
[ -f "$OUT/smoke/scores.json" ] || python "$SRC/eval_pro.py" --setting "$SETTING" --seed 0 --limit 4 \
  --lora-adapter "$ADAPTER" --out "$OUT/smoke"

[ -f "$OUT/v2_seed$SEED/scores.json" ] || python "$SRC/eval_pro.py" --setting "$SETTING" --seed "$SEED" \
  --lora-adapter "$ADAPTER" --out "$OUT/v2_seed$SEED"
push "$OUT/v2_seed$SEED"

[ -f "$OUT/base_seed$SEED/scores.json" ] || python "$SRC/eval_pro.py" --setting "$SETTING" --seed "$SEED" \
  --out "$OUT/base_seed$SEED"
push "$OUT/base_seed$SEED"

python "$SRC/eval_pro.py" compare "$OUT/base_seed$SEED" "$OUT/v2_seed$SEED" | tee "$OUT/compare_seed$SEED.txt"
push "$OUT"
