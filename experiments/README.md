# experiments: 1차 과제와 학습 전 분석의 실험

최종 method(GRPO v2, 5번 vote)에 이르기 전에 평가 설정을 정하고 실패 원인을 진단한 실험입니다(9월).
최종 보고서의 수치는 여기가 아니라 [results/](../results/README.md)에 있습니다.

| 폴더 | 내용 | 관련 문서 |
|---|---|---|
| [ablation/](ablation/) | 프롬프트, 생성 예산(512–16,384 token), 이미지 해상도, 결정성 실험. 실행마다 응답 전문 포함 | 1차 과제 보고서 [reports/mmmu_baseline.md](../reports/mmmu_baseline.md) §2–§3 |
| [failure_diagnosis/](failure_diagnosis/README.md) | baseline 실패 사례집: 유형별 무작위 사례 25건(이미지·문제·응답 전문)과 48문항 태깅 결과 | 판정 절차 [reports/failure_tagging_protocol.md](../reports/failure_tagging_protocol.md) |
| [pilot_forgetting/](pilot_forgetting/README.md) | 망각 파일럿: 병리 이미지(PathVQA)로 LoRA-SFT를 하면 MMMU 점수가 떨어지는지. 학습 코드 `train_sft.py` | 사전 등록과 결과는 폴더의 README |
| [encoder_probe/](encoder_probe/results.md) | vision encoder 선형 탐침: 악보 기호와 조직 이미지의 정보가 encoder 출력에 남아 있는지, 모델에 직접 물었을 때와 비교. 코드 `probe.py` | |

코드는 레포 루트에서 실행합니다(예: `python experiments/encoder_probe/probe.py fit`). 학습 가중치와 탐침 입력 데이터는
레포에 없고, 각 스크립트로 다시 만듭니다.
