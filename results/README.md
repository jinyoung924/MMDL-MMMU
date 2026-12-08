# results: 보고서 수치의 근거 결과

최종 보고서 7장 표의 수치를 만든 실행 결과입니다. 실행 폴더마다 문항별 응답 전문(`predictions.jsonl`),
점수와 실행 설정 전체(`scores.json`), 과목별 표(`table.md`)가 있습니다.

| 폴더 | 내용 | 보고서 수치 |
|---|---|---|
| [mmmu_val_baseline/](mmmu_val_baseline/) | MMMU val 900문항, base 모델(학습 없음), seed 0–4. 1차 과제(9/28) 때 실행 | baseline 1회 평가 64.93 ± 0.94 |
| [mmmu_pro_standard/](mmmu_pro_standard/README.md) | MMMU-Pro standard 10 options 1,730문항, base와 GRPO v2, seed 5–9 | GRPO v2 1회 평가 52.95, GRPO v2 + 5번 vote 55.03, Baseline 5번 vote 54.34 |

레포 루트에서 GPU 없이 다시 계산할 수 있습니다.

```bash
python src/analyze.py aggregate results/mmmu_val_baseline/seed*            # 64.93 ± 0.94 (scores.json, table.md를 같은 내용으로 다시 씀)
python src/eval_pro.py vote results/mmmu_pro_standard/v2_seed{5,6,7,8,9}     # 55.03
python src/eval_pro.py vote results/mmmu_pro_standard/base_seed{5,6,7,8,9}   # 54.34
```

`mmmu_val_baseline`의 64.93은 9/28 채점 기준입니다. 11/06에 고친 채점기로 같은 응답을 다시 채점하면 65.16 ± 0.93입니다.

이 폴더에 없는 보고서 수치는 다음과 같습니다.

- MMMU val의 GRPO v2와 5번 vote(65.27 ± 1.21, 67.00, 67.33)는 학습 코드와 함께 `solgyu-lee` 브랜치에 있습니다:
  [runs/grpo_v2_r019_full/](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee/runs/grpo_v2_r019_full)(GRPO v2 seed 5–9와 vote),
  [runs/base_vote/](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee/runs/base_vote)(base seed 5–9와 vote).
- MMMU test(63.27, 63.82, 65.31, 65.52)와 MMMU-Pro baseline 1회 평가(52.72)는 팀원이 측정한 최종값입니다.
  이 실행들의 응답 파일은 레포에 없습니다.
