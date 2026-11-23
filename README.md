# Qwen3-VL-4B × MMMU-val — 평가 파이프라인, 실패 진단, 성능 개선 실험

Qwen3-VL-4B-Instruct를 MMMU validation 900문항으로 평가하는 **재현 가능한 파이프라인**과, 그 위에서 한 실패 진단·성능 개선 실험(2026-09-18 ~ 11-19)입니다.
fine-tuning한 모델도 체크포인트 경로만 바꿔 같은 조건으로 다시 평가합니다.

## 결과 요약

기준선은 base가 한 번씩 푼 5 seed 평균 **65.16 ± 0.93**입니다(seed 0–4: 64.67 / 66.78 / 64.89 / 64.44 / 65.00, Qwen 공식 67.4).

### 점수를 올린 방법

base의 한 번 풀기 점수는 seed 묶음마다 조금씩 다릅니다(64.29 ~ 65.16, 열다섯 번 평균 64.86). 그래서 각 방법을 **같은 seed의 base 한 번 풀기**와 같은 문항끼리 짝지어 비교했습니다.

| 방법 | 가중치 | seed | MMMU val | 같은 seed의 base 한 번 풀기 | 차이 (95% CI) | 추론 비용 |
|---|---|---|---|---|---|---|
| **base + 5번 다수결** | 그대로 | 5–9 | **67.33** | 64.29 | **+3.04 (+1.76 ~ +4.36)** | 5배 |
| GRPO v2 + 5번 다수결 | GRPO 학습 | 5–9 | 67.00 | 64.29 | +2.71 (+0.82 ~ +4.47) | 5배 |
| **base + 잘리면 다시 풀기** (2번까지) | 그대로 | 10–14 | **66.58** | 65.13 | **+1.44 (+0.89 ~ +2.07)** | 1.75배 |
| GRPO v2 (20회차), 한 번 풀기 | GRPO 학습 | 5–9 | 65.27 ± 1.21 | 64.29 | +0.98 (−0.22 ~ +2.22) | 1배 |

- **5번 다수결이 가장 많이 올렸습니다.** base가 같은 문제를 seed만 바꿔 5번 풀고 가장 많이 나온 답을 채점합니다. 규칙을 정할 때 보지 않은 seed 5–9에서 +3.04였습니다. seed 묶음에 따라 +1.53 ~ +3.04로 달라지고, base 열다섯 번 실행에서 다섯 번을 고르는 모든 조합(3,003가지)의 평균은 66.92이므로, 기대 이득은 약 +2점입니다.
- **잘리면 다시 풀기는 더 적은 비용으로 +1.4점입니다.** base 응답의 약 15%가 토큰 한도(8,192)에서 잘립니다. 잘린 응답을 버리고 같은 문제를 다음 seed로 처음부터 다시 풀게 합니다. 규칙을 정할 때 보지 않은 seed 10–14에서 확인했고, 생성량은 75% 늘어납니다.
- **GRPO v2는 학습한 모델 중 base와의 차이가 가장 컸습니다(+0.98).** 다만 차이의 CI가 0을 포함하고, base 열 번 평균(64.72)과 비교하면 +0.54(−0.52 ~ +1.63)라서 seed 간 변동과 구분되지 않습니다. 확실히 달라진 것은 잘린 응답 수입니다(한 번에 141 → 109개, v2의 다섯 실행 모두 base의 어느 실행보다 적음). 두 모델이 모두 끝까지 쓴 문항의 정답률은 그대로입니다(70.8 → 70.9%).
- **GRPO v2에 다수결을 얹어도 base 다수결보다 높아지지 않았습니다.** 67.00은 base 한 번 풀기보다 +2.71 높지만, 같은 seed의 base 다수결 67.33과는 차이가 없습니다(−0.33, CI −2.56 ~ +1.78). v2는 다수결이 정답으로 바꿔 주던 문항을 이미 매번 맞히므로, 두 이득이 겹칩니다.
- **다수결과 다시 풀기는 추론 절차를 바꾼 것입니다.** 가중치, 프롬프트, 샘플링 설정, 900문항은 그대로입니다. 투표와 다시 풀기 판단에는 정답을 쓰지 않고, MMMU val은 평가에만 썼습니다. 두 규칙 모두 먼저 등록한 뒤 처음 보는 seed로 확인했습니다([vote/protocol.md](vote/protocol.md)).

### 그 밖에 시도한 것

아래 시도 가운데 base와 구분되게 오른 것은 없습니다. 괄호 안은 base 65.16과의 차이이고, 따로 적지 않은 것은 seed 하나로 잰 값입니다(seed 하나로는 약 2.1점보다 작은 차이를 가르지 못합니다).

| 방법 | 기간 | 무엇을 했나 | MMMU val | 결과 |
|---|---|---|---|---|
| 외부 풀이 SFT (도표 v1) | 10/28–29 | 직접 쓴 풀이 19개로 LoRA SFT | 5 seed 55.56 (−9.6), 정답만 학습하면 50.76 (−14.4) | 응답이 짧아지며 크게 하락 |
| 안정성 SFT와 원인 분석 | 10/29–11/02 | Geometry3K 24–32문항으로 SFT 변형 10여 가지 | 측정 안 함 | 학습 문항만 외우고 새 문항은 base 이하 |
| GRPO v1 | 11/02–03 | 정답 보상 GRPO, K12 객관식, LR 1e-5 | 측정 안 함 | 학습량 부족. LR을 1e-4로 올린 것이 v2 |
| GRPO v3–v5 | 11/03–05 | 판정 모델의 과정 보상, 어려운 주관식, 잘린 답 제외 | v5 63.78 (−1.38) | v4는 짧은 오답으로 무너짐, v5는 개선 없음 |
| 프롬프트·교사 후보 점검 | 11/05, 11/07 | 간결 지시문, 8B·8B-Thinking·30B 모델 평가 | 지시문 59.44, 8B 68.56, 8B-Thinking 66.11, 30B 70.44 | 8B를 교사로 채택. 30B는 기준 미달 |
| GRPO v6 | 11/06 | 8B 교사의 on-policy 증류 + 정답 보상 | 63.78 / 64.11 / 65.11 (10·20·30회차) | 개선 없음, 망각 없음 |
| RFT v7·v8 | 11/07–09 | base의 자기 정답 풀이로 SFT | v8 64.78 (−0.38) | 같은 분포의 안 본 문항에서도 향상 없음 |
| SDFT v9–v12 | 11/09–10 | 참고 해설을 자기 말로 쓴 풀이로 SFT, 자기 풀이를 섞어 보호 | v11 5 seed 62.04 (−3.11, 유의한 하락) | 못 풀던 문항은 오르고 풀던 문항은 내려 상쇄 |
| 악보 판독 SFT 1–3차 | 11/12–14 | 합성 악보로 음 읽는 법을 가르침 | 5 seed 65.22 (+0.07), 65.13 (−0.02) | 판독은 44 → 89%, Music 점수는 그대로 |
| StructReward 재현 | 11/14–16 | 논문의 준비 SFT와 과정 보상 GRPO 5번 | 준비 SFT 52.33 (논문 방식), 63.44 (자기 풀이). GRPO 61.89 ~ 64.00 | 재현되지 않음. 잘린 응답 증가 |
| 어려운 문항 GRPO | 11/16–17 | base가 절반쯤 맞히는 660문항, 정답 보상 | 64.89 (25회차), 64.11 (47회차) | 이득 없음 |
| GRPO v2 이어 학습 | 11/18 | v2를 같은 설정으로 40회차까지 | 65.67 (30회차), 63.56 (40회차) | 잘림이 더 줄지 않아 v2 20회차 유지 |
| 토큰 한도 16,384 | 11/18–19 | 잘린 141문항만 한도를 두 배로 | 정답 51 → 51개 | 이득 없음 |

- 외부에서 온 풀이로 SFT하면 모델의 풀이 방식이 바뀌어 점수가 떨어졌습니다. 자기 풀이로 학습하면 유지되지만 오르지 않았습니다.
- 학습 문제에서 좋아진 것은 MMMU로 옮겨 가지 않았고, 같은 분포의 안 본 문항에서도 나타나지 않았습니다.
- GRPO v2의 이득 대부분(+0.54 가운데 +0.44)과 다시 풀기의 이득은 잘린 응답에서 나왔습니다. 모델이 푸는 능력을 올린 방법은 아직 없습니다.

실험별 설정·결과·교훈은 [reports/training_experiments.md](reports/training_experiments.md)에, 실행별 점수는 [runs/README.md](runs/README.md)에 있습니다.

## 빠른 시작

```bash
pip install -r requirements.txt                                    # vLLM 0.24.0, RTX 4090 24GB에서 검증
bash eval.sh                                                       # 5 seed × 900문항 → results/ (seed당 약 76분)
bash eval.sh /abs/path/to/checkpoint results_ft                    # fine-tuned 모델 (LoRA는 먼저 병합)
python analyze.py compare results/seed* vs results_ft/seed*        # 같은 seed·같은 문항끼리 전후 비교 (망각 포함)
SEEDS=0 bash eval.sh <병합 모델> runs/X && python analyze.py compare results/seed* vs runs/X/seed0 --base-mean 1   # 개발 단계 단일 seed 판정 (전략 §5.5)
python analyze.py failures results/seed*                           # 늘 틀림 / 가끔 맞힘 / 늘 맞힘, 잘림·루프 분해
python analyze.py vote results/seed*                               # 5번 다수결 (seed 0–4: 67.89)
python analyze.py retry results/seed*                              # 잘리면 다시 풀기 (seed 0–4: 2번까지 66.16)
```

같은 명령이면 같은 결과가 나옵니다(같은 seed 재실행 899/900 일치). 설정이 다른 실행은 `analyze.py`가 평균·비교를 거부합니다.
위 표의 seed 5–9, 10–14 실행은 `SEEDS="5 6 7 8 9" bash eval.sh Qwen/Qwen3-VL-4B-Instruct runs/base_vote`, `SEEDS="10 11 12 13 14" bash eval.sh Qwen/Qwen3-VL-4B-Instruct runs/base_retry`로 다시 만듭니다.

## 폴더

| 경로 | 내용 |
|---|---|
| `run_eval.py` | 평가 1회: 프롬프트 구성 → vLLM 생성 → 채점 → `predictions.jsonl`, `scores.json` |
| `eval.sh` | 한 줄 실행: 5 seed 평가 + 집계 |
| `analyze.py` | 집계(`aggregate`), 실패 분석(`failures`), 사례 추출(`export`), 전후 비교(`compare`), 다수결(`vote`), 잘리면 다시 풀기(`retry`) |
| `results/` | 공식 베이스라인 5 seed. 문항별 응답 전문 포함 |
| `runs/` | 그 밖의 모든 MMMU 평가 결과. 폴더별 내용과 점수는 [runs/README.md](runs/README.md) |
| `reports/` | 보고서와 문서 (아래 읽는 순서) |
| `ablation/` | 프롬프트·생성 예산·해상도·재현성 실험 |
| `failure_diagnosis/` | 실패 유형별 사례집 (이미지·문제·5 seed 응답) |
| `vote/` | 다수결, 잘리면 다시 풀기, 토큰 한도 확인의 사전 등록 규칙과 실행 기록 |
| `grpo/` | GRPO v1–v6·v2 이어 학습, RFT v7–v8, SDFT v9–v12의 코드, 실행 스크립트, 사전 등록 프로토콜 |
| `structreward/` | StructReward 재현과 어려운 문항 GRPO의 코드와 프로토콜 |
| `music/`, `targets/` | 악보 판독 SFT(문항 생성기, 체인, 프로토콜)와 다음 후보 태깅·화학 구조식 시험 |
| `pilot_diagram/`, `scripts/`, `data/` | 도표 SFT 파일럿 코드·결과, 학습 데이터 감사·준비 스크립트와 출처 고정 요약 |
| `pilot_forgetting/`, `encoder_probe/` | 망각 파일럿(PathVQA LoRA-SFT)과 비전 인코더 탐침 |

## 읽는 순서

1. [reports/training_experiments.md](reports/training_experiments.md): **성능 개선 실험 전체 정리.** 시도한 방법마다 설정·결과·교훈. 세부는 [reports/sft_pilots.md](reports/sft_pilots.md), [grpo/README.md](grpo/README.md), [structreward/README.md](structreward/README.md), [vote/protocol.md](vote/protocol.md)
2. [reports/mmmu_baseline.md](reports/mmmu_baseline.md): 1차 과제 보고서. 파이프라인의 모든 선택과 근거, 공식 수치와의 격차 분석
3. [reports/improvement_strategy.md](reports/improvement_strategy.md): 학습 전에 세운 전략(11/07까지). 실패 유형과 원인, 학습 방향, 망각 측정 계획. 부록 A에 9월 실행 목록
4. [failure_diagnosis/README.md](failure_diagnosis/README.md): 실패 사례. 판정 절차는 [reports/failure_tagging_protocol.md](reports/failure_tagging_protocol.md)
5. [reports/literature_notes.md](reports/literature_notes.md): 전략에 쓴 문헌
6. [pilot_forgetting/README.md](pilot_forgetting/README.md), [encoder_probe/results.md](encoder_probe/results.md)

## 결과 파일 형식 (팀원 결과와 비교할 때)

- `<run>/predictions.jsonl`: 한 줄 = 한 문항. `id`, `subject`, `img_type`, `topic_difficulty`, `prompt`, `response`(응답 전문),
  `parsed`, `gold`, `correct`, `truncated`(8,192토큰에서 잘림), `fallback_guess`(답을 못 찾아 무작위), `answer_tag_found`.
  서술형 문항의 `parsed`는 `null`입니다(점수에는 영향 없음. 투표 등 후처리 시 `response`에서 다시 파싱).
- `<run>/scores.json`: 과목별 정확도, 30과목 평균, 실행 설정 전체(`config`).
- 문항 `id`가 MMMU와 같으므로 다른 파이프라인 결과와 문항 단위로 맞대어 볼 수 있습니다.

## 레포에 없는 것

- 모델 가중치: LoRA 어댑터와 병합 체크포인트는 올리지 않았습니다. 예외는 GRPO v2 20회차 어댑터 하나입니다([grpo/runs/v2/ckpt/r019/](grpo/runs/v2/ckpt/r019/), 132MB, Git LFS, 받는 방법은 [grpo/README.md](grpo/README.md) "레포에 없는 것"). 나머지는 각 폴더의 체인 스크립트로 다시 만듭니다([grpo/README.md](grpo/README.md), [structreward/README.md](structreward/README.md), [pilot_diagram/README.md](pilot_diagram/README.md), `pilot_forgetting/train_sft.py`).
- 11/09 이후 실행의 MMMU 응답 전문(`runs/**/predictions.jsonl`, 약 300MB). 점수는 `scores.json`, base와의 비교는 `compare_*.txt`·`vote_*.txt`에 있습니다.
- 학습 중간 산출물과 외부 데이터: `grpo/runs/`(48GB), `structreward/data/`(VisualPRM400K, 92GB), `music/data/`, 탐침 입력 데이터(`encoder_probe/data/`, 831MB). 다시 만드는 방법은 `.gitignore`의 주석과 각 폴더 문서에 있습니다.
- 실행 로그, 초기 임시 분석, 수업 과제 안내문.
- 안정성 SFT 실험의 세부 기록(보고서 30여 개, `pilot_diagram/stability_v1/`·`pilot_diagram/v2/`의 코드와 실험 폴더). 요약은 [reports/sft_pilots.md](reports/sft_pilots.md).
- 중복 검사용 보호 인덱스(`data/*/protected_image_index.json`): MMMU test의 ID·해시가 들어 있어 넣지 않았습니다. `scripts/`로 다시 만듭니다.
- 학습·탐침 환경은 평가 환경에 `peft`, `accelerate`(탐침은 `verovio`, `cairosvg`, `scikit-learn`도)를 더한 것입니다.

루트의 `mmmu_baseline.md`는 `main` 브랜치의 파일입니다. 이 브랜치의 보고서는 `reports/mmmu_baseline.md`입니다.
