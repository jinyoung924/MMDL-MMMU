# GRPO v2c — v2 continued, registered before any v2c training (2026-11-18 00:37)

User, 11/18: SFT and the later GRPO runs gave no gain, v2 did, so "GRPO로 최종 버전 만들어서 학습은 어때?".
v2c is v2 itself trained further, with nothing changed. Every change made after v2 (harder pools, process
rewards, a teacher, leaving cut responses out of the loss) moved MMMU the other way or not at all.

## What v2 did (read from its MMMU responses before this run; seeds 5–8, seed 9 still running)
- v2 r019 65.56 against the base's ten-run mean 64.72 (+0.83). Cut responses per run 108 against 141; cut responses
  that repeat themselves 24 against 44. Questions finished by both: 70.8 % → 71.2 % (no change in solving).
  Of the +0.83, +0.46 comes from cut/finished changes. Where the base keeps re-checking until the token limit, v2
  commits to an answer; finished responses are as long as before (same-question ratio 1.00).
- More rounds, fewer cuts, on the 216 hard questions: base 36.9 % cut (ten runs, 34.3–38.9), v1 r009 35.2 %,
  v2 r009 33.3 % (32.4, 34.3), v2 r019 30.6 % (29.2, 31.9; 30.0 % in the four full runs).
- In training, v2's accuracy on new questions stayed flat (0.650 → 0.657 by five-round blocks); KL rose to 0.011.

Hypothesis: the same training for 20 more rounds lowers the cut share on MMMU further. Expected size: one cut
avoided is worth about 0.13 of a question, so 30 fewer cuts ≈ +0.4 points. A score gain over v2 will probably not be
distinguishable with five seeds; the run tests the dose-response and may give a slightly better final model.

## Settings (all as v2)
Pool `data/pool.jsonl` (ViRL39K single-image multiple choice), round r = pool[64r : 64r+64], so rounds 20–39 use
questions 1,280–2,559, none seen before. 4 samples + 4 more when all 4 are wrong, 8,192 tokens, reward = correct
(a cut response earns 0 and stays in the loss), LR 1e-4, KL β 0.04, clip 0.2, 4 groups per step, LoRA r16 on the
language-model linears, optimizer state carried over (`optim.pt`). `grpo/runs/v2` is copied to `grpo/runs/v2c`;
v2 is not touched. Only differences: vLLM GPU share 0.75 (0.85 in v2; other jobs share the GPU) and one more guard.

## Guards (after every round, `grpo.py guard`, round 0 of v2 is the reference)
2-round accuracy below 0.7 × round 0; more than 35 % of a round cut; KL above 0.1; and, new, 2-round mean response
length below 0.6 × round 0 (`--length-guard`; the risk of pushing "commit instead of re-checking" is the v4 collapse
into short wrong answers). On v2's own 20 rounds these stop 0 times (closest: accuracy 0.91 ×, length 0.90 ×, cut
12.9 %, KL 0.021). A guard stop ends the chain; the stopped adapter is then evaluated only as a diagnostic.

## Evaluation (MMMU val, evaluation only; frozen `run_eval.py`, native LoRA adapter as for v2)
`chain_v2c.sh`: rounds 20–29 → r029 on seed 5 → rounds 30–39 → r039 on seed 5. Stage 2 is skipped if r029 is below
63.06 (single-seed floor). Reported for each checkpoint: score, cut responses, cut responses that repeat, and the
four-way table (finished by both / cut by one / cut by both) against v2's five runs and the base's ten runs.

## Rules
1. "More rounds cut fewer responses" is supported only if the cut rate of a v2c checkpoint is below v2's with a
   bootstrap CI over questions excluding 0 (v2c seed 5 against the per-question mean of v2's five runs).
2. Candidate for the final model: the latest checkpoint that satisfies rule 1 and is not below 63.06 on seed 5.
   If there is none, v2 r019 stays the GRPO model. The checkpoint is not chosen by its score.
3. Seeds 6–9 of the candidate run only with the user's agreement. Then: "better than v2" only if the CI of the
   five-seed difference to v2 (per-question means) excludes 0; "a gain from fine-tuning" only if the CI of the
   five-seed mean against the per-question mean of the base's ten runs excludes 0. Otherwise: not distinguishable.
4. Accuracy on questions finished by both must not fall: if it is below v2's with a CI excluding 0, the checkpoint
   is not a candidate (committing early to wrong answers).
5. No seed is chosen by its score. No rule is changed after a result without the user's decision; changes are
   numbered amendments here.

Launch: `systemd-run --user --unit grpo-v2c` running `bash grpo/chain_v2c.sh` after unit `vote-v2` ends, RAM guard
`grpo-v2c-watch` (`grpo/ram_watch.sh`). About 40 min per round and 105 min per MMMU run: r029 result ≈ 10:00,
r039 result ≈ 19:00 on 11/18.

## Run log
- 2026-11-18 01:10, the chain started (round 20 rollout) after unit `vote-v2` ended.
- 2026-11-18 01:13, v2's fifth seed and the vote arrived (`vote/protocol.md`): five-seed single run 65.27 against the
  base's ten-run mean 64.72, +0.54 [−0.52, +1.63]; vote 67.00 against 67.33. v2 is not distinguishable from the base.
  Cut responses 141 → 109 per run (all five v2 runs below every base run); finished by both 70.8 % → 70.9 %; +0.44 of
  the +0.54 from questions cut by one model only. The figures in "What v2 did" above were the four-seed ones. The
  rules are unchanged; the expected size (about +0.4 for 30 fewer cuts) stands.
- 2026-11-18 06:50, **r029 (30 rounds in total), seed 5** (`runs/grpo_v2c_r029_full/seed5`; rounds 20–29 ran 01:10–05:04,
  about 23 min per round, no guard stop: accuracy 2-round mean 0.555–0.695 against the limit 0.462, cut ≤ 13.3 %,
  KL ≤ 0.023, length 0.97–1.41 × round 0). Score 65.67; cut responses 112, of which 25 repeat themselves.
  Rule 1: cut rate against the per-question mean of v2's five runs +0.33 points [−1.07, +1.78] (v2's runs: 106, 116,
  109, 102, 112) → **not below v2; "more rounds cut fewer responses" is not supported at r029, and r029 is not a
  candidate (rule 2).** Against the base's ten runs the cut rate is still lower, −3.18 [−4.61, −1.80].
  Score against v2's five-run mean +0.40 [−1.56, +2.42]; against the base's ten-run mean +0.94 [−0.97, +2.92]
  (one seed). Finished by both against v2: 70.9 % → 71.8 %, difference +0.87 [−1.07, +2.65] (rule 4 not triggered).
  Four-way table against v2 (five pairings): finished by both 754.6 per pairing, +0.80; cut only by v2 33.4, 38.3 →
  44.9 %, +0.24; cut only by v2c 36.4, 48.9 → 31.3 %, −0.71; cut by both 75.6, +0.07. On the 216 hard questions
  28.7 % cut (v2's runs 27.8–33.3). Training rollouts by ten-round blocks: accuracy 0.653, 0.668, 0.630; cut 9.5,
  7.5, 9.5 %; tokens 2,514, 2,351, 2,689 — no trend. Stage 2 (rounds 30–39) started 06:48 as registered (r029 is
  above 63.06); r039 result expected ≈ 12:30.
- 2026-11-18 12:04, **r039 (40 rounds in total), seed 5** (`runs/grpo_v2c_r039_full/seed5`; rounds 30–39 ran
  06:48–10:22, no guard stop: accuracy 2-round mean 0.529–0.723 against the limit 0.462, cut ≤ 10.2 %, KL ≤ 0.019,
  length 0.95–1.17 × round 0; the MMMU run 10:22–12:01). Score 63.56 (above the floor 63.06); cut responses 103, of
  which 30 repeat themselves.
  Rule 1: cut rate against the per-question mean of v2's five runs −0.67 points [−1.98, +0.64] → **the CI includes
  0; "more rounds cut fewer responses" is not supported at r039 either.** Against the base's ten runs −4.18
  [−5.64, −2.76]; against r029 −1.00 [−2.78, +0.78].
  Score against v2's five-run mean −1.71 [−3.87, +0.36]; against the base's ten-run mean −1.17 [−3.01, +0.92];
  against r029 −2.11 [−4.89, +0.78] (one seed each; none distinguishable). Finished by both against v2: 70.0 % →
  68.8 %, difference −1.21 [−3.26, +0.88] (rule 4 not triggered).
  Four-way table against v2 (five pairings): finished by both 762.6 per pairing, −1.02; cut only by v2 34.4, 37.8 →
  50.6 %, +0.49; cut only by v2c 28.4, 66.2 → 36.6 %, −0.93; cut by both 74.6, 29.2 → 26.3 %, −0.24. Against the
  base's ten runs: finished by both 737.4, 70.5 → 69.1 %, −1.08; cut only by the base 59.6, 40.1 → 54.0 %, +0.92;
  cut only by v2c 22.0, 65.0 → 38.6 %, −0.64; cut by both 81.0, 30.6 → 26.5 %, −0.37. On the 216 hard questions
  26.9 % cut (v2's runs 27.8–33.3, r029 28.7). Training rollouts, rounds 30–39: accuracy 0.633, cut 7.4 %, tokens
  2,521 (blocks of ten rounds from round 0: accuracy 0.653, 0.668, 0.630, 0.633; cut 9.5, 7.5, 9.5, 7.4 %) — no
  trend over 40 rounds.
  **Outcome by the rules: no v2c checkpoint satisfies rule 1, so there is no candidate; v2 r019 stays the GRPO model
  (rule 2). Seeds 6–9 are not run for v2c (rule 3 applies to a candidate only). The hypothesis (20 more rounds lower
  the cut share on MMMU further) is not supported: 109 (v2, five-run mean) → 112 (r029) → 103 (r039), both CIs
  include 0.** r039's score is one seed and is not evidence that longer training hurt. v2c ended 12:01.
