#!/usr/bin/env bash
# MMMU-Pro, one model over several seeds (inputs to `python src/eval_pro.py vote`). Pods can split the seeds.
#   bash src/eval_pro_seeds.sh <standard|vision> <out dir> <base|v2> <seed> [seed ...]   (from the repository root)
#   SUBSET=N: only N questions, a fixed random sample shared by every run (cheaper, wider CI)
#   EARLY_STOP=1: from the 4th response on, solve only questions the earlier runs leave open
#                 (eval_pro.py --only-undecided); exact for a vote over exactly 5 runs = PRIOR + seeds given
#   PRIOR="dir ...": earlier runs of the same model and settings made elsewhere (e.g. seed 5 on another server),
#                 counted first. Keep them outside runs/ (runs/ is written only by this pipeline).
#   e.g. EARLY_STOP=1 PRIOR=results/mmmu_pro_standard/v2_seed5 bash src/eval_pro_seeds.sh standard runs/pro_std_vote2 v2 6 7 8 9
#   e.g. RUN_NAME=pro_std_v2_a RUN_CMD="bash src/eval_pro_seeds.sh standard runs/pro_std_v2_a v2 5 6" bash cloud/runpod.sh
# v2 = GRPO v2 r019 adapter, downloaded from solgyu-lee (Git LFS) into $ADAPTER if missing; eval_pro.py checks its sha256.
# Finished seeds are skipped on re-run. AFTER_SEED (set by cloud/runpod.sh) pushes each finished seed.
set -euo pipefail
SRC="$(dirname "$0")"
SETTING=$1; OUT=$2; WHICH=$3; shift 3
ADAPTER=${ADAPTER:-/workspace/v2_r019}
SUBSET=${SUBSET:-0}
EARLY_STOP=${EARLY_STOP:-0}
read -r -a DONE <<< "${PRIOR:-}"   # earlier runs, in seed order
push() { if [ -n "${AFTER_SEED:-}" ]; then "$AFTER_SEED" "$1"; fi; }

for d in ${DONE[@]+"${DONE[@]}"}; do [ -f "$d/predictions.jsonl" ] || { echo "PRIOR run $d has no predictions.jsonl" >&2; exit 2; }; done
if [ "$EARLY_STOP" = 1 ] && [ $(( ${#DONE[@]} + $# )) -ne 5 ]; then
  echo "EARLY_STOP=1 needs PRIOR runs + seeds = 5, got ${#DONE[@]} + $#" >&2; exit 2; fi
LORA=()
if [ "$WHICH" = v2 ]; then
  if [ ! -f "$ADAPTER/adapter_model.safetensors" ]; then
    mkdir -p "$ADAPTER"
    git fetch -q origin solgyu-lee
    git show FETCH_HEAD:grpo/runs/v2/ckpt/r019/adapter_config.json > "$ADAPTER/adapter_config.json"
    OID=93831ba7a0366eb33d900691037136b6eef62c76390617eb58f06140d3e1036b
    HREF=$(curl -sf -X POST https://github.com/jinyoung924/MMDL-MMMU.git/info/lfs/objects/batch \
      -H "Accept: application/vnd.git-lfs+json" -H "Content-Type: application/vnd.git-lfs+json" \
      -d "{\"operation\":\"download\",\"transfers\":[\"basic\"],\"objects\":[{\"oid\":\"$OID\",\"size\":132195448}]}" \
      | python3 -c 'import json,sys; print(json.load(sys.stdin)["objects"][0]["actions"]["download"]["href"])')
    curl -sfL -o "$ADAPTER/adapter_model.safetensors" "$HREF"
  fi
  LORA=(--lora-adapter "$ADAPTER")
elif [ "$WHICH" != base ]; then
  echo "usage: eval_pro_seeds.sh <standard|vision> <out> <base|v2> <seed>..." >&2; exit 2
fi

# smoke: 4 questions, catches a broken adapter/dataset before hours of GPU time
[ -f "$OUT/smoke_$WHICH/scores.json" ] || python "$SRC/eval_pro.py" --setting "$SETTING" --seed 0 --limit 4 ${LORA[@]+"${LORA[@]}"} \
  --out "$OUT/smoke_$WHICH"

for SEED in "$@"; do
  EARLY=()
  if [ "$EARLY_STOP" = 1 ] && [ ${#DONE[@]} -ge 3 ]; then EARLY=(--only-undecided "${DONE[@]}"); fi
  [ -f "$OUT/${WHICH}_seed$SEED/scores.json" ] || python "$SRC/eval_pro.py" --setting "$SETTING" --seed "$SEED" --subset "$SUBSET" \
    ${LORA[@]+"${LORA[@]}"} ${EARLY[@]+"${EARLY[@]}"} --out "$OUT/${WHICH}_seed$SEED"
  push "$OUT/${WHICH}_seed$SEED"
  DONE+=("$OUT/${WHICH}_seed$SEED")
done
