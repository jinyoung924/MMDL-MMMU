#!/usr/bin/env python
"""MMMU-Pro evaluation (test split, 1,730 questions) with the same engine and sampling as run_eval.py.

  python eval_pro.py --setting standard --seed 5 --out runs/pro_standard/base_seed5
  python eval_pro.py --setting vision   --seed 5 --out runs/pro_vision/v2_seed5 --lora-adapter /path/to/r019
  python eval_pro.py compare runs/pro_standard/base_seed5 runs/pro_standard/v2_seed5   # paired, same questions

Settings (MMMU/MMMU_Pro configs):
  standard = "standard (10 options)": question + "(A) ..." lines + COT_MC_SUFFIX, i.e. exactly the MMMU-val prompt
             of run_eval.py (and of GRPO training), only with up to 10 options.
  vision   = "vision": the question and options exist only inside one screenshot. Prompt = the screenshot +
             VISION_LEAD + COT_MC_SUFFIX.
Parsing is run_eval.py's: last "Answer: X" tag, MMMU official parser as fallback.
Only helpers present in run_eval.py on both `main` and `solgyu-lee` are imported, so this runs on either branch.
A base run and an adapter run are comparable only when made on the same machine (README: RunPod vs local 2/60).
"""
import argparse, ast, hashlib, json, os, random, sys, time
from collections import defaultdict
from pathlib import Path

from run_eval import ANSWER_TAG_MC, COT_MC_SUFFIX, MODEL_REV, interleave, parse_multi_choice_response

PRO_DATA = "MMMU/MMMU_Pro"
PRO_REV = "0d7426df4ccb3d8704a992fe6850abee7c262127"   # HF dataset sha, checked 2026-11-23
CONFIGS = {"standard": "standard (10 options)", "vision": "vision"}
VISION_LEAD = "Answer the multiple-choice question shown in the image."
# GRPO v2 round 19 adapter, sha256 recorded in runs/grpo_v2_r019_full/seed*/adapter_manifest.json (solgyu-lee)
V2_R019_SHA = {"adapter_config.json": "4771c57d3bb853913795bdf9c9414f47214d87837795f25110f906e1259c7e1d",
               "adapter_model.safetensors": "93831ba7a0366eb33d900691037136b6eef62c76390617eb58f06140d3e1036b"}


def build(r, setting):
    """-> (prompt text, chat content, images, index2ans, letters)."""
    options = ast.literal_eval(r["options"])
    index2ans = {chr(65 + i): o for i, o in enumerate(options)}
    if setting == "standard":   # same assembly as run_eval.build_prompt for multiple-choice
        text = r["question"].strip() + "\n" + "".join(f"({k}) {v}\n" for k, v in index2ans.items()) + COT_MC_SUFFIX
        content, images = interleave(text, r)
    else:
        text = VISION_LEAD + "\n" + COT_MC_SUFFIX
        content, images = [{"type": "image"}, {"type": "text", "text": text}], [r["image"]]
    return text, content, images, index2ans, list(index2ans)


def lora(adapter, base_model, max_rank, allow_other):
    """vLLM native LoRA (as run_eval.py on solgyu-lee). Refuses an adapter that is not GRPO v2 r019 unless allowed."""
    if not adapter:
        return {}, None, None
    from vllm.lora.request import LoRARequest
    path = Path(adapter).resolve()
    cfg = json.loads((path / "adapter_config.json").read_text())
    weights = path / "adapter_model.safetensors"
    if cfg.get("peft_type") != "LORA" or cfg.get("r", max_rank + 1) > max_rank or not weights.is_file():
        sys.exit(f"eval_pro: unsupported adapter at {path}")
    if cfg.get("base_model_name_or_path") != base_model:
        sys.exit(f"eval_pro: adapter base {cfg.get('base_model_name_or_path')} != {base_model}")
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (path / "adapter_config.json", weights)}
    if files != V2_R019_SHA and not allow_other:
        sys.exit(f"eval_pro: adapter at {path} is not GRPO v2 r019 (sha256 differs). Copy it again, "
                 f"or pass --allow-other-adapter on purpose.\n  got {files}")
    manifest = {"path": str(path), "base_model": base_model, "rank": cfg["r"], "files": files,
                "is_grpo_v2_r019": files == V2_R019_SHA}
    return ({"enable_lora": True, "max_lora_rank": max_rank, "max_loras": 1},
            LoRARequest("evaluation_adapter", 1, str(path)), manifest)


def evaluate(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--setting", choices=list(CONFIGS), required=True)
    ap.add_argument("--model", default="Qwen/Qwen3-VL-4B-Instruct")
    ap.add_argument("--model-revision", default=MODEL_REV, help="ignored for local dirs")
    ap.add_argument("--data-revision", default=PRO_REV)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="first N questions, smoke test only")
    # everything below = run_eval.py defaults (reports/mmmu_baseline.md §3)
    ap.add_argument("--max-new-tokens", type=int, default=8192)
    ap.add_argument("--max-pixels", type=int, default=1280 * 32 * 32)
    ap.add_argument("--min-pixels", type=int, default=4 * 32 * 32)
    ap.add_argument("--max-model-len", type=int, default=24576)
    ap.add_argument("--gpu-mem-util", type=float, default=0.90)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.8)
    ap.add_argument("--top-k", type=int, default=20)
    ap.add_argument("--repetition-penalty", type=float, default=1.0)
    ap.add_argument("--presence-penalty", type=float, default=1.5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--batch-invariant", type=int, default=1)
    ap.add_argument("--lora-adapter", default="", help="GRPO adapter dir (vLLM native LoRA); empty = base model")
    ap.add_argument("--max-lora-rank", type=int, default=16)
    ap.add_argument("--allow-other-adapter", action="store_true")
    args = ap.parse_args(argv)

    os.environ["VLLM_BATCH_INVARIANT"] = str(args.batch_invariant)   # before vLLM starts its engine
    random.seed(args.seed)                                               # official parser's random fallback
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    from datasets import load_dataset
    from transformers import AutoProcessor
    from vllm import LLM, SamplingParams

    rev = None if os.path.isdir(args.model) else args.model_revision
    proc = AutoProcessor.from_pretrained(args.model, revision=rev,
                                         min_pixels=args.min_pixels, max_pixels=args.max_pixels)
    ds = load_dataset(PRO_DATA, CONFIGS[args.setting], split="test", revision=args.data_revision)
    if args.limit:
        ds = ds.select(range(min(args.limit, len(ds))))
    print(f"[load] {PRO_DATA} / {CONFIGS[args.setting]} @ {args.data_revision[:8]}: {len(ds)} questions", flush=True)

    prompts, meta = [], []
    for r in ds:
        text, content, images, index2ans, letters = build(r, args.setting)
        chat = proc.apply_chat_template([{"role": "user", "content": content}],
                                        add_generation_prompt=True, tokenize=False)
        prompts.append({"prompt": chat, "multi_modal_data": {"image": images}} if images else {"prompt": chat})
        meta.append((r, text, index2ans, letters))

    lora_kwargs, lora_request, manifest = lora(args.lora_adapter, args.model, args.max_lora_rank,
                                               args.allow_other_adapter)
    if manifest:
        (out / "adapter_manifest.json").write_text(json.dumps(manifest, indent=2))
    llm = LLM(model=args.model, revision=rev, dtype="auto", trust_remote_code=True,
              max_model_len=args.max_model_len, gpu_memory_utilization=args.gpu_mem_util,
              limit_mm_per_prompt={"image": 7}, seed=args.seed,
              mm_processor_kwargs={"min_pixels": args.min_pixels, "max_pixels": args.max_pixels}, **lora_kwargs)
    sp = SamplingParams(temperature=args.temperature, top_p=args.top_p, top_k=args.top_k,
                        repetition_penalty=args.repetition_penalty, presence_penalty=args.presence_penalty,
                        max_tokens=args.max_new_tokens, seed=args.seed)

    t0 = time.time()
    outs = llm.generate(prompts, sp, lora_request=lora_request) if lora_request else llm.generate(prompts, sp)
    elapsed = time.time() - t0

    per_subject = defaultdict(lambda: [0, 0])
    n_trunc = n_guess = n_tagged = 0
    with open(out / "predictions.jsonl", "w") as f:
        for o, (r, text, index2ans, letters) in zip(outs, meta):
            resp = o.outputs[0].text.strip()
            trunc = o.outputs[0].finish_reason == "length"
            hits = ANSWER_TAG_MC.findall(resp)
            cand = hits[-1].upper() if hits else None
            if cand in letters:
                pred, guessed, tagged = cand, False, True
            else:
                pred, guessed = parse_multi_choice_response(resp, letters, index2ans)
                tagged = False
            correct = pred == r["answer"]
            n_trunc += trunc; n_guess += guessed; n_tagged += tagged
            per_subject[r["subject"]][0] += correct
            per_subject[r["subject"]][1] += 1
            f.write(json.dumps({"id": r["id"], "subject": r["subject"], "setting": args.setting,
                                "n_options": len(letters), "prompt": text, "response": resp, "parsed": pred,
                                "gold": r["answer"], "correct": bool(correct), "truncated": trunc,
                                "fallback_guess": guessed, "answer_tag_found": tagged}, ensure_ascii=False) + "\n")

    n = sum(v[1] for v in per_subject.values())
    micro = sum(v[0] for v in per_subject.values()) / n
    accs = {s: c / m for s, (c, m) in sorted(per_subject.items())}
    scores = {"setting": args.setting, "overall_micro": micro, "overall_macro": sum(accs.values()) / len(accs),
              "per_subject": {s: {"correct": per_subject[s][0], "num": per_subject[s][1], "acc": accs[s]} for s in accs},
              "n_questions": n, "elapsed_sec": round(elapsed, 1), "truncated": n_trunc,
              "fallback_guess": n_guess, "answer_tag_found": n_tagged, "config": vars(args)}
    (out / "scores.json").write_text(json.dumps(scores, indent=2))
    lines = ["| No. | Subject | Data Num | Acc |", "|---|---|---|---|"]
    lines += [f"| {i} | {s} | {per_subject[s][1]} | {a * 100:.1f} |" for i, (s, a) in enumerate(accs.items(), 1)]
    lines.append(f"| | **Overall (micro)** | **{n}** | **{micro * 100:.2f}** |")
    (out / "table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nsetting={args.setting} micro={micro * 100:.2f} truncated={n_trunc} fallback_guess={n_guess} "
          f"answer_tag={n_tagged} elapsed={elapsed / 60:.1f}min")


def compare(base_dir, tuned_dir, reps=2000):
    """Paired comparison on the same questions: accuracy, difference with 95% bootstrap CI, truncation."""
    load = lambda d: {p["id"]: p for p in map(json.loads, open(Path(d) / "predictions.jsonl"))}
    cfg = lambda d: json.loads((Path(d) / "scores.json").read_text())["config"]
    ca, cb = cfg(base_dir), cfg(tuned_dir)
    differ = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k)
                    and k not in ("out", "lora_adapter", "allow_other_adapter"))
    if differ:
        sys.exit(f"compare: settings differ beyond the adapter: {differ}")
    a, b = load(base_dir), load(tuned_dir)
    ids = sorted(set(a) & set(b))
    if len(ids) != len(a) or len(ids) != len(b):
        sys.exit(f"compare: question sets differ ({len(a)} vs {len(b)}, shared {len(ids)})")
    d = [int(b[i]["correct"]) - int(a[i]["correct"]) for i in ids]
    rng = random.Random(0)
    boot = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(reps))
    acc = lambda p: 100 * sum(x["correct"] for x in p.values()) / len(p)
    trunc = lambda p: sum(x["truncated"] for x in p.values())
    print(f"setting {ca['setting']}, seed {ca['seed']}, {len(ids)} questions")
    print(f"base  {base_dir}: {acc(a):.2f}  truncated {trunc(a)}")
    print(f"tuned {tuned_dir}: {acc(b):.2f}  truncated {trunc(b)}")
    print(f"diff  {100 * sum(d) / len(d):+.2f}  95% CI {100 * boot[int(.025 * reps)]:+.2f} ~ {100 * boot[int(.975 * reps)]:+.2f}"
          f"  (fixed {d.count(1)}, broken {d.count(-1)})")


if __name__ == "__main__":
    if sys.argv[1:2] == ["compare"]:
        compare(*sys.argv[2:4])
    else:
        evaluate(sys.argv[1:])
