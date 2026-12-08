# MMMU-Pro standard (10 options), seed 5–9

최종 보고서 7장 표의 MMMU-Pro 열 근거입니다. 1,730문항을 base 모델과 GRPO v2로 각각 seed 5–9에서 풀었고,
각 폴더에 응답 전문(`predictions.jsonl`), 점수(`scores.json`), 과목별 표(`table.md`)가 있습니다.

## 보고서 수치와 근거

| 보고서 수치 | 값 | 근거 |
|---|---|---|
| baseline, 1회 평가 | 52.72 | 팀원이 측정한 최종값입니다. 이 실행의 응답 파일은 레포에 없습니다. |
| GRPO v2, 1회 평가 | 52.95 | `v2_seed5/scores.json`의 `overall_micro` |
| GRPO v2 + 5번 vote | 55.03 | `v2_seed5`–`v2_seed9`의 다수결 (아래 명령) |
| Baseline, 5번 vote | 54.34 | `base_seed5`–`base_seed9`의 다수결 (아래 명령) |

`base_seed5`(52.31)는 baseline 5번 vote의 입력으로 쓴 실행이고, 보고서의 baseline 1회 값(52.72)과는 다른 실행입니다.

레포 루트에서 실행합니다. GPU 없이 몇 초면 끝납니다.

```bash
python src/eval_pro.py vote results/mmmu_pro_standard/v2_seed{5,6,7,8,9}     # majority of 5: 55.03
python src/eval_pro.py vote results/mmmu_pro_standard/base_seed{5,6,7,8,9}   # majority of 5: 54.34
python src/eval_pro.py compare results/mmmu_pro_standard/base_seed5 results/mmmu_pro_standard/v2_seed5
# 위 compare는 compare_seed5.txt와 같은 값(+0.64, 95% CI −1.39 ~ +2.54)을 출력합니다. 다른 것은 경로 표시뿐입니다.
```

## 폴더

| 폴더 | 모델 | 푼 문항 | 정답률 | 잘린 응답 | 돌린 곳 |
|---|---|---|---|---|---|
| `base_seed5/` | Qwen3-VL-4B-Instruct (가중치 그대로) | 1,730 | 52.31 | 324 | 팀원 서버 |
| `base_seed6/` | 〃 | 1,730 | 51.50 | 331 | RunPod |
| `base_seed7/` | 〃 | 1,730 | 51.39 | 330 | RunPod |
| `base_seed8/` | 〃 | 764 (조기 종료) | 32.46 | 277 | RunPod |
| `base_seed9/` | 〃 | 480 (조기 종료) | 25.00 | 215 | RunPod |
| `v2_seed5/` | + GRPO v2 r019 LoRA 어댑터 | 1,730 | 52.95 | 253 | 팀원 서버 |
| `v2_seed6/` | 〃 | 1,730 | 52.08 | 261 | RunPod |
| `v2_seed7/` | 〃 | 1,730 | 51.91 | 250 | RunPod |
| `v2_seed8/` | 〃 | 780 (조기 종료) | 31.54 | 221 | RunPod |
| `v2_seed9/` | 〃 | 486 (조기 종료) | 28.81 | 174 | RunPod |
| `compare_seed5.txt` | seed 5의 base 대 v2 짝 비교 출력 | | | | 팀원 서버 |
| `runpod/` | seed 6–9를 돌린 RunPod 실행의 기록 | | | | |

- **조기 종료 (seed 8, 9).** 앞선 실행들에서 한 보기가 이미 3표를 얻은 문항은 건너뛰고 나머지만 풀었습니다
  (`eval_pro.py --only-undecided`). 그런 문항은 남은 두 표가 결과를 바꿀 수 없으므로, 5번 vote 값은 다섯 실행을
  모두 끝까지 돌린 것과 같습니다. seed 8·9의 정답률은 아직 표가 갈린 어려운 문항만의 값이라 1회 평가 값으로 쓰지 않습니다.
  기준이 된 실행은 각 `scores.json`의 `config.only_undecided`에 있습니다.
- **어댑터.** v2 실행의 `adapter_manifest.json`에 GRPO v2 20회차(r019) 어댑터의 sha256이 있습니다
  (`adapter_model.safetensors` = `93831ba7…e1036b`). 어댑터 파일은 `solgyu-lee` 브랜치의 `grpo/runs/v2/ckpt/r019/`(Git LFS)에 있습니다.
  `config.lora_adapter`의 경로는 서버마다 다르지만, `eval_pro.py vote`는 경로가 아니라 이 sha256으로 다섯 실행이 같은 어댑터인지 확인합니다.
- **seed 5 (팀원 서버).** `eval_pro.sh standard <out> <어댑터> 5`로 만들었습니다(지금 경로로는 `bash src/eval_pro.sh`).
  `gpu_mem_util` 0.75로 돌렸고, base 실행은 생성을 346문항씩 나눠 돌렸습니다(`config.chunk`). 배치 불변 모드에서는 둘 다
  응답을 바꾸지 않으므로 vote와 compare는 이 두 값을 설정 차이로 보지 않습니다. 나눠 돌릴 때 생긴 중간 저장 파일
  (`partial.jsonl`, 16MB)은 넣지 않았습니다.
- **seed 6–9 (RunPod).** RTX 4090 한 대에서 두 모델을 합쳐 1,111.8분이 걸렸습니다. 실행 명령, 코드 커밋(`41ddd17`), GPU,
  시작·종료 시각은 [`runpod/cloud_run.json`](runpod/cloud_run.json)에, 설치된 패키지 버전은
  [`runpod/requirements.lock.txt`](runpod/requirements.lock.txt)에 있습니다. `runpod/smoke_base`와 `runpod/smoke_v2`는
  본 실행 전에 4문항으로 경로를 점검한 실행입니다. seed 5의 두 실행은 pod의 `/workspace/seed5/`에 올려 `PRIOR`로 넘겼습니다.
- base와 v2 모두 같은 조합(seed 5는 팀원 서버, seed 6–9는 RunPod)이라 두 vote 값의 조건은 같습니다.
- `scores.json`의 `config.out`은 만들 당시의 경로입니다(seed 5는 팀원 서버의 `runs/pro_standard/...`,
  seed 6–9는 `runs/pro_std_vote2/...`). seed 6–9는 결과 브랜치 `results/pro_std_vote2`에서 `runs/pro_std_vote2/`로
  병합한 뒤, 12/08에 seed 5와 함께 이 폴더로 옮겼습니다.

## 다시 돌리기 (GPU 필요)

```bash
# seed 5–9를 한 기계에서. 어댑터가 ADAPTER에 없으면 solgyu-lee 브랜치에서 Git LFS로 받아 sha256을 확인합니다.
ADAPTER=$PWD/repro/v2_r019 EARLY_STOP=1 bash src/eval_pro_seeds.sh standard repro/pro v2   5 6 7 8 9
EARLY_STOP=1                            bash src/eval_pro_seeds.sh standard repro/pro base 5 6 7 8 9
python src/eval_pro.py vote repro/pro/v2_seed{5,6,7,8,9}
python src/eval_pro.py vote repro/pro/base_seed{5,6,7,8,9}
python src/eval_pro.py compare repro/pro/base_seed5 repro/pro/v2_seed5
```

다른 GPU에서는 같은 seed라도 응답이 달라질 수 있어 값이 소수점까지 같게 나오지는 않습니다. 보고서 값 자체는 위의 저장된
응답으로 확인합니다. RunPod에서 돌리는 방법은 [cloud/README.md](../../cloud/README.md)에 있습니다.
