#!/usr/bin/env python
"""Post-processing over N seeds of the frozen pipeline (run_eval.py). Stdlib only, except `export`.

python analyze.py aggregate results/seed*                   # -> results/table.md + results/scores.json (mean ± sd)
python analyze.py failures  results/seed* [--tags T.jsonl]  # stability classes, truncation/loop breakdown, axes table
python analyze.py compare   results/seed* vs tuned/seed0 tuned/seed1 --target "Subj1,Subj2"   # paired Δ + forgetting
python analyze.py compare   results/seed* vs dev/seed0 --base-mean 1        # single-seed dev run vs the 5-seed base mean
python analyze.py export    results/seed* --out DIR --sample 48            # first 48 of a seeded shuffle -> DIR/untagged/<id>/
python analyze.py export    results/seed* --out DIR --tags T.jsonl --per-type 5   # first 5 per tag, same order -> DIR/<type>/<id>/
python analyze.py vote      results/seed*                   # self-consistency: one answer per question by majority (vote/protocol.md)
python analyze.py vote      results/seed* runs/base_vote/seed* --k 5   # mean over all 5-run subsets of the given runs
python analyze.py retry     runs/base_retry/seed*           # a response cut at the token limit is solved again (vote/protocol.md)
(`export` needs `datasets`; tags follow reports/failure_tagging_protocol.md, one JSON object per line)
"""
import ast, json, math, random, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path

TAGS = {"P": ("P_perception", "지각 (Perception)"), "K": ("K_knowledge", "지식 (Knowledge)"),
        "R": ("R_reasoning", "추론 (Reasoning)"), "T": ("T_textual", "텍스트 이해 (Textual understanding)"),
        "PK": ("PK_perception_or_knowledge", "지각/지식 구분 불가"), "G": ("G_generation", "생성 실패 (Generation)"),
        "S": ("S_scoring", "채점 오류 (Scoring) — 모델 실패 아님"), "D": ("D_item_defect", "문항 결함 (Item defect)"),
        "X": ("X_rejection", "거부/포기 (Rejection)")}


def load(d):
    return {p["id"]: p for p in map(json.loads, open(Path(d) / "predictions.jsonl"))}


def looped(p):
    """Tail repeats a 100-char chunk >=3 times -> degenerate loop; more budget won't help."""
    t = p["response"][-3000:]
    c = t[-200:-100]
    return bool(c) and t.count(c) >= 3


def sd(xs):
    return st.stdev(xs) if len(xs) > 1 else 0.0


def settings(d):
    """Eval settings of a run, for the comparability checks. Runs recorded before run_eval.py had the LoRA options ran
    without LoRA, the same as the options at their off values. gpu_mem_util is left out: it is the GPU share, and in
    batch-invariant mode it does not change the responses (base seed 0 on Music at 0.75 reproduces the official
    responses 30/30, structreward/runs/check_mem.txt)."""
    c = {"enable_lora": False, "lora_adapter": "", "max_lora_rank": 16, **json.load(open(Path(d) / "scores.json"))["config"]}
    c.pop("gpu_mem_util", None)
    return c


def check_comparable(dirs):
    """Seeds are only averaged if every other config key is identical — otherwise the mean is meaningless."""
    cfgs = [settings(d) for d in dirs]
    diff = {k for c in cfgs for k in set(c) | set(cfgs[0]) if k not in ("seed", "out") and c.get(k) != cfgs[0].get(k)}
    if diff:
        sys.exit(f"refusing to aggregate: runs differ in {sorted(diff)}")
    return json.load(open(Path(dirs[0]) / "scores.json"))["config"]


def aggregate(dirs):
    cfg = check_comparable(dirs)
    runs = [load(d) for d in dirs]
    subjects = list(dict.fromkeys(p["subject"] for p in runs[0].values()))
    acc = {s: [100 * st.mean(p["correct"] for p in R.values() if p["subject"] == s) for R in runs] for s in subjects}
    overall = [st.mean(acc[s][i] for s in subjects) for i in range(len(runs))]
    k = Counter(sum(R[i]["correct"] for R in runs) for i in runs[0])
    per_seed = [json.load(open(Path(d) / "scores.json")) for d in dirs]
    scores = {
        "n_seeds": len(runs), "seeds": [s["config"]["seed"] for s in per_seed],
        "overall_mean": st.mean(overall), "overall_sd": sd(overall), "overall_per_seed": overall,
        "per_subject": {s: {"mean": st.mean(v), "sd": sd(v), "per_seed": v} for s, v in acc.items()},
        "questions_by_times_correct": {str(n): k[n] for n in range(len(runs) + 1)},
        "truncated_per_seed": [s["truncated"] for s in per_seed],
        "fallback_guess_per_seed": [s["fallback_guess"] for s in per_seed],
        "config": {**cfg, "seed": "see seeds", "out": str(Path(dirs[0]).parent)},
    }
    out = Path(dirs[0]).parent
    (out / "scores.json").write_text(json.dumps(scores, indent=2))
    n = len(runs)
    lines = [f"| No. | Subject | Data Num | Acc (mean of {n} seeds) | sd |", "|---|---|---|---|---|"]
    for i, s in enumerate(subjects, 1):
        lines.append(f"| {i} | {s} | 30 | {st.mean(acc[s]):.1f} | {sd(acc[s]):.1f} |")
    lines.append(f"| | **Overall (macro avg)** | **{len(runs[0])}** | **{st.mean(overall):.2f}** | {sd(overall):.2f} |")
    (out / "table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nper-seed overall: {', '.join(f'{x:.2f}' for x in overall)}")
    print(f"questions by times correct (0..{n}): {[k[i] for i in range(n + 1)]}")


def failures(dirs, tags=None):
    runs = [load(d) for d in dirs]
    n, ids = len(runs), list(runs[0])
    c = {i: st.mean(R[i]["correct"] for R in runs) for i in ids}
    stable_wrong = [i for i in ids if c[i] == 0]
    print(f"== {n} runs: stable-wrong {len(stable_wrong)}, unstable {sum(0 < c[i] < 1 for i in ids)}, "
          f"stable-correct {sum(c[i] == 1 for i in ids)}")

    wrong = [R[i] for R in runs for i in ids if not R[i]["correct"]]
    tw = [p for p in wrong if p["truncated"]]
    print(f"== wrong responses over all runs: {len(wrong)} (per run {len(wrong) / n:.0f})")
    print(f"   truncated {len(tw)}: loop {sum(map(looped, tw))}, parser random-guess {sum(p['fallback_guess'] for p in tw)}")
    print(f"   completed {len(wrong) - len(tw)}")

    overall = 100 * st.mean(c.values())
    axes = {"subject": lambda p: [p["subject"]], "img_type": lambda p: p.get("img_type", []),
            "difficulty": lambda p: [p.get("topic_difficulty")]}
    for name, key in axes.items():
        groups = defaultdict(list)
        for i in ids:
            for g in key(runs[0][i]):
                groups[g].append(i)
        print(f"\n== by {name}  (overall {overall:.1f}; * = 95% CI excludes overall; question-level CI)")
        rows = []
        for g, qs in groups.items():
            if len(qs) < 15:
                continue
            v = [c[i] for i in qs]
            m, half = 100 * st.mean(v), 196 * sd(v) / math.sqrt(len(v))
            t = Counter(tags[i]["tag"] for i in qs if tags and i in tags)
            rows.append((m, g, len(qs), half, sum(c[i] == 0 for i in qs), t))
        for m, g, k, half, sw, t in sorted(rows):
            flag = "*" if abs(m - overall) > half else " "
            tagstr = " ".join(f"{a}{b}" for a, b in t.most_common()) if t else ""
            print(f" {flag} {str(g):38s} n={k:3d} acc {m:5.1f} ± {half:4.1f}  stable-wrong {sw:3d}  {tagstr}")
    if tags:
        t = Counter(tags[i]["tag"] for i in stable_wrong if i in tags)
        print(f"\n== tags over stable-wrong ({sum(t.values())}/{len(stable_wrong)} tagged): {dict(t.most_common())}")


def compare(base_dirs, tuned_dirs, target_subjects=(), reps=2000, base_mean=False):
    """Base vs fine-tuned, paired by seed and question. Primary: Δacc on all non-target questions (no selection).
    Descriptive: of what the base model reliably solved, what the tuned model no longer solves, split into
    format vs content losses. "Reliably solved" is picked ONLY from base runs whose seed is not in the paired
    comparison — selecting and measuring on the same runs makes an unchanged model look ~10 pts worse
    (regression to the mean; measured with a base-vs-base null test).
    base_mean: Δacc of the unselected groups is taken against the per-question mean of ALL base seeds (single-seed
    dev runs: a fine-tuned model's trajectories diverge anyway, so one base draw only adds noise and its luck —
    base seed 0 sits 0.6 below the 5-seed mean). The stable-correct group still uses the paired seeds only."""
    cfg = lambda d: json.load(open(Path(d) / "scores.json"))["config"]
    skip = {"seed", "out", "model", "model_revision", "ids_file"}
    b0 = settings(base_dirs[0])
    for d in tuned_dirs:
        diff = {k for k in set(settings(d)) | set(b0) if k not in skip and settings(d).get(k) != b0.get(k)}
        if diff:
            sys.exit(f"refusing to compare: eval settings differ in {sorted(diff)}")
    base = {cfg(d)["seed"]: load(d) for d in base_dirs}
    tuned = {cfg(d)["seed"]: load(d) for d in tuned_dirs}
    seeds = sorted(set(base) & set(tuned))
    if not seeds:
        sys.exit("no seed in common between base and tuned runs")
    ids = sorted(set.intersection(*(set(R) for R in [*base.values(), *tuned.values()])))
    mean = lambda runs, i, ss=seeds: st.mean(runs[s][i]["correct"] for s in ss)
    paired = {i: mean(tuned, i) - mean(base, i) for i in ids}
    delta = {i: mean(tuned, i) - mean(base, i, sorted(base)) for i in ids} if base_mean else paired
    rng = random.Random(0)

    def ci(qs, d):
        if not qs:
            return float("nan"), float("nan"), float("nan")
        boots = sorted(st.mean(d[rng.choice(qs)] for _ in qs) for _ in range(reps))
        return 100 * st.mean(d[i] for i in qs), 100 * boots[int(0.025 * reps)], 100 * boots[int(0.975 * reps)]

    held = [s for s in base if s not in seeds]  # selection runs, disjoint from the measured ones
    print(f"== paired on seeds {seeds}, {len(ids)} questions; 'base stable-correct' selected on held-out base seeds {held}")
    if base_mean:
        print(f"   Δacc vs per-question mean of base seeds {sorted(base)} (stable-correct group: paired seeds only)")
    groups = {"all": ids, "target subjects": [i for i in ids if base[seeds[0]][i]["subject"] in target_subjects],
              "non-target subjects": [i for i in ids if base[seeds[0]][i]["subject"] not in target_subjects]}
    strong = [i for i in groups["non-target subjects"] if held and all(base[s][i]["correct"] for s in held)]
    groups["non-target, base stable-correct"] = strong
    for name, qs in groups.items():
        m, lo, hi = ci(qs, paired if qs is strong else delta)  # never average the selection seeds into the strong group
        print(f"   Δacc {name:32s} n={len(qs):3d}  {m:+6.2f} pts  95% CI [{lo:+.2f}, {hi:+.2f}]")
    lost = lambda runs: [i for i in strong if not any(runs[s][i]["correct"] for s in seeds)]
    fmt = [i for i in lost(tuned) if all(tuned[s][i]["truncated"] or not tuned[s][i]["answer_tag_found"] for s in seeds)]
    print(f"== non-target stable-correct ({len(strong)}): wrong in every paired seed — base {len(lost(base))} (noise floor), "
          f"tuned {len(lost(tuned))} (format: truncated/no Answer tag {len(fmt)}, content: completed but wrong "
          f"{len(lost(tuned)) - len(fmt)})")
    for name, runs in (("base", base), ("tuned", tuned)):
        P = [runs[s][i] for s in seeds for i in ids]
        print(f"   {name:5s} truncated {100 * st.mean(p['truncated'] for p in P):5.1f}%  "
              f"Answer tag {100 * st.mean(p['answer_tag_found'] for p in P):5.1f}%  "
              f"mean response {st.mean(len(p['response']) for p in P):7.0f} chars")


def answer_key(p):
    """What one response votes for. Multiple choice: the letter the frozen pipeline scored, unless that letter was the
    parser's random guess (nothing found in the text). Open: the last number of the "Answer:" line, else its text.
    None = no vote (random guess, or an open response without an "Answer:" line, e.g. cut off)."""
    if p["question_type"] == "multiple-choice":
        return None if p["fallback_guess"] else p["parsed"]
    if not p["answer_tag_found"]:
        return None
    tag = re.findall(r"Answer:\s*(.+)", p["response"], re.I)[-1].strip().rstrip(".").lower()
    nums = re.findall(r"-?\d[\d,]*\.?\d*(?:e[-+]?\d+)?", tag)
    try:
        return round(float(nums[-1].replace(",", "")), 6) if nums else tag
    except ValueError:
        return tag


def voted(preds):
    """One question, several runs -> is the majority answer correct? Most frequent answer among the responses that
    vote; ties go to the answer of the earliest run; if no response votes, the first run's stored result stands."""
    keys = [answer_key(p) for p in preds]
    counts = Counter(k for k in keys if k is not None)
    if not counts:
        return preds[0]["correct"]
    top = max(counts.values())
    win = next(k for k in keys if k is not None and counts[k] == top)
    return next(p["correct"] for p, k in zip(preds, keys) if k == win)


def vote(dirs, k=0, reps=2000):
    """Self-consistency over runs of the frozen pipeline (same config, different seeds). Prints the single-run mean,
    the accuracy of the majority answer over all runs, and the paired gain with a bootstrap CI over questions.
    k: also the mean accuracy over every k-run subset (what a vote of k samples gives on average)."""
    from itertools import combinations
    check_comparable(dirs)
    runs = [load(d) for d in dirs]
    ids = sorted(runs[0])
    single = {i: st.mean(R[i]["correct"] for R in runs) for i in ids}
    maj = {i: voted([R[i] for R in runs]) for i in ids}
    d = [maj[i] - single[i] for i in ids]
    rng = random.Random(0)
    boots = sorted(st.mean(rng.choice(d) for _ in d) for _ in range(reps))
    per_run = [100 * st.mean(R[i]["correct"] for i in ids) for R in runs]
    print(f"== {len(runs)} runs, {len(ids)} questions")
    print(f"   single run: {st.mean(per_run):.2f} ± {sd(per_run):.2f}  ({', '.join(f'{x:.2f}' for x in per_run)})")
    print(f"   majority of {len(runs)}: {100 * st.mean(maj.values()):.2f}   gain {100 * st.mean(d):+.2f} pts  "
          f"95% CI [{100 * boots[int(0.025 * reps)]:+.2f}, {100 * boots[int(0.975 * reps) - 1]:+.2f}]")
    novote = sum(all(answer_key(R[i]) is None for R in runs) for i in ids)
    print(f"   questions where no response votes: {novote}")
    if k and k < len(runs):
        accs = [100 * st.mean(voted([runs[j][i] for j in c]) for i in ids) for c in combinations(range(len(runs)), k)]
        print(f"   majority of {k}, mean over {len(accs)} subsets: {st.mean(accs):.2f}  (min {min(accs):.2f}, max {max(accs):.2f})")
    subj = defaultdict(list)
    for i in ids:
        subj[runs[0][i]["subject"]].append(i)
    rows = sorted(((100 * st.mean(maj[i] for i in q) - 100 * st.mean(single[i] for i in q), s2) for s2, q in subj.items()))
    print("   largest subject changes: " + ", ".join(f"{s2} {x:+.1f}" for x, s2 in rows[:3] + rows[-3:]))


def retried(tries, k):
    """One question, its tries in order -> the tries actually made under R(k): stop at the first response that was not
    cut at the token limit, after at most k retries (if every try is cut, the last one stands)."""
    made = []
    for p in tries[:k + 1]:
        made.append(p)
        if not p["truncated"]:
            break
    return made


def retry(dirs, k=2, reps=2000):
    """Retry on cut, rule R(k) of vote/protocol.md: a response cut at the token limit is discarded and the question is
    asked again with the next seed. The retry of run j is the same question in run j+1 (cyclic), which is the same
    generation as a first try. No gold label is used. Prints, for 1..k retries, the mean score over the runs, the gain
    over the single run paired by question (bootstrap CI over questions), the extra text and the responses still cut."""
    check_comparable(dirs)
    runs = [load(d) for d in dirs]
    n, ids = len(runs), sorted(runs[0])
    first = {i: st.mean(R[i]["correct"] for R in runs) for i in ids}
    chars = sum(len(R[i]["response"]) for R in runs for i in ids)
    per_run = [100 * st.mean(R[i]["correct"] for i in ids) for R in runs]
    cut = st.mean(sum(R[i]["truncated"] for i in ids) for R in runs)
    print(f"== {n} runs, {len(ids)} questions")
    print(f"   single run: {st.mean(per_run):.2f} ± {sd(per_run):.2f}   cut per run {cut:.1f}")
    for m in range(1, min(k, n - 1) + 1):
        made = {i: [retried([runs[(j + t) % n][i] for t in range(n)], m) for j in range(n)] for i in ids}
        d = [st.mean(t[-1]["correct"] for t in made[i]) - first[i] for i in ids]
        rng = random.Random(0)
        boots = sorted(st.mean(rng.choice(d) for _ in d) for _ in range(reps))
        extra = sum(len(p["response"]) for i in ids for t in made[i] for p in t[1:])
        still = sum(t[-1]["truncated"] for i in ids for t in made[i]) / n
        print(f"   R({m}): {st.mean(per_run) + 100 * st.mean(d):.2f}   gain {100 * st.mean(d):+.2f} pts  "
              f"95% CI [{100 * boots[int(0.025 * reps)]:+.2f}, {100 * boots[int(0.975 * reps) - 1]:+.2f}]   "
              f"extra text {100 * extra / chars:.0f}% of a run   still cut per run {still:.1f}")


def load_tags(path):
    return {t["id"]: t for t in (json.loads(l) for l in open(path) if l.strip())}


def case_md(r, preds, seeds, imgs, t):
    """One failure case as markdown: metadata, diagnosis (if tagged), images, exact prompt, full responses."""
    p = preds[0]
    gold = r["answer"]
    m = re.search(rf"^\({re.escape(gold)}\) (.*)$", p["prompt"], re.M) if len(gold) == 1 else None
    answers = ", ".join(f"seed {s}: {q['parsed']} {'✓' if q['correct'] else '✗'}{' (잘림)' if q['truncated'] else ''}"
                        for s, q in zip(seeds, preds))
    md = [f"# {r['id']}" + (f" — {t['tag']} {TAGS[t['tag']][1]}" if t else ""), "",
          "| 항목 | 값 |", "|---|---|",
          f"| 과목 / 세부 분야 | {p['subject']} / {r['subfield']} |",
          f"| 이미지 유형 / 난이도 | {', '.join(ast.literal_eval(r['img_type']))} / {r['topic_difficulty']} |",
          f"| 정답 | **{gold}**{' — ' + m.group(1) if m else ''} |",
          f"| 모델 답 | {answers} |"]
    if t:
        md += ["", "## 진단 (Claude 판정 — 팀 검수 전)", "",
               f"- **유형**: {t['tag']} {TAGS[t['tag']][1]}" + (f" / {t['subtype']}" if t.get("subtype") else ""),
               f"- **첫 오류 (모델 응답 인용)**: “{t['evidence']}”",
               f"- **실제**: {t['truth']}",
               f"- **확신도**: {t['confidence']}"] + ([f"- **비고**: {t['notes']}"] if t.get("notes") else []) \
              + ([f"- **검수**: {t['review']}"] if t.get("review") else [])
    md += ["", "## 이미지", "", *imgs, "", "## 문제 (모델에 들어간 텍스트 그대로)", "", "````text", p["prompt"], "````",
           "", "## 모델의 풀이", ""]
    for s, q in zip(seeds, preds):
        md += [f"<details><summary>seed {s} — 파싱 {q['parsed']}, {'정답' if q['correct'] else '오답'}, "
               f"잘림 {'예' if q['truncated'] else '아니오'}, 루프 {'예' if looped(q) else '아니오'}</summary>", "",
               "````text", q["response"], "````", "", "</details>", ""]
    return "\n".join(md)


def export(dirs, out, tags=None, per_type=0, sample=0, seed=0):
    """Case folders for questions wrong in every given run: <out>/<type>/<id>/{case.md, image_k.png}.
    Candidates are shuffled with a fixed seed. `sample=N` writes the first N untagged (to be tagged);
    `tags` + `per_type=K` writes the first K of each tag in the same order -> a random pick within each type."""
    from datasets import load_dataset
    runs = [load(d) for d in dirs]
    cfg = check_comparable(dirs)
    seeds = [json.load(open(Path(d) / "scores.json"))["config"]["seed"] for d in dirs]
    order = sorted(i for i in runs[0] if not any(R[i]["correct"] for R in runs))
    random.Random(seed).shuffle(order)
    if tags:
        pick, k = [], Counter()
        for i in order:
            if i in tags and k[tags[i]["tag"]] < per_type:
                pick.append(i)
                k[tags[i]["tag"]] += 1
    else:
        pick = order[:sample] if sample else order
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / "order.txt").write_text("\n".join(order) + "\n")  # audit trail of the random order
    want = defaultdict(set)
    for i in pick:
        want[runs[0][i]["subject"]].add(i)
    for s, ids in want.items():
        for r in load_dataset(cfg["data"], s, split="validation", revision=cfg["data_revision"]):
            if r["id"] not in ids:
                continue
            t = tags[r["id"]] if tags else None
            d = Path(out) / (TAGS[t["tag"]][0] if t else "untagged") / r["id"]
            d.mkdir(parents=True, exist_ok=True)
            imgs = []
            for n in range(1, 8):
                if r.get(f"image_{n}"):
                    r[f"image_{n}"].convert("RGB").save(d / f"image_{n}.png")
                    imgs.append(f"![image {n}](image_{n}.png)")
            (d / "case.md").write_text(case_md(r, [R[r["id"]] for R in runs], seeds, imgs, t))
    print(f"{len(order)} candidates (wrong in all {len(runs)} runs), wrote {len(pick)} case folders to {out}")


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    opts = {rest[i]: rest[i + 1] for i, a in enumerate(rest) if a.startswith("--")}
    dirs = [a for i, a in enumerate(rest) if not a.startswith("--") and (i == 0 or not rest[i - 1].startswith("--"))]
    tags = load_tags(opts["--tags"]) if "--tags" in opts else None
    if cmd == "aggregate":
        aggregate(dirs)
    elif cmd == "failures":
        failures(dirs, tags)
    elif cmd == "compare":  # analyze.py compare BASE_DIR... vs TUNED_DIR... [--target "Subj1,Subj2"] [--base-mean 1]
        k = dirs.index("vs")
        compare(dirs[:k], dirs[k + 1:], tuple(opts.get("--target", "").split(",")) if "--target" in opts else (),
                base_mean=opts.get("--base-mean") == "1")
    elif cmd == "vote":
        P = lambda **kw: {"answer_tag_found": True, "fallback_guess": False, "question_type": "multiple-choice", "response": "",
                          "parsed": None, "correct": False, **kw}
        O = lambda text, ok: P(question_type="open", response=f"...\nAnswer: {text}", correct=ok)
        assert voted([P(parsed="A", correct=True), P(parsed="B"), P(parsed="A", correct=True)]) is True
        assert voted([P(parsed="B"), P(parsed="A", correct=True)]) is False  # tie -> earliest run
        assert voted([P(parsed="B", fallback_guess=True), P(parsed="A", correct=True)]) is True  # a random guess does not vote
        assert voted([O("13.0 g", True), O("12.9", False), O("13", True)]) is True and answer_key(O("1,250 m", True)) == 1250.0
        vote(dirs, int(opts.get("--k", 0)))
    elif cmd == "retry":
        T = lambda cut, ok=False: {"truncated": cut, "correct": ok}
        assert retried([T(True), T(False, True), T(False)], 2)[-1]["correct"] is True  # cut -> next seed's response
        assert len(retried([T(False), T(False, True)], 2)) == 1  # a finished response is never retried
        assert len(retried([T(True), T(True), T(True), T(False, True)], 2)) == 3  # at most k retries, last one stands
        retry(dirs, int(opts.get("--k", 2)))
    elif cmd == "export":
        export(dirs, opts["--out"], tags, int(opts.get("--per-type", 0)), int(opts.get("--sample", 0)),
               int(opts.get("--seed", 0)))
    else:
        sys.exit(__doc__)
