# Qwen3-VL-4B-Instruct MMMU 성능 개선: GRPO fine-tuning과 majority vote

11조 김진영 · 이동준 · 이솔규 · 이영민의 MMDL 프로젝트 저장소입니다. **최종 보고서: [reports/MMDL_최종발표_final_2.pdf](reports/MMDL_최종발표_final_2.pdf)**

Qwen3-VL-4B-Instruct를 MMMU validation 900문항으로 재현 가능하게 평가하는 파이프라인을 만들고(9월), 실패 원인을 진단한 뒤,
fine-tuning과 inference 절차로 점수를 올리는 실험을 했습니다(10–11월). 이 README에는 최종 보고서의 내용을 요약하고,
보고서의 각 수치가 레포의 어느 파일에 있는지와 어떤 명령으로 다시 만드는지를 정리했습니다.

> **결론: 점수를 올린 것은 inference 절차(5번 majority vote)였고, 학습으로 모델의 능력을 올리는 방법은 찾지 못했습니다.**

## 최종 결과 (보고서 7장)

| | MMMU val (900) | MMMU test (10,500) | MMMU-Pro standard 10 options (1,730) |
|---|---|---|---|
| baseline, 1회 평가 | 64.93 ± 0.94 | 63.27 | 52.72 |
| GRPO v2, 1회 평가 | 65.27 ± 1.21 | 63.82 | 52.95 |
| GRPO v2 + 5번 vote | 67.00 | 65.31 | **55.03** |
| Baseline, 5번 vote | **67.33** | **65.52** | 54.34 |

- baseline은 Qwen3-VL-4B-Instruct를 학습 없이 그대로 쓴 것이고, GRPO v2는 여기에 LoRA를 20 round 학습한 모델(checkpoint r019)입니다.
  5번 vote는 같은 문제를 seed만 바꿔 5번 풀고, 가장 많이 나온 답을 채점합니다(self-consistency).
  최종 method는 GRPO v2 + 5번 vote(아래 요약의 ①)이고, Baseline 5번 vote가 ②입니다.
- 세 벤치마크 모두 5번 vote가 1회 평가보다 높습니다. baseline 1회 평가와의 차이(val / test / Pro)는 GRPO v2 1회 평가
  +0.34 / +0.55 / +0.23, GRPO v2 + 5번 vote +2.07 / +2.04 / +2.31, Baseline 5번 vote +2.40 / +2.25 / +1.62입니다.
  MMMU val의 +0.34는 base seed 간 표준편차(±0.94)보다 작습니다.
- MMMU val의 1회 평가는 seed 5개의 평균 ± 표준편차입니다(baseline은 seed 0–4, GRPO v2는 seed 5–9). vote는 MMMU val과
  MMMU-Pro 모두 seed 5–9로 했습니다.
- 64.93은 1차 보고서(9/28) 때의 채점 기준입니다. 11/06에 정답이 여러 개인 주관식 3문항이 늘 오답으로 처리되던 채점 버그를 고쳤고,
  같은 응답을 다시 채점하면 65.16 ± 0.93입니다. GRPO v2와 vote의 값은 고친 채점기로 잰 것입니다. 같은 seed의 base와 짝지은 차이는
  4장 표의 Net 열에 있습니다(vote +3.04, GRPO v2 +0.98).
- MMMU test의 네 값과 MMMU-Pro baseline 1회 평가(52.72)는 팀원이 측정한 최종값입니다. 나머지 값의 근거 파일은 아래
  "결과 확인" 절에 있습니다.

## 저장소 구성

```
MMDL-MMMU/
├── README.md               이 문서: 최종 결과, 보고서 요약, 수치별 근거 파일, 재현 방법
├── requirements.txt        평가 환경 (Python 3.11, CUDA 13.0, torch 2.11.0+cu130, vLLM 0.24.0)
├── reports/                최종 보고서(pdf)와 문서. 목록은 reports/README.md
├── results/                보고서 수치의 근거 결과 (문항별 응답 전문 포함). 목록은 results/README.md
│   ├── mmmu_val_baseline/    MMMU val baseline seed 0–4: 64.93 ± 0.94
│   └── mmmu_pro_standard/    MMMU-Pro standard, base와 GRPO v2 seed 5–9: 52.95, 55.03, 54.34
├── src/                    평가 코드
│   ├── run_eval.py           MMMU val 평가 1회: 프롬프트 → vLLM 생성 → 채점 → predictions.jsonl, scores.json
│   ├── eval.sh               MMMU val 5 seed 평가 + 집계
│   ├── analyze.py            집계(aggregate), 실패 분석(failures), 짝 비교(compare), 사례 추출(export)
│   ├── eval_pro.py           MMMU-Pro 평가(standard / vision), 짝 비교(compare), 5번 vote(vote)
│   ├── eval_pro.sh           MMMU-Pro seed 하나: smoke → GRPO v2 → base → 짝 비교
│   └── eval_pro_seeds.sh     MMMU-Pro 한 모델의 여러 seed (vote 입력)
├── experiments/            1차 과제와 학습 전 분석의 실험. 목록은 experiments/README.md
│   ├── ablation/             프롬프트·생성 예산·해상도·결정성 실험 (1차 보고서 §2–§3의 근거)
│   ├── failure_diagnosis/    실패 유형별 사례 25건(이미지·문제·응답 전문)과 태깅 결과
│   ├── pilot_forgetting/     망각 파일럿: PathVQA LoRA-SFT 학습 코드와 MMMU 평가
│   └── encoder_probe/        vision encoder 선형 탐침 코드와 결과
└── cloud/                  RunPod 실행 도구: 환경 설치, 결과 브랜치 push, pod 자동 종료 (cloud/README.md)
```

- 명령은 모두 레포 루트에서 실행합니다.
- 학습 코드(GRPO 등), vote·retry 분석, MMMU val의 학습·vote 실행 결과는 `solgyu-lee` 브랜치에 있습니다. 이 브랜치는
  정리 전 구조(코드가 레포 루트에 있음)를 그대로 씁니다. 브랜치별 내용은 아래 "브랜치" 절에 있습니다.

## 보고서 요약

### 1. 최종 method

| | 모델 | 평가 | MMMU val |
|---|---|---|---|
| baseline | base, 학습 없음 | seed 5개로 각각 1번 풀고 평균 | 64.93 ± 0.94 |
| ① GRPO v2 + 5번 vote (최종 method) | GRPO v2: ViRL39K 3,670문항, LoRA, 20 round | seed만 바꿔 5번 풀고 majority vote | 67.00 (+2.07) |
| ② base + 5번 vote | base, 학습 없음 | seed만 바꿔 5번 풀고 majority vote | 67.33 (+2.40) |

- GRPO v2는 응답을 끝내지 못하면(truncation) reward 0을 주도록 학습했습니다(끝까지 답하고 정답이면 1). 학습한 모델 중 base와의 차이가 가장 컸습니다(+0.34).
- 점수를 가장 크게 올린 것은 vote입니다(②, +2.40).

### 2. Training data와 fine-tuning (GRPO v2) set-up

ViRL39K에서 객관식 3,670문항을 골랐습니다.

| 단계 | 문항 수 |
|---|---|
| ViRL39K 전체 | 38,870 |
| 답이 `\boxed{A}`처럼 보기를 고르는 형태가 아님 | −28,723 |
| 이미지가 1장이 아님 | −1,064 |
| VL-Rethinker-32B가 늘 맞히는 문항(pass rate 1.0). smoke test에서 base(4B)도 4번 모두 맞혀 GRPO 학습 신호가 없음 | −5,031 |
| MMMU val 질문과 5-gram 겹침 비율이 0.8 이상 | 0 |
| MMMU val 이미지와 완전히 같음(픽셀값 SHA-256) | −32 |
| 수학·기하를 전체의 30%로 제한 | 4,020 → 3,670 |

구성: GradeSchool Science 1,560, GradeSchool Geometric 857, Tables/Diagrams/Charts 371, GradeSchool Non-Geo Math 244, Broader STEM 222,
Social Science 191, Spatial Reasoning 181, Commonsense 44.

| 항목 | 값 |
|---|---|
| 학습하는 parameter | LoRA rank 16, α 32, dropout 0. language model의 q, k, v, o, gate, up, down만 학습하고 vision encoder는 고정 |
| round 한 번 | 문항 64개 × 응답 4개. 4개가 모두 오답이면 4개를 더 생성 |
| rollout | vLLM, temperature 1.0, top_p 1.0, 최대 8,192 token(평가와 같은 한도와 이미지 해상도) |
| reward, advantage | 끝까지 답하고 정답이면 1, 아니면 0. advantage는 한 문항의 응답 4개 안에서 정규화 |
| loss | clipped surrogate(ε 0.2) + base와의 k3 KL(β 0.04), token-mean |
| update | group 4개마다 1 step, LR 1e-4 |
| 학습량 | 20 round, 약 145 update. 마지막 checkpoint(r019)를 평가 |
| 정지 규칙(guard) | 정답률 급락, truncation > 35%, KL divergence > 0.1, 길이 붕괴 중 하나라도 걸리면 멈춤 |
| 환경 | RTX 4090 24GB 1장. rollout은 vLLM 0.24.0, 학습은 HF transformers + PEFT 0.21.0 |
| 평가 | baseline과 같은 `run_eval.py` 설정. 문항 선택에 쓴 seed 0–4와 random stream이 겹치지 않게 seed 5–9로 평가 |

### 3. Baseline 대비 개선사항: truncation 감소

- 실행 한 번에 잘린 응답(900문항 중)이 base 평균 139개(seed 0–14, 15회)에서 GRPO v2 평균 109개(seed 5–9, 5회)로 줄었습니다.
  GRPO v2의 5회는 모두 base 15회 중 가장 적은 실행(123개)보다도 적습니다.
- 1회 평가 점수는 64.93 → 65.27(+0.34)로, base seed 간 표준편차(±0.94) 안입니다.
- 두 모델 모두 끝까지 답한 문항의 정답률은 70.8% → 70.9%로 변화가 없습니다. 점수 변화는 truncation 감소에서 나왔습니다.

### 4. 결과 분석: plasticity와 forgetting

base가 5번 풀어 맞힌 횟수로 문항을 Unsolved(0/5, 161문항), Unstable(1–4/5, 301문항), Solved(5/5, 438문항)로 나누고,
같은 seed·같은 문항끼리 짝지어 group별 accuracy가 baseline보다 몇 %p 바뀌었는지 쟀습니다. Unsolved가 오르면 plasticity,
Solved가 떨어지면 forgetting이고, Unstable은 vote가 답을 바꾸는 곳입니다. Net은 전체 900문항의 점수 변화입니다.

| 방법 | Unsolved (161) | Solved (438) | Unstable (301) | Net (900) |
|---|---|---|---|---|
| ① majority vote | **−3.2** | **+2.2** | **+7.6** | **+3.04** |
| ② truncation retry | −0.4 | +0.4 | **+3.9** | **+1.44** |
| GRPO v2 | +1.2 | +0.6 | +1.4 | +0.98 |
| A. 외부 풀이 SFT (풀이 포함) | **+7.7** | **−16.7** | **−8.5** | **−9.60** |
| A. 외부 풀이 SFT (정답만) | **+5.3** | **−25.4** | **−8.9** | **−14.40** |
| B. RFT (자기 정답 풀이) | +1.9 | +0.5 | −1.3 | +0.11 |
| C. SDFT (reference 재작성) | **+5.3** | **−5.9** | −3.5 | **−3.11** |
| D. 악보 판독 SFT | +2.1 | −0.4 | −0.3 | +0.07 |
| E. StructReward SFT | **+8.1** | **−19.2** | **−13.3** | **−12.33** |
| E. StructReward GRPO ×5 | +2.4 | **−3.5** | −1.5 | −1.78 |

굵은 값은 유의한 변화입니다. group 안의 문항을 2,000번 복원추출(bootstrap)해 구한 95% 신뢰구간이 0을 포함하지 않는 경우입니다.

- SFT는 plasticity를 얻었지만 forgetting이 더 컸습니다. Solved의 하락이 Unsolved의 상승을 상쇄해 net 성능이 떨어졌습니다.
- RFT는 forgetting도 plasticity도 없어 성능이 변하지 않았습니다.
- ② truncation retry는 8,192 token에서 잘린 응답만 다음 seed로 다시 푸는 inference 절차입니다. 최대 2번까지 다시 풀며, seed 10–14에서 66.58이었습니다.

### 5. 실패 케이스

시도한 다섯 가지 학습 방법 모두 baseline보다 유의미하게 오르지 않았습니다.

| 방법 | 가설 | MMMU val 최고 기록 |
|---|---|---|
| A. 외부 풀이 SFT | 모범 풀이를 가르치면 오른다 | 55.56 (5 seed 평균) |
| B. RFT v7–v8 | 자기가 작성한 정답 풀이로 SFT하면 가끔 맞히는 문항을 늘 맞히게 된다 | 64.78 (단일 seed) |
| C. SDFT v9–v12 | reference solution을 자기 말로 다시 쓴 풀이로 학습하면 근본적인 문제 풀이 성능이 오른다 | 62.04 (5 seed 평균) |
| D. 악보 판독 SFT | 악보 판독 데이터를 넣으면 악보 perception이 좋아져 Music 점수가 오른다 | 65.22 (5 seed 평균) |
| E. StructReward 재현 | 풀이 단계마다 맞았는지 reward를 주면(process reward) 문제 풀이 성능이 오른다 | 64.00 (단일 seed) |

baseline은 64.93 ± 0.94입니다. 방법별 설정·결과·교훈은 `solgyu-lee` 브랜치의
[reports/training_experiments.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/reports/training_experiments.md)에 있습니다.

### 6. Ablation

| | 1회 평가 | 5번 vote | vote의 점수 향상 |
|---|---|---|---|
| base | 64.93 | 67.33 | +2.40 |
| GRPO v2 | 65.27 | 67.00 | +1.73 |
| fine-tuning의 점수 향상 | +0.34 | −0.33 | |

점수 향상은 vote에서 나왔습니다. vote를 적용하면 GRPO v2가 base보다 오히려 0.33 낮습니다.

### 7. 최종 결과

맨 위 "최종 결과" 절의 표입니다.

### 8. 한계와 교훈

한계

1. fine-tuning으로 base와 구분되게 점수가 오른 모델이 없습니다.
2. 점수는 fine-tuning이 아니라 inference 방식을 바꿔서 올렸습니다.
3. 학습 데이터셋의 오염(contamination) 검사가 미흡했습니다. 동일한 문제를 제외하는 수준이었습니다.

교훈

1. 학습 문제에서 reward가 오른 것은 benchmark가 향상됐다는 근거가 아닙니다(보상 딜레마).
2. SFT로 못 풀던 문제의 성능은 올릴 수 있었지만, 대신 풀던 문제를 틀리게 됐습니다. 이 현상을 plasticity와 forgetting 개념으로 분석했습니다.

## 결과 확인: 보고서 수치와 레포 파일

`main`에 없는 파일은 `solgyu-lee` 브랜치에 있습니다(아래 링크는 그 브랜치로 갑니다). 실행 폴더마다 `scores.json`에 과목별 정확도,
잘린 응답 수, 실행 설정 전체(`config`)가 들어 있습니다.

| 보고서 | 수치 | 근거 파일 |
|---|---|---|
| baseline 1회 평가 (1·3·6·7장) | 64.93 ± 0.94 | [results/mmmu_val_baseline/scores.json](results/mmmu_val_baseline/scores.json): seed 0–4. 문항별 응답 전문은 `results/mmmu_val_baseline/seed*/predictions.jsonl` |
| GRPO v2 1회 평가, + 5번 vote (1·3·6·7장) | 65.27 ± 1.21, 67.00 | [runs/grpo_v2_r019_full/vote_5to9.txt](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/runs/grpo_v2_r019_full/vote_5to9.txt): seed 5–9가 각각 65.33, 64.44, 67.22, 65.22, 64.11 |
| Baseline 5번 vote (1·6·7장) | 67.33 | [runs/base_vote/vote_5to9.txt](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/runs/base_vote/vote_5to9.txt): 같은 seed(5–9) base 1회 평균은 64.29 |
| truncation 139 → 109 (3장) | base 15회 평균 139.3(최소 123), GRPO v2 5회 평균 109.0(최대 116) | 각 실행 `scores.json`의 `truncated`. base는 [results/mmmu_val_baseline/](results/mmmu_val_baseline/)(seed 0–4), [runs/base_vote/](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee/runs/base_vote)(5–9), [runs/base_retry/](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee/runs/base_retry)(10–14), GRPO v2는 [runs/grpo_v2_r019_full/](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee/runs/grpo_v2_r019_full) |
| 끝까지 답한 문항의 정답률 (3장), truncation retry (4장) | 70.8% → 70.9%, 66.58 | [vote/protocol.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/vote/protocol.md): 실행 전에 등록한 vote·retry 규칙과 결과 기록 |
| 학습 데이터 (2장) | 38,870 → 3,670 | [grpo/data/pool_summary.json](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/grpo/data/pool_summary.json), 만드는 코드는 [grpo/prepare_virl.py](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/grpo/prepare_virl.py) |
| Net 열 (4장) | +3.04, +1.44, +0.98, −9.60 … | 같은 seed base와의 점수 차이입니다(예: 67.33 − 64.29, 65.27 − 64.29, 55.56 − 65.16). 실행별 점수 색인은 [runs/README.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/runs/README.md) |
| group별 값 (4장) | Unsolved, Solved, Unstable 열 | 레포에 없습니다. 문항별 응답이 있어야 계산할 수 있는데, 11/09 이후 실행의 응답 전문과 이 분해를 계산한 코드가 레포에 없습니다 |
| 방법별 최고 기록 (5장) | 55.56, 64.78, 62.04, 65.22, 64.00 | [runs/README.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/runs/README.md)의 실행별 점수 |
| MMMU-Pro GRPO v2 1회 평가, 5번 vote 두 가지 (7장) | 52.95, 55.03, 54.34 | [results/mmmu_pro_standard/](results/mmmu_pro_standard/README.md): base와 GRPO v2의 seed 5–9, 문항별 응답 전문 포함. 아래 재현 ①로 GPU 없이 다시 계산 |
| MMMU-Pro baseline 1회 평가 (7장) | 52.72 | 팀원이 측정한 최종값입니다. 이 실행의 응답 파일은 레포에 없습니다. 레포의 base seed 5 실행(52.31, [scores.json](results/mmmu_pro_standard/base_seed5/scores.json))은 5번 vote의 입력입니다 |
| MMMU test (7장) | 63.27, 63.82, 65.31, 65.52 | 팀원이 측정한 최종값입니다. MMMU test는 정답이 공개되지 않아 EvalAI에 응답을 제출해 채점하며, 그 응답과 제출 파일은 레포에 없습니다 |

## 재현 (보고서 9장)

| 항목 | 내용 |
|---|---|
| 환경 | Python 3.11, CUDA 13.0, torch 2.11.0+cu130, vLLM 0.24.0, transformers 5.13.0, datasets 5.0.1([requirements.txt](requirements.txt)). 학습할 때는 PEFT 0.21.0과 accelerate를 추가 |
| GPU | RTX 4090 24GB 1장(bf16) |
| 고정한 revision | Qwen3-VL-4B-Instruct `ebb281ec`, MMMU `98e6ac0c`, MMMU-Pro `0d7426df`, ViRL39K `812ec617` |
| determinism | `VLLM_BATCH_INVARIANT=1`로 같은 seed를 다시 돌리면 900개 응답 중 899개가 같습니다. 기계가 다르면 같은 seed라도 응답이 달라서(RunPod에서는 60문항 중 2개만 일치) MMMU val은 로컬 RTX 4090에서만 평가했고, 짝지어 비교할 두 모델은 같은 기계에서 돌렸습니다. 다른 기계에서 다시 돌리면 점수가 seed 간 편차 안에서 달라질 수 있습니다 |

설정이 다른 실행은 `src/analyze.py`와 `src/eval_pro.py`가 평균이나 비교를 거부하므로, 조건이 다른 결과가 섞이지 않습니다.

### ① GPU 없이 저장된 결과로 확인 (main)

Python 3만 있으면 됩니다(표준 라이브러리만 씀).

```bash
git clone https://github.com/jinyoung924/MMDL-MMMU && cd MMDL-MMMU
python src/analyze.py aggregate results/mmmu_val_baseline/seed* && git status --short results   # baseline 64.93 ± 0.94. 같은 내용으로 다시 쓰므로 변경 없음
python src/eval_pro.py vote results/mmmu_pro_standard/v2_seed{5,6,7,8,9}     # MMMU-Pro GRPO v2 + 5번 vote 55.03
python src/eval_pro.py vote results/mmmu_pro_standard/base_seed{5,6,7,8,9}   # MMMU-Pro Baseline 5번 vote 54.34
python src/eval_pro.py compare results/mmmu_pro_standard/base_seed5 results/mmmu_pro_standard/v2_seed5   # MMMU-Pro seed 5: base 52.31, GRPO v2 52.95
```

MMMU-Pro seed 8·9는 앞선 seed로 vote가 이미 정해진 문항을 건너뛰었습니다(`--only-undecided`). 그래도 5번 vote의 결과는
모든 문항을 푼 것과 같습니다. 자세한 설명은 [results/mmmu_pro_standard/README.md](results/mmmu_pro_standard/README.md)에 있습니다.

### ② MMMU val baseline 다시 돌리기 (GPU, main)

```bash
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu130
bash src/eval.sh Qwen/Qwen3-VL-4B-Instruct repro/base                               # seed 0–4 × 900문항, seed당 약 77분 → 64.93 ± 0.94
python src/analyze.py compare results/mmmu_val_baseline/seed* vs repro/base/seed*   # 레포의 결과와 문항 단위로 비교
```

`src/eval.sh`는 `scores.json`이 이미 있는 seed를 건너뛰므로 새 폴더에 씁니다. main의 `src/run_eval.py`는 9/28 채점 기준
(채점 버그 수정 전)이라 `results/mmmu_val_baseline/`과 같은 기준으로 채점합니다.

### ③ 최종 method: GRPO v2 + 5번 vote (`solgyu-lee` 브랜치)

학습 코드(`grpo/`), vote·retry 분석(`analyze.py vote`, `analyze.py retry`), 채점 버그를 고친 `run_eval.py`는
[`solgyu-lee`](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee) 브랜치에 있습니다. 이 브랜치는 정리 전 구조라
코드가 레포 루트에 있습니다(`eval.sh`, `run_eval.py`, `analyze.py`).

```bash
git switch solgyu-lee      # git-lfs가 있으면 GRPO v2 adapter(132MB)도 함께 받습니다. 없으면 grpo/README.md의 curl 명령으로 받습니다

# ② baseline + 5번 vote: seed 5–9 → 1회 평균 64.29, vote 67.33
SEEDS="5 6 7 8 9" bash eval.sh Qwen/Qwen3-VL-4B-Instruct repro/base_vote
python analyze.py vote repro/base_vote/seed*

# ① GRPO v2 + 5번 vote: 올려 둔 r019 adapter로 seed 5–9 → 1회 65.27 ± 1.21, vote 67.00
for s in 5 6 7 8 9; do
  python run_eval.py --enable-lora --lora-adapter grpo/runs/v2/ckpt/r019 --seed $s --out repro/v2/seed$s
done
python analyze.py vote repro/v2/seed*

# truncation retry: seed 10–14 → 66.58
SEEDS="10 11 12 13 14" bash eval.sh Qwen/Qwen3-VL-4B-Instruct repro/base_retry
python analyze.py retry repro/base_retry/seed*

# GRPO v2 학습부터: ViRL39K → 3,670문항 → 20 round → grpo/runs/v2/ckpt/r019
pip install --no-deps peft==0.21.0 accelerate
python grpo/prepare_virl.py
V=v2 bash grpo/chain.sh --lr 1e-4
python grpo/grpo.py merge --adapter grpo/runs/v2/ckpt/r019 --out ckpt/grpo_v2_r019   # LoRA를 합친 전체 checkpoint가 필요할 때
```

- `grpo/chain.sh`와 `grpo/loop.sh`는 학습한 서버의 conda 경로(`/home/leesg17/miniconda3`)를 씁니다. 자기 환경에 맞게 바꿔서 실행합니다.
  자세한 절차와 주의점은 [grpo/README.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/grpo/README.md)에 있습니다.
- `solgyu-lee`의 `runs/`에 있는 원래 실행에는 11/09 이후 응답 전문이 없어서(점수와 비교 출력만 있음), vote와 retry는 평가부터 다시 돌립니다.

### ④ MMMU-Pro 다시 돌리기 (GPU, main)

```bash
git switch main
ADAPTER=$PWD/repro/v2_r019 EARLY_STOP=1 bash src/eval_pro_seeds.sh standard repro/pro v2   5 6 7 8 9   # adapter가 없으면 solgyu-lee에서 받아 sha256을 확인
EARLY_STOP=1                            bash src/eval_pro_seeds.sh standard repro/pro base 5 6 7 8 9
python src/eval_pro.py vote repro/pro/v2_seed{5,6,7,8,9}         # 레포의 값 55.03
python src/eval_pro.py vote repro/pro/base_seed{5,6,7,8,9}       # 레포의 값 54.34
python src/eval_pro.py compare repro/pro/base_seed5 repro/pro/v2_seed5
```

`EARLY_STOP=1`이면 seed 8·9에서 앞선 seed로 vote가 정해진 문항을 건너뜁니다(vote 결과는 같음). 레포의 실행도 이렇게
만들었습니다. RTX 4090 한 대에서 seed 6–9를 두 모델 모두 돌리는 데 1,111.8분이 걸렸습니다.

## 브랜치

| 브랜치 | 내용 |
|---|---|
| `main` (이 브랜치) | 평가 코드(`src/`), 보고서 수치의 근거 결과(`results/`: MMMU val baseline, MMMU-Pro), 1차 과제 실험(`experiments/`), 최종 보고서와 문서(`reports/`), RunPod 실행 도구(`cloud/`) |
| [`solgyu-lee`](https://github.com/jinyoung924/MMDL-MMMU/tree/solgyu-lee) | **학습과 vote 실험 전체.** GRPO·RFT·SDFT(`grpo/`), StructReward·어려운 문항 GRPO(`structreward/`), 악보 판독 SFT(`music/`, `targets/`), vote·retry(`analyze.py`, `vote/`), 채점 버그 수정과 재채점, 모든 MMMU val 실행 결과(`runs/`, 색인은 `runs/README.md`), GRPO v2 adapter(Git LFS). 정리 전 구조(코드가 레포 루트) |
| [`reports`](https://github.com/jinyoung924/MMDL-MMMU/tree/reports) | 학습 데이터 후보의 contamination 간이 검사(`decontam/`, `reports/decontam_review.md`), 데이터셋 조사표 완성본 |
| [`dongjun-lee`](https://github.com/jinyoung924/MMDL-MMMU/tree/dongjun-lee) | 데이터셋별 SFT 효과 측정 파이프라인(`data_ablation/`, 실행 결과는 올라오지 않음), 1차 과제 개인 제출물(`submission/`) |
| [`yeongmin-lee`](https://github.com/jinyoung924/MMDL-MMMU/tree/yeongmin-lee) | GRPO 학습 데이터 후보 비교(`data/candidates.md`) |
| [`jinyoung-kim`](https://github.com/jinyoung924/MMDL-MMMU/tree/jinyoung-kim) | 초기 개인 baseline 파이프라인(9/21–26) |
| `results/podtest`, `results/pro_vision`, `results/pro_std_vote` | main에 병합하지 않은 RunPod 결과 브랜치입니다(`results/` 폴더와는 별개). podtest는 RunPod 재현성 점검(같은 seed인데 60문항 중 2개만 일치), pro_vision은 MMMU-Pro vision 설정의 GRPO v2 seed 5 한 번(보고서에 쓰지 않음), pro_std_vote는 중단된 실행입니다 |

## 레포에 없는 것

- 가중치: GRPO v2 20회차 adapter만 `solgyu-lee`에 Git LFS로 있습니다(`grpo/runs/v2/ckpt/r019/`, 132MB, sha256은
  `runs/grpo_v2_r019_full/seed5/adapter_manifest.json`). LoRA를 합친 checkpoint와 다른 실험의 adapter는 스크립트로 다시 만듭니다.
- 11/09 이후 MMMU val 실행의 응답 전문(약 300MB): 점수(`scores.json`)와 비교 출력(`vote_*.txt` 등)만 있으며, 재현 ③으로 다시 만듭니다.
- 학습 중간 산출물(48GB)과 탐침 입력 데이터(`experiments/encoder_probe/data/`, 831MB): 각 폴더의 스크립트로 다시 만듭니다.
- 보고서 4장 group별 분해의 계산 코드.
- MMMU test와 MMMU-Pro baseline 1회 평가(52.72)의 응답 파일. 팀원이 측정한 값입니다.
- 실행 로그(`*.log`), 초기 임시 분석, 수업 과제 안내문, 참고 논문 PDF.

## 문서 읽는 순서

1. [reports/MMDL_최종발표_final_2.pdf](reports/MMDL_최종발표_final_2.pdf): 최종 보고서
2. [reports/논리전개순서.md](reports/논리전개순서.md): 10/13 이후의 시도를 시간 순서로 정리. 왜 다음 실험으로 넘어갔는지와 근거
3. `solgyu-lee`의 [reports/training_experiments.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/reports/training_experiments.md):
   학습 실험별 설정·결과·교훈. 실행별 점수는 [runs/README.md](https://github.com/jinyoung924/MMDL-MMMU/blob/solgyu-lee/runs/README.md)
4. [reports/mmmu_baseline.md](reports/mmmu_baseline.md): 1차 과제 보고서(9/28 제출본). 평가 파이프라인의 선택과 근거, 공식 수치(67.4)와의
   격차 분석. 제출 전 상세판은 [reports/상세버전.md](reports/상세버전.md)
5. [reports/improvement_strategy.md](reports/improvement_strategy.md): 학습 전에 세운 전략(9/26). 부록 A에 9월 실행 전체 목록
6. [experiments/failure_diagnosis/README.md](experiments/failure_diagnosis/README.md): 실패 사례집. 판정 절차는
   [reports/failure_tagging_protocol.md](reports/failure_tagging_protocol.md)
7. 그 밖에: [reports/literature_notes.md](reports/literature_notes.md)(문헌), [reports/dataset_search.md](reports/dataset_search.md)(데이터셋 후보와
   contamination 검사 절차), [experiments/pilot_forgetting/README.md](experiments/pilot_forgetting/README.md),
   [experiments/encoder_probe/results.md](experiments/encoder_probe/results.md), [reports/발표내용_v1.md](reports/발표내용_v1.md)(발표 대본 초안),
   [cloud/README.md](cloud/README.md)(RunPod 운영 절차)

폴더별 목록은 [reports/README.md](reports/README.md), [results/README.md](results/README.md), [experiments/README.md](experiments/README.md)에 있습니다.

## 결과 파일 형식

- `<run>/predictions.jsonl`: 한 줄이 한 문항입니다. `id`, `subject`, `prompt`, `response`(응답 전문), `parsed`, `gold`, `correct`,
  `truncated`(8,192 token에서 잘림), `fallback_guess`(답을 못 찾아 무작위로 고름), `answer_tag_found`. MMMU val에는 `img_type`,
  `topic_difficulty`도 있고, 서술형 문항의 `parsed`는 `null`입니다(점수에는 영향 없음. vote 같은 후처리에서는 `response`에서 다시 파싱).
  MMMU-Pro에는 `setting`, `n_options`가 있습니다.
- `<run>/scores.json`: 과목별 정확도, 전체 정확도, 잘린 응답 수, 실행 설정 전체(`config`). MMMU val은 30과목 평균, MMMU-Pro는 문항 평균입니다.
- RunPod 실행에는 실행한 코드의 commit, GPU, 시작·종료 시각을 적은 `cloud_run.json`과 `requirements.lock.txt`가 함께 있습니다
  (MMMU-Pro seed 6–9는 [results/mmmu_pro_standard/runpod/](results/mmmu_pro_standard/runpod/)).
- 문항 `id`가 MMMU·MMMU-Pro 원본과 같아서, 다른 파이프라인의 결과와 문항 단위로 맞대어 볼 수 있습니다.

## RunPod 실행

MMMU-Pro seed 6–9는 RunPod에서 돌렸습니다. pod는 결과를 `results/<RUN_NAME>` 브랜치로 push하고, 남길 결과만 main의
`runs/<RUN_NAME>/`로 병합합니다. 보고서에 쓴 결과는 그 뒤 `results/` 아래로 옮깁니다. 절차와 git 규칙은
[cloud/README.md](cloud/README.md) §0에 있습니다.
