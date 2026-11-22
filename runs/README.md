# runs/ — MMMU val 평가 결과 색인

공식 베이스라인(seed 0–4, 65.16 ± 0.93)은 루트의 `results/`에 있고, 그 밖의 모든 평가 결과가 여기에 있습니다.
폴더마다 `seed<N>/scores.json`(과목별 정확도와 실행 설정)이 있습니다. 설정·결과·해석은 [reports/training_experiments.md](../reports/training_experiments.md)(아래 표의 §)에 있습니다.

- 점수는 MMMU val 900문항의 정확도이고, seed가 여러 개면 평균입니다. "216"은 base가 5번 중 1–3번 맞힌 216문항만 푼 진단이고, "Music"은 Music 30문항만 푼 실행입니다.
- 응답 전문(`predictions.jsonl`)은 11/09 이전의 900문항 실행에만 들어 있습니다. 그 뒤의 실행은 점수와 base 비교 출력(`compare_*.txt`, `vote_*.txt`)만 올렸습니다.

## base (가중치 그대로)

| 폴더 | 무엇 | seed | 점수 | § |
|---|---|---|---|---|
| `base_vote/` | 다수결 확인용 새 seed. `vote_5to9.txt`, `vote_all10.txt` | 5–9 | 한 번 풀기 64.29, **5번 다수결 67.33** | 5 |
| `base_retry/` | 잘리면 다시 풀기 확인용 새 seed | 10–14 | 한 번 풀기 65.13, **2번까지 다시 풀기 66.58**, 5번 다수결 66.67 | 5 |
| `limit_test/` | seed 5에서 잘린 141문항만 토큰 한도 16,384로 다시 (`ids_seed5_cut.txt`) | 5 | 정답 51 → 51개 | 5 |
| `base_music_check/`, `base_music_mem/` | 환경 확인: Music 30문항을 다시 돌려 공식 응답과 30개 모두 일치 (뒤쪽은 GPU 점유율 0.75) | 0 | Music 40.0 | 5 |
| `diag_ste_base/` | 간결하게 답하라는 지시문(STE식) | 0 | 59.44 | 3 |
| `diag_direct/base/` | 바로 답하라는 프롬프트 (`--prompt-style mmmu`) | 0 | 61.00 | 6 |
| `diag_base_format/` | 평가 프롬프트에 단계 형식 지시만 덧붙임 | 0 | 64.67 | 6 |

## 교사 후보 (다른 모델, 평가만)

| 폴더 | 모델 | seed | 점수 | § |
|---|---|---|---|---|
| `diag_teacher_8b_instruct_fp8/` | Qwen3-VL-8B-Instruct-FP8 | 0 | 68.56 | 3 |
| `diag_teacher_8b_thinking_fp8/` | Qwen3-VL-8B-Thinking-FP8 | 0 | 66.11 | 3 |
| `diag_teacher_30b_a3b_awq/` | Qwen3-VL-30B-A3B-Instruct-AWQ | 0 | 70.44 | 요약 표 |

## 학습한 모델

| 폴더 | 무엇 | seed | 점수 | § |
|---|---|---|---|---|
| `grpo_v1_r009_216/` | GRPO v1 10회차 | 5, 6 | 216 진단 | 2 |
| `grpo_v2_r009_216/`, `grpo_v2_r019_216/` | GRPO v2 10·20회차 | 5, 6 | 216 진단 | 2 |
| **`grpo_v2_r019_full/`** | **GRPO v2 20회차.** `compare_base_5to9.txt`, `vote_5to9.txt` | 5–9 | **한 번 풀기 65.27, 5번 다수결 67.00** | 2, 5 |
| `grpo_v2c_r029_full/`, `grpo_v2c_r039_full/` | GRPO v2를 30·40회차까지 이어 학습 | 5 | 65.67, 63.56 | 5 |
| `grpo_v3_r009_216/`, `grpo_v4_r009_216/`, `grpo_v5_r007_216/` | GRPO v3·v4·v5 | 5, 6 | 216 진단 | 2 |
| `grpo_v5_r007_full/` | GRPO v5 8회차 | 0 | 63.78 | 2 |
| `grpo_v6_r009_full/`, `grpo_v6_r019_full/`, `grpo_v6_r029_full/` | GRPO v6 (교사 증류) 10·20·30회차 | 0 | 63.78, 64.11, 65.11 | 2 |
| `grpo_v8_rft_full/` | RFT v8 (자기 정답 풀이 SFT) | 0 | 64.78 | 2 |
| `grpo_v11_5seed/` | SDFT v11 | 0–4 | 62.04 | 2 |
| `music_full/` | 악보 판독 SFT 1차 | 0–4 | 65.22 | 4 |
| `round2_full/` | 악보 판독 SFT 2차 | 0–4 | 65.13 | 4 |
| `round3_music/` | 악보 판독 SFT 3차 | 0–4 | Music 33.3 | 4 |
| `sr_sft_full/` | StructReward 준비 SFT, 논문 방식 | 0 | 52.33 | 6 |
| `sr_sft3_full/` | StructReward 준비 SFT, 자기 풀이 그대로 | 0 | 63.44 | 6 |
| `sr_rl3_r015_full/` … `sr_rl7_r024_full/` | StructReward 과정 보상 GRPO 1–5차 (`rl3` = 1차 … `rl7` = 5차) | 0 | 64.00, 61.89, 63.67, 62.89, 62.00 | 6 |
| `sr_rl8_r024_full/` | 원인 확인: 과정 보상 없이 정답 여부만 | 0 | 63.78 | 6 |
| `hard1_r024_full/`, `hard1_r046_full/` | 어려운 문항 GRPO 25회차, 47회차에 멈춘 모델 | 0 | 64.89, 64.11 | 6 |
