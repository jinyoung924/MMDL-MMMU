#!/usr/bin/env bash
# v2c: GRPO v2 continued with v2's settings (rounds 20-39), seed-5 MMMU run of r029 and r039. Rules: grpo/v2c_protocol.md
# Re-running resumes at the round after the last trained one.
set -euo pipefail
cd "$(dirname "$0")/.."
ARGS="--groups-per-step 4 --lr 1e-4 --gpu-mem 0.75 --length-guard"
[ -d grpo/runs/v2c ] || cp -r grpo/runs/v2 grpo/runs/v2c  # v2 itself stays as it was evaluated
stage() {  # $1 = END round
  local next; next=$(python3 -c "import json; print(max(json.loads(l)['round'] for l in open('grpo/runs/v2c/log.jsonl') if '\"train\"' in l) + 1)")
  RUN=runs/v2c START=$next END=$1 bash grpo/loop.sh $ARGS
}
evalrun() {  # $1 = ckpt round; same evaluation mode as v2 (native LoRA adapter)
  local out=runs/grpo_v2c_$1_full/seed5
  [ -f $out/scores.json ] || (source /home/leesg17/miniconda3/etc/profile.d/conda.sh && conda activate vllm &&
    python run_eval.py --gpu-mem-util 0.75 --enable-lora --lora-adapter grpo/runs/v2c/ckpt/$1 --seed 5 --out $out)
  python3 -c "import json, sys; s = json.load(open('$out/scores.json'))['overall_micro']; print('$1 seed 5', s); sys.exit(s < 0.6306)"  # single-seed floor
}
date; stage 30; date; evalrun r029
date; stage 40; date; evalrun r039
date; echo "== v2c done"
