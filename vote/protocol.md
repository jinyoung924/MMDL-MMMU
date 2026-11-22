# Majority vote (self-consistency) on the frozen pipeline

Registered 2026-11-14 03:55, before the confirmation runs. Nothing below changes after results are seen without the
user's decision; any change is recorded as a numbered amendment.

User decision (2026-11-14, after the Music line was stopped): "그래. 진행해. 우선 점수 조금이라도 올리기를 목표로 계속
해보자" — use the majority vote as the improvement that is measured, and write up the training attempts.

## What it is
The base model answers each question k times with the frozen pipeline (same prompt, sampling recipe and token
budget, k different seeds) and the most frequent answer is scored. No weight changes. Cost: k times the inference.

## Rule (`python analyze.py vote RUN...`, functions `answer_key` and `voted`)
- A multiple-choice response votes for the letter the frozen pipeline scored, unless that letter was the parser's
  random guess (`fallback_guess`), which does not vote.
- An open response votes for the last number in its "Answer:" line, else for the text of that line. Without such a
  line (for example a response cut off at the token limit) it does not vote.
- The most frequent answer wins; a tie goes to the answer of the earliest run; if no response votes, the first
  run's stored result stands.

## What is already known (exploratory)
On the official seeds 0–4 (`results/seed*`): single run 65.16 ± 0.93, majority of 5 **67.89**, paired gain +2.73
[+1.42, +4.09]; majority of 3, mean over the 10 subsets, 66.63. These seeds were looked at while the rule was
written (a stricter variant in which only responses with an "Answer:" line vote gave 67.67), so they do not confirm
the rule.

## Confirmation
- Runs: the base model on five new seeds, `SEEDS="5 6 7 8 9" bash eval.sh Qwen/Qwen3-VL-4B-Instruct runs/base_vote`
  (frozen pipeline, batch-invariant mode, same machine as the official seeds).
- **Primary:** the majority of seeds 5–9 against the single-run mean of seeds 5–9, paired by question, bootstrap
  over questions. Confirmed if the 95 % CI lower bound of the gain is > 0.
- Also reported: the majority score against the official single-run mean 65.16; the majority of all ten runs;
  the mean over all 252 five-run subsets of the ten (the best estimate of what a vote of 5 gives); majority of 3.

## Limits
- This changes the inference procedure, not the model. A fine-tuned model must be compared with the base under the
  same procedure on both sides. Whether the course accepts it as the improvement is the user's to check.
- Cost is k times the frozen pipeline (about 75 minutes per run on this machine).

## Run log
- 2026-11-14 03:55: confirmation runs launched (unit `basevote`, RAM guard `basevote-watch`, log
  `runs/base_vote/run.out`).
- 2026-11-14 10:17: the five runs finished without errors (seeds 5–9: 64.11, 63.67, 63.33, 63.78, 66.56).
  - **Primary: confirmed.** Single run 64.29 ± 1.30, majority of seeds 5–9 **67.33**, paired gain **+3.04
    [+1.76, +4.36]** (`runs/base_vote/vote_5to9.txt`). Majority of 3 over the 10 subsets: 65.90.
  - Against the official single-run mean 65.16: +2.17 (different seeds, not paired).
  - All ten runs (`runs/base_vote/vote_all10.txt`): single run 64.72 ± 1.16, majority of 10 67.56, paired gain
    +2.83 [+1.50, +4.12]. Majority of 5 over the 252 subsets: mean **66.94** (SD 0.68, min 64.89, max 68.78);
    each subset against its own single-run mean: +2.21 on average (min +0.84, max +3.89). Majority of 3 over the
    120 subsets: 66.20.
  - The new seeds' single-run mean is 0.87 below the official one; this is inside the seed spread (SD about 1.2),
    and the base re-run of seed 0 on Music (`runs/base_music_check`) reproduces the official responses 30/30, so
    the environment has not drifted.
  - Order of the runs (tie rule): reversing it gives 67.44 for seeds 0–4 and 67.00 for seeds 5–9.
  - Where the gain of seeds 5–9 sits: questions solved in 3 or 4 of the 5 runs become correct (158 of 159);
    questions solved in 1 of 5 become wrong (1 of 83 correct); 2 of 5: 23 of 63.
- 2026-11-14 10:20, tooling note: the all-ten step of the unit stopped at the config guard of `analyze.py`
  (`check_comparable`): the official runs were recorded before `run_eval.py` had its LoRA options, so their
  `scores.json` lacks the three keys that the new runs record at their off values. The guard now reads missing
  LoRA keys as off (it still refuses a different model or subject list); the all-ten numbers come from the same
  command, run by hand. No file under `results/` was written.
- 2026-11-14 11:10, exploratory (no new runs): the same vote on the three fine-tuned models that have five full
  seeds (seeds 0–4), against the base vote 67.89, paired by question: reading SFT round 2 68.00 (+0.11
  [−2.00, +2.22]), round 1 66.22 (−1.67 [−3.89, +0.56]), SDFT v11 65.22 (−2.67 [−5.44, +0.11]). None beats the
  base under the vote. Noise floor: two votes of 5 from the same base model (126 disjoint splits of the ten
  runs) differ by 0.94 on average, 2.33 at the 95th percentile, with about 98 questions voted differently;
  base vote of seeds 0–4 against seeds 5–9: −0.56 [−2.78, +1.67].
- 2026-11-14 11:15, reading of the course handout (`assignment_guidance.md` §0): a comparison is meaningless if
  the scoring or generation procedure differs between the two runs. The vote is therefore not a before/after
  improvement over the single-run baseline 65.16; it is compared only vote against vote. Whether a voted score
  is accepted as a separate result is for the instructor to say.
- 2026-11-17 18:06, **registered before the runs: the vote on GRPO v2 (round 19)**. User: the instructor accepts a voted result if
  the evaluation data is not touched and the reason for voting is sound; "가장 높았던 GRPO v2를 다수결로 해보는 건
  어때?". v2 has one full run (seed 5, native LoRA adapter `grpo/runs/v2/ckpt/r019`): 65.33 against the base's 64.11
  on the same seed (+1.22 [−1.44, +3.78]); cut responses 106 against 141 (base seeds 5–9: 133–151); put into the base
  vote of seeds 5–9 in place of base seed 5: 67.33 → 68.33 (+1.00 [−0.56, +2.44]). It was chosen because its single
  run was the highest of the single-seed evaluations, so seed 5 carries a selection effect.
  Runs: seeds 6–9 with the settings of its seed-5 run (unit `vote-v2`, GPU share 0.75, `runs/grpo_v2_r019_full/`).
  Reported: (1) majority of 5 on seeds 5–9 against the base's majority of 5 on the same seeds (67.33), paired by
  question, bootstrap CI; (2) single-run mean of the five seeds against the base's, paired by seed and question
  (`analyze.py compare runs/base_vote/seed* vs runs/grpo_v2_r019_full/seed*`); (3) both again on the four new
  seeds 6–9 alone (majority of 4), free of the selection effect; (4) cut responses per seed.
  Rule: "better than the base under the vote" only if the CI of (1) excludes 0 **and** the gain is above 2.33 (95th
  percentile of the difference between two votes of 5 from the same base model, entry of 11/14 11:10); "a gain from
  fine-tuning" only if the CI of (2) excludes 0 on seeds 5–9 and the sign holds on seeds 6–9. Otherwise: not
  distinguishable from the base. MMMU val is used for evaluation only, as before; no gold label enters the vote.
- 2026-11-17 22:58, added while seeds 8 and 9 were still to finish (seen so far: seed 6 64.44, seed 7 67.22; cut 116,
  109). The base's seeds 5–9 average 64.29, below its seeds 0–4 (65.16) and its ten-run mean (64.72), and the same
  seed number does not pair the sampling of two different models. So (2) is also reported against the per-question
  mean of all ten base runs (`analyze.py compare results/seed* runs/base_vote/seed* vs runs/grpo_v2_r019_full/seed*
  --base-mean 1`, read-only on `results/`). The rule of 18:06 is unchanged; if (2) holds against seeds 5–9 but not
  against the ten runs, the result is written with that limitation. No seed is chosen by its score: every reported
  number is over all five seeds.
- 2026-11-18 01:13, **result of the vote on GRPO v2 (round 19), seeds 5–9** (`runs/grpo_v2_r019_full/`; unit `vote-v2`
  ended 01:09; `analyze.py compare` refused the adapter runs on its config check, so (2) and (3) were computed
  with the same per-question bootstrap by hand, frozen tool untouched).
  (1) Majority of 5: v2 67.00 against the base's 67.33 on the same seeds, −0.33 [−2.56, +1.78].
  (2) Single run, five seeds: v2 65.27 ± 1.21 (65.33, 64.44, 67.22, 65.22, 64.11) against the base's 64.29 (64.11,
  63.67, 63.33, 63.78, 66.56), +0.98 [−0.22, +2.22]; against the per-question mean of the base's ten runs (64.72)
  +0.54 [−0.52, +1.63]; against the official seeds 0–4 (65.16) +0.11 [−1.13, +1.38].
  (3) New seeds 6–9 alone: majority of 4 66.78 against 65.89, +0.89 [−1.44, +3.22]; single run 65.25 against 64.34,
  +0.92 [−0.36, +2.25].
  (4) Cut responses per seed: v2 106, 116, 109, 102, 112 (mean 109); base 141, 145, 147, 151, 133 (mean 143).
  **Reading by the rule of 11/17 18:06: neither statement holds. v2 is not distinguishable from the base, under the
  vote or in single runs.** v2 is above the base on four of the five seed numbers and below on seed 9.
  What did change (v2's five runs against each of the base's ten, 50 pairings): cut responses 141 → 109 per run, cut
  responses that repeat themselves 44 → 24; questions finished by both 70.8 % → 70.9 %; of the +0.54, +0.44 comes
  from questions cut by one model and finished by the other. v2 answers more consistently: questions right in
  5 of 5 runs 424 → 446, right in 3–4 of 5 159 → 134, so the vote adds +1.73 to v2 against +3.04 to the base and the
  two voted scores meet. The single-run gain of v2 and the gain of the vote overlap.
- 2026-11-18 01:13, exploratory, computed from the saved runs after the result above (no new run, nothing registered):
  a vote in which cut responses do not vote unless all are cut gives 67.78 / 67.44 / 68.22 on base seeds 0–4 / 5–9 /
  all ten (plain vote 67.89 / 67.33 / 67.56) and 67.51 on average over the 252 votes of 5 (plain 66.94); v2 seeds 5–9
  67.56 (plain 67.00). 84 % of cut responses carry a letter picked from the middle of the reasoning; those are right
  34.8 % of the time (finished responses 71 %). Replacing a cut response by the next run's response (one retry)
  raises the base's single run 64.72 → 65.52, two retries 65.88 (v2 65.27 → 66.04 → 66.31). Both rules use no gold
  label, but they were designed on these runs, so a claim needs a rule registered first and fresh seeds.
- 2026-11-18 01:17, **registered, not run yet (runs wait for the user's decision): retrying cut responses.**
  User: "좀 더 추가해볼 만한 것들이 뭐 없을까?". Rule R(k): a response that ended at the token limit is discarded and
  the question is asked again with the next seed, at most k times; if every try is cut, the last one stands. No gold
  label is used; whether a response was cut is known from the generation itself.
  Seen on the saved runs (retries taken from the next run in cyclic order, paired gain by question, bootstrap CI):
  base seeds 0–4 k=1 +0.64 [+0.20, +1.11], k=2 +1.00 [+0.40, +1.56]; base seeds 5–9 k=1 +0.98 [+0.56, +1.38], k=2
  +1.36 [+0.80, +1.96]; all ten k=1 +0.80 (64.72 → 65.52), k=2 +1.16 (65.88); v2 seeds 5–9 k=1 +0.78, k=2 +1.04
  [+0.51, +1.60] (65.27 → 66.31). Extra text generated: about 43 % of a run for k=1, 77 % for k=2.
  Fresh evaluation: base seeds 10–14 (never run), frozen pipeline, retries from the next seed's run in cyclic order.
  Reported: single-run mean, R(1), R(2), paired gains with CI, extra text; and the vote in which cut responses do not
  vote against the plain vote. Rule: "retrying cut responses raises the score" only if the CI of the R(2) gain on
  seeds 10–14 excludes 0. The vote without cut responses is exploratory only: its difference to the plain vote is
  +0.57 on average over the 252 votes of 5 (positive in 90 %), but the CI of one five-seed set excludes 0 in only 9
  of 40 subsets, so five seeds cannot confirm it. Like the vote, R(k) changes the evaluation procedure: it is
  compared only with the same rule on both sides and is not a before/after fine-tuning improvement.
- 2026-11-18 12:09, **the retry confirmation is launched with the user's agreement** ("잘리면 다시 풀기 까지만
  해볼까?"). Rule R(k) of 01:17 unchanged. Base on seeds 10–14, frozen `run_eval.py`, vLLM GPU share 0.75 (not a
  response setting, `analyze.settings`), outputs `runs/base_retry/seed10..14` (a new directory, so that
  `runs/base_vote/seed*` keeps meaning seeds 5–9); unit `base-retry`, RAM guard `base-retry-watch`, log
  `runs/base_retry/run.out`. About 100 min per run, end ≈ 20:30–21:00.
  The user asked whether a cut question is solved again from the start or continued. As registered: from the start,
  with the next seed; the cut response is discarded. A retry is the same generation as any first try (same prompt,
  same 8,192-token limit), so no generation setting changes; continuing a cut response would be a longer token limit
  under another name and is not tested. At most k = 2 retries per question, so a question that always repeats itself
  costs three tries and then stops. Descriptive, on the ten saved base runs (retry = the next run): 140.6 cut
  responses per run, 31.3 % of them repeat themselves; the retry finishes in 27.5 % of the cases; accuracy of the cut
  first tries 34.6 %, of their retries 39.8 % (55.0 % for the retries that finish). 62 % of all cut responses come
  from the 93 questions cut in at least 8 of 10 runs (50 questions are cut in all ten).
- 2026-11-18 12:15, **registered before the run, exploratory, one seed: a longer token limit on the cut questions.**
  User: "토큰 한도는 지금보다 늘리되 …" and, before, whether a cut question is continued or solved again. What the
  saved base runs say (ten runs, descriptive): length marks the question, not the try. Questions by the median
  length of their finished responses: ≤ 2k characters 337 questions, 81.8 % right, 0.7 % of tries cut; 2–5k 255,
  64.3 %, 3.3 %; 5–10k 101, 63.9 %, 16.4 %; 10–20k 133, 52.4 %, 35.7 %; > 20k 24, 36.6 %, 65.8 %; 50 questions
  never finish. Within a question, the longer half of its finished responses against the shorter half: −1.28 points
  [−2.82, +0.19] (790 questions; −4.01 [−8.80, +0.75] on the 252 questions that are sometimes right). Only 18
  questions have both a finished response ≤ 3k and one > 20k characters (58.5 % and 58.1 % right). Of the tries
  that reach 20k characters 14.6 % finish before the limit; those finishing at 20–30k are right 43.6 %; cut
  responses are scored right 34.6 % (repeating 34.5 %, not repeating 34.7 %; 44.0 and 96.6 per run).
  Run: base, seed 5, only the 141 questions cut in `runs/base_vote/seed5` (`runs/limit_test/ids_seed5_cut.txt`; 42
  repeat themselves, 51 scored right; their seed-6 retries: 37 finish, 53 right), frozen `run_eval.py` with
  `--max-new-tokens 16384 --max-model-len 32768`, output `runs/limit_test/seed5_16k`; unit `limit-test` (starts when
  `base-retry` ends), RAM guard `limit-test-watch`. Seeds 10–14 are not used, so they stay unseen for this rule.
  Reported: how many of the 141 finish, how many are right (against 51 as cut and 53 after one retry), extra text
  generated, and whether the first 8,192 tokens repeat the saved response. Nothing is claimed from one seed. A longer
  limit is a generation setting of the frozen pipeline, so like the vote it could only be compared with the base
  under the same limit; a confirmation (seeds 10–14) needs the user's agreement.
- 2026-11-18 20:18, **result of the retry confirmation (base seeds 10–14, `runs/base_retry/seed10..14`; runs
  12:10–20:16, about 93 min each, no errors).** Single run 65.13 ± 0.44 (65.89, 65.11, 64.89, 64.78, 65.00); cut
  responses 138, 145, 138, 139, 123. Retries from the next seed's run in cyclic order, gain paired by question,
  bootstrap over questions:
  - R(1): 66.09, gain +0.96 [+0.58, +1.36]; extra text 42 % of a run; 100.8 responses per run still cut.
  - **R(2): 66.58, gain +1.44 [+0.89, +2.07]**; extra text 75 % of a run; 84.2 per run still cut.
  - **Rule of 01:17: the CI of the R(2) gain on seeds 10–14 excludes 0 → "retrying cut responses raises the score"
    is supported.** Same size as on the runs the rule was found on (seeds 0–4 +1.00, seeds 5–9 +1.36).
  - Plain vote of seeds 10–14: 66.67, gain over the single run +1.53 [+0.33, +2.78] — smaller than on seeds 0–4
    (67.89, +2.73) and 5–9 (67.33, +3.04); the difference between two votes of 5 is within the known spread (0.94
    on average, 2.33 at the 95th percentile). Over all 3,003 votes of 5 from the fifteen base runs: 66.92 (sd 0.68,
    64.44–69.44), i.e. +2.06 over the fifteen-run single mean 64.86 ± 0.98. Vote of all fifteen 68.11.
  - Exploratory, as registered (five seeds cannot confirm it): the vote in which cut responses do not vote gives
    68.11 on seeds 10–14, +1.44 [+0.56, +2.44] against the plain vote (seeds 0–4 −0.11, seeds 5–9 +0.11). Over the
    3,003 votes of 5: 67.55 against 66.92, +0.63 (sd 0.42, positive in 91 %); vote of fifteen 68.89 against 68.11.
    The +1.44 of this set is the high end of that spread, not the expected size.
  As registered, R(k) is an evaluation-procedure change: it is compared with the same rule on both sides and is not
  a before/after fine-tuning improvement. The longer-limit check (entry of 12:15) started 20:17.
- 2026-11-19 00:55, **result of the longer-limit check (entry of 11/18 12:15; base seed 5, the 141 questions cut
  at 8,192 tokens, limit 16,384; `runs/limit_test/seed5_16k`; run 20:17–00:50, 273 min — a whole 900-question run
  at 8,192 tokens takes about 93 min).** One seed, exploratory, nothing is claimed.
  - Finished: 37 of 141 (26 %); 104 are cut again at 16,384 tokens (54 of them repeat themselves; 42 did at 8,192).
    One retry at the old limit (seed 6) also finishes 37 (11 questions finish in both, 26 only in one).
  - Right: 51, the same number as the cut responses at 8,192 (51; 19 questions right → wrong, 19 wrong → right);
    one retry at the old limit: 53. Seed 5's score would not move (64.11, ±0 questions).
  - The first 8,192 tokens do not always repeat the saved response: 56 of 141 responses begin with the whole saved
    response (30 of these 56 are repeating ones), 85 leave it earlier (median: after 70 % of its characters). Same
    seed and settings; my reading (not tested) is that the batch is composed differently when only 141 questions
    are sent. So the 37 finished responses are two things: 10 finish within 8,192 tokens (a re-roll, not the
    limit; right 7, as cut 4) and 27 need more (8,662–16,232 tokens; right 12, as cut 15).
  - The 56 exact continuations, the clean "same response, more tokens" case: 6 finish (12,142–16,232 tokens),
    right 18 before and 18 after. Of the 42 responses that repeated themselves at 8,192 tokens, 2 finish.
  - Text: 1.16 M → 2.09 M tokens on these questions (1.81 ×); the extra characters are 43 % of the whole seed-5
    run (the seed-6 retry of the same questions: 49 %). Wall-clock is 3 × a whole run because of the long sequences.
  Reading: doubling the limit finishes about a quarter of the cut questions, the same share as a retry at the old
  limit, and the responses that finish only thanks to the extra tokens are not right more often than their cut
  versions were scored (12 against 15 of 27). Nothing here supports a confirmation on seeds 10–14; it is not run
  unless the user asks for it. The registered inference rules stay R(k) and the vote at 8,192 tokens.
- 2026-11-22, tooling and one descriptive number (no new run). `python analyze.py retry RUN...` now computes R(k)
  (functions `retried` and `retry`). It reproduces every point value of the entries of 11/18 01:17 and 20:18: seeds
  10–14 65.13 → R(1) 66.09 → R(2) 66.58, extra text 42 % / 75 %, still cut 100.8 / 84.2 per run; seeds 0–4 +0.64 /
  +1.00; seeds 5–9 +0.98 / +1.36; v2 seeds 5–9 +0.78 / +1.04. Its bootstrap draws differ from the hand computation,
  so the CIs differ in the second decimal (R(2) on seeds 10–14: [+0.91, +2.02] against [+0.89, +2.07]); the reading
  is unchanged and the documents keep the numbers of 11/18.
  Descriptive, for the summary table of the README: the vote of GRPO v2 on seeds 5–9 (67.00) against the base's
  single-run mean on the same seeds (64.29), paired by question: +2.71 [+0.82, +4.47]; against the base's ten-run
  mean (64.72): +2.28 [+0.53, +3.98]. This is the gain of the vote, not of v2: the base's own vote on these seeds is
  67.33 (entry of 11/18 01:13, −0.33 [−2.56, +1.78]).
