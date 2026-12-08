# MMMU-Pro standard, seed 5 (RunPod 밖에서 돌린 실행)

MMMU-Pro standard (10 options) 1,730문항을 seed 5로 푼 두 실행입니다. 팀원 서버에서 `eval_pro.sh standard <out> <GRPO v2 어댑터> 5`로 만들었고,
RunPod에서 돌린 seed 6–9(`runs/pro_std_vote2/`)와 합쳐 5번 다수결에 씁니다.

| 폴더 | 모델 | 정답률 | 잘린 응답 |
|---|---|---|---|
| `base_seed5/` | Qwen3-VL-4B-Instruct (가중치 그대로) | 52.31 | 324 |
| `v2_seed5/` | + GRPO v2 20회차 LoRA 어댑터 (sha256은 `adapter_manifest.json`) | 52.95 | 253 |
| `compare_seed5.txt` | 두 실행의 짝 비교 (그 서버에서 저장한 출력) | +0.64 (95% CI −1.39 ~ +2.54) | |

```bash
python eval_pro.py compare mmmu_pro_seed5/base_seed5 mmmu_pro_seed5/v2_seed5                 # compare_seed5.txt와 같은 출력
python eval_pro.py vote mmmu_pro_seed5/v2_seed5 runs/pro_std_vote2/v2_seed{6,7,8,9}            # 55.03
python eval_pro.py vote mmmu_pro_seed5/base_seed5 runs/pro_std_vote2/base_seed{6,7,8,9}        # 54.34
```

- `runs/` 밖에 둔 이유: `runs/`에는 RunPod 결과 브랜치에서 병합한 것만 둡니다([cloud/README.md](../cloud/README.md) §0).
- `scores.json`의 `config.out`이 `runs/pro_standard/...`인 것은 그 서버에서의 출력 경로입니다.
- 두 실행은 `gpu_mem_util` 0.75로 돌렸고, base 실행의 `config`에는 생성을 346문항씩 나눠 돌린 기록(`chunk`)이 있습니다.
  배치 불변 모드에서는 둘 다 응답을 바꾸지 않으므로 `eval_pro.py`의 비교·다수결은 이 두 값을 설정 차이로 보지 않습니다.
  나눠 돌릴 때 생긴 중간 저장 파일(`partial.jsonl`, 16MB)은 넣지 않았습니다.
