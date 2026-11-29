#!/usr/bin/env python3
"""Generate every results table of the v1 report layout from an experiment database.

Usage:
    uv run python experiments/report_v2/tables.py --suite v2   # -> generated/TABLES_v2.md + numbers_v2.json
    uv run python experiments/report_v2/tables.py --suite v1   # -> generated/TABLES_v1.md + numbers_v1.json

Databases are opened read-only. All main tables use one reference (--ref,
default Gold-B, the primary reference named in the v1 methods). Exception: the
T2S table uses gold (as v1 Appendix H; T2S runs are scored only against gold).
Type classification and transform detection use the same reference's Tier 2 metrics. When a model, schema and
variant has several completed runs (multi-run pilot), the earliest is the
primary run and all runs feed the variance table.
"""

import argparse
import json
import re
import sqlite3
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent / "generated"

DBS = {
    "v1": (ROOT / "experiments/exp1/outputs/experiment.db", ROOT / "experiments/exp2/outputs/experiment.db"),
    "v2": (ROOT / "experiments/exp1/outputs/v2/experiment.db", ROOT / "experiments/exp2/outputs/v2/experiment.db"),
}
EXP2_NAMES = {
    "v1": {"L-03": "Claude Haiku 4.5", "L-05": "Gemini Flash 3", "L-06": "Claude Sonnet 4.5", "L-08": "GPT-5.2"},
    "v2": {"L-03": "Claude Haiku 5.5", "L-05": "Gemini 3.8 Flash", "L-06": "Claude Sonnet 5.5", "L-08": "GPT-6.2 Sol"},
}
EXP2_TIER = {"L-03": 2, "L-05": 2, "L-06": 3, "L-08": 3}
LLM_REF = "goldb"   # set from --ref
TIER1_REF = "goldb"  # set from --ref
SCHEMAS = ["pdp", "cdtl"]


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def clean_name(name: str) -> str:
    return re.sub(r"\s*\((Batch|T2S)\)$", "", name)


def pct(x) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def f2(x) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def usd(x) -> str:
    if x is None:
        return "n/a"
    return f"${x:.3f}" if x < 1 else f"${x:.2f}"


def fbeta(p, r, beta=0.5):
    b2 = beta * beta
    return (1 + b2) * p * r / (b2 * p + r) if (p or r) else 0.0


def ci_fields(m) -> dict:
    """95% intervals as stored (Wilson for precision/recall); F0.5 interval from the
    bounds, as in evaluator.py: F(p_lower, r_lower) to F(p_upper, r_upper)."""
    pl, pu, rl, ru = (m.get(k) for k in ("precision_lower", "precision_upper", "recall_lower", "recall_upper"))
    if None in (pl, pu, rl, ru):
        return {}
    return {"precision_ci": [pl, pu], "recall_ci": [rl, ru], "f05_ci": [fbeta(pl, rl), fbeta(pu, ru)]}


def f2ci(d) -> str:
    ci = d.get("f05_ci")
    return f"{d['f05']:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]" if ci else f2(d["f05"])


def md_table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


class Exp1:
    def __init__(self, path: Path):
        self.conn = connect(path)
        self.runs = [dict(r) for r in self.conn.execute(
            "SELECT * FROM runs WHERE status = 'completed' ORDER BY timestamp")]

    def runs_for(self, model_id=None, variant=None, schema=None):
        return [r for r in self.runs
                if (model_id is None or r["model_id"] == model_id)
                and (variant is None or (r.get("variant") or "standard") == variant)
                and (schema is None or r["source_schema"] == schema)]

    def primary(self, model_id, variant, schema):
        runs = self.runs_for(model_id, variant, schema)
        return runs[0] if runs else None

    def metrics(self, run_id, ref, best=False):
        rows = [dict(r) for r in self.conn.execute(
            "SELECT * FROM metrics WHERE run_id = ? AND reference_id = ?", (run_id, ref))]
        if not rows:
            return None
        return max(rows, key=lambda r: r["f05"] or 0) if best else rows[0]

    def cost(self, run_id):
        row = self.conn.execute("SELECT * FROM costs WHERE run_id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def tier2(self, run_id, ref):
        row = self.conn.execute(
            "SELECT * FROM tier2_metrics WHERE run_id = ? AND reference_id = ?", (run_id, ref)).fetchone()
        return dict(row) if row else None

    def llm_ids(self):
        return sorted({r["model_id"] for r in self.runs if r["model_id"].startswith("L-")})

    def emb_ids(self):
        return sorted({r["model_id"] for r in self.runs if r["model_id"].startswith("E-")})


def llm_row(e: Exp1, mid, variant, schema, ref=LLM_REF):
    run = e.primary(mid, variant, schema)
    if not run:
        return None
    m = e.metrics(run["run_id"], ref)
    c = e.cost(run["run_id"])
    if not m:
        return None
    return {
        "model_id": mid, "model": clean_name(run["model_name"]), "tier": run["tier"],
        "run_id": run["run_id"], "precision": m["precision"], "recall": m["recall"], "f05": m["f05"],
        "mcc": m["mcc"], "hallucinations": m["hallucinations"], "tp": m["tp"], "fp": m["fp"],
        "fn": m["fn"], "tn": m["tn"], "cost": c["total_usd"] if c else None,
        "api_model": run.get("api_model"), "serving_provider": run.get("serving_provider"),
        **ci_fields(m),
    }


def build(suite: str) -> tuple[str, dict]:
    exp1_path, exp2_path = DBS[suite]
    e = Exp1(exp1_path)
    numbers: dict = {"suite": suite}
    parts = [f"# Generated tables ({suite})\n",
             f"Source: `{exp1_path}`, `{exp2_path.relative_to(ROOT)}`. "
             f"LLM reference: {LLM_REF}. Tier 1 reference: {TIER1_REF}.\n"]

    # 3.1 Tier 1
    numbers["tier1"] = {}
    for schema in SCHEMAS:
        rows, data = [], []
        for mid in e.emb_ids():
            run = e.primary(mid, "standard", schema)
            if not run:
                continue
            m = e.metrics(run["run_id"], TIER1_REF, best=True)
            if not m:
                continue
            proposals = m["tp"] + m["fp"]
            positives = m["tp"] + m["fn"]
            d = {"model_id": mid, "model": run["model_name"], "threshold": m["threshold"],
                 "precision": m["precision"], "recall": m["recall"], "f05": m["f05"], "mcc": m["mcc"],
                 "tp": m["tp"], "proposals": proposals, "positives": positives, **ci_fields(m)}
            data.append(d)
        data.sort(key=lambda d: -d["f05"])
        for d in data:
            rows.append([f"{d['model']} ({d['model_id']})", pct(d["precision"]), pct(d["recall"]), f2(d["f05"]),
                         f2(d["mcc"]), f"{d['threshold']:.2f}", f"{d['tp']} of {d['proposals']}",
                         f"{d['tp']} of {d['positives']}"])
        numbers["tier1"][schema] = data
        parts.append(f"\n## 3.1 Tier 1, {schema.upper()} ({TIER1_REF}, best threshold per method)\n")
        parts.append(md_table(["Method", "Precision", "Recall", "F0.5", "MCC", "Threshold",
                               "Correct Proposals", "Mappings Found"], rows))

    # 3.2 LLM batch results
    numbers["batch"] = {}
    for schema in SCHEMAS:
        data = [r for r in (llm_row(e, mid, "batch", schema) for mid in e.llm_ids()) if r]
        data.sort(key=lambda d: -d["f05"])
        numbers["batch"][schema] = data
        parts.append(f"\n## 3.2 LLM results, {schema.upper()} (batch mode, {LLM_REF})\n")
        parts.append(md_table(["Model", "Tier", "Precision", "Recall", "F0.5 [95% CI]", "MCC", "Hallucinations", "Cost"],
                              [[d["model"], d["tier"], pct(d["precision"]), pct(d["recall"]), f2ci(d),
                                f2(d["mcc"]), d["hallucinations"], usd(d["cost"])] for d in data]))

    # Tier jump (PDP)
    t1 = numbers["tier1"].get("pdp", [])
    if t1 and numbers["batch"].get("pdp"):
        best1 = max(t1, key=lambda d: d["f05"])
        tier = {2: [d for d in numbers["batch"]["pdp"] if d["tier"] == 2],
                3: [d for d in numbers["batch"]["pdp"] if d["tier"] == 3]}
        if tier[2] and tier[3]:
            rows = []
            jump = {}
            for key, label in [("f05", "F0.5"), ("precision", "Precision"), ("mcc", "MCC")]:
                b1 = best1[key]
                b2 = max(d[key] for d in tier[2])
                b3 = max(d[key] for d in tier[3])
                jump[key] = {"t1": b1, "t2": b2, "t3": b3}
                fmt = pct if key == "precision" else f2
                rows.append([label, fmt(b1), fmt(b2), fmt(b3), f"{(b2 / b1 - 1) * 100:+.0f}%",
                             f"{(b3 / b2 - 1) * 100:+.0f}%"])
            numbers["tier_jump_pdp"] = jump
            parts.append(f"\n## 3.2 Tier jump, PDP (Tier 1 best vs batch best per tier, {LLM_REF})\n")
            parts.append(md_table(["Metric", "Tier 1 Best", "Tier 2 Best", "Tier 3 Best", "T1→T2 Gain",
                                   "T2→T3 Gain"], rows))

    # Cost-performance (PDP batch)
    for schema in SCHEMAS:
        data = numbers["batch"].get(schema, [])
        if not data:
            continue
        best = max(data, key=lambda d: d["f05"])
        cheapest = min(data, key=lambda d: d["cost"] or 9e9)
        rows = []
        for d in sorted(data, key=lambda d: d["cost"] or 0):
            rows.append([d["model"], d["tier"], f2(d["f05"]), usd(d["cost"]),
                         f"{d['f05'] / best['f05'] * 100:.0f}%",
                         f"{(d['cost'] or 0) / (cheapest['cost'] or 1):.1f}x"])
        parts.append(f"\n## 3.2 Cost vs accuracy, {schema.upper()} batch ({LLM_REF})\n")
        parts.append(md_table(["Model", "Tier", "F0.5", "Cost", "% of Best F0.5", "Cost vs Cheapest"], rows))

    # 3.3 Batch vs standard
    numbers["batch_vs_standard"] = {}
    for schema in SCHEMAS:
        rows, data = [], []
        for mid in e.llm_ids():
            s = llm_row(e, mid, "standard", schema)
            b = llm_row(e, mid, "batch", schema)
            if not (s and b):
                continue
            data.append({"model_id": mid, "model": b["model"], "std_f05": s["f05"], "std_cost": s["cost"],
                         "batch_f05": b["f05"], "batch_cost": b["cost"]})
        for d in data:
            rows.append([d["model"], f2(d["std_f05"]), usd(d["std_cost"]), f2(d["batch_f05"]), usd(d["batch_cost"]),
                         f"{(d['batch_f05'] / d['std_f05'] - 1) * 100:+.0f}%" if d["std_f05"] else "n/a",
                         f"{(1 - d['batch_cost'] / d['std_cost']) * 100:.0f}%" if d["std_cost"] else "n/a"])
        numbers["batch_vs_standard"][schema] = data
        parts.append(f"\n## 3.3 Batch vs standard, {schema.upper()} ({LLM_REF})\n")
        parts.append(md_table(["Model", "Standard F0.5", "Standard Cost", "Batch F0.5", "Batch Cost",
                               "Improvement", "Savings"], rows))

    # 3.4 Schema comparison
    rows = []
    comp = {}
    for schema in SCHEMAS:
        data = numbers["batch"].get(schema, [])
        if not data:
            continue
        allruns = [r for r in (llm_row(e, mid, v, schema) for mid in e.llm_ids() for v in ("batch", "standard")) if r]
        positives = data[0]["tp"] + data[0]["fn"]
        total = data[0]["tp"] + data[0]["fp"] + data[0]["fn"] + data[0]["tn"]
        comp[schema] = {"best_f05": max(d["f05"] for d in data), "best_precision": max(d["precision"] for d in data),
                        "avg_halluc_batch": statistics.mean(d["hallucinations"] for d in data),
                        "avg_halluc_all": statistics.mean(d["hallucinations"] for d in allruns)}
    if comp:
        numbers["schema_comparison"] = comp
        parts.append(f"\n## 3.4 PDP vs CDTL (batch, {LLM_REF})\n")
        parts.append(md_table(["Characteristic"] + [s.upper() for s in comp],
                              [["Best F0.5"] + [f2(comp[s]["best_f05"]) for s in comp],
                               ["Best Precision"] + [pct(comp[s]["best_precision"]) for s in comp],
                               ["Average Hallucinations (batch runs)"] + [f"{comp[s]['avg_halluc_batch']:.1f}" for s in comp],
                               ["Average Hallucinations (all runs)"] + [f"{comp[s]['avg_halluc_all']:.1f}" for s in comp]]))

    data = numbers["batch"].get("cdtl", [])
    if data:
        parts.append(f"\n## 3.4 CDTL batch hallucinations ({LLM_REF})\n")
        parts.append(md_table(["Model", "Hallucinations", "False Positives", "Share of Proposals"],
                              [[d["model"], d["hallucinations"], d["fp"],
                                pct(d["hallucinations"] / max(1, d["tp"] + d["fp"]))]
                               for d in sorted(data, key=lambda d: d["hallucinations"])]))

    # 3.5 Type classification and transform detection
    numbers["tier2"] = {}
    rows = []
    for mid in e.llm_ids():
        cells = []
        rec = {}
        for variant in ("batch", "standard"):
            for schema in SCHEMAS:
                run = e.primary(mid, variant, schema)
                t = e.tier2(run["run_id"], LLM_REF) if run else None
                rec[f"{variant}_{schema}"] = t and {k: t[k] for k in (
                    "type_accuracy", "transform_accuracy", "transform_precision", "transform_recall")}
        name = clean_name((e.primary(mid, "batch", "pdp") or e.primary(mid, "standard", "pdp") or {"model_name": mid})["model_name"])
        numbers["tier2"][mid] = {"model": name, **rec}
        for variant in ("batch", "standard"):
            p, c = rec[f"{variant}_pdp"], rec[f"{variant}_cdtl"]
            if not (p or c):
                continue
            rows.append([name, variant, pct(p and p["type_accuracy"]), pct(c and c["type_accuracy"]),
                         pct(p and p["transform_accuracy"]), pct(c and c["transform_accuracy"]),
                         pct(p and p["transform_precision"]), pct(c and c["transform_precision"])])
    parts.append(f"\n## 3.5 Type classification and transform detection ({LLM_REF} Tier 2 metrics)\n")
    parts.append(md_table(["Model", "Mode", "PDP Type Acc", "CDTL Type Acc", "PDP Transform Acc",
                           "CDTL Transform Acc", "PDP Transform Prec", "CDTL Transform Prec"], rows))

    # 3.6 Variance (multi-run pilot)
    numbers["variance"] = {}
    rows = []
    for mid in e.llm_ids():
        runs = e.runs_for(mid, "standard", "pdp")
        if len(runs) < 2:
            continue
        ms = [e.metrics(r["run_id"], LLM_REF) for r in runs]
        ms = [m for m in ms if m]
        if len(ms) < 2:
            continue
        cv = {}
        for key in ("precision", "recall", "f05", "mcc"):
            vals = [m[key] for m in ms]
            mean = statistics.mean(vals)
            cv[key] = statistics.stdev(vals) / mean if mean else 0.0
        tps = sorted({m["tp"] for m in ms})
        name = clean_name(runs[0]["model_name"])
        numbers["variance"][mid] = {"model": name, "runs": len(ms), "cv": cv, "tp_values": tps,
                                    "f05": [m["f05"] for m in ms]}
        rows.append([name, len(ms), pct(cv["precision"]).replace("%", "") + "%" if False else f"{cv['precision'] * 100:.1f}%",
                     f"{cv['recall'] * 100:.1f}%", f"{cv['f05'] * 100:.1f}%", f"{cv['mcc'] * 100:.1f}%",
                     ", ".join(map(str, tps))])
    parts.append(f"\n## 3.6 Multi-run pilot, PDP standard ({LLM_REF})\n")
    parts.append(md_table(["Model", "Runs", "Precision CV", "Recall CV", "F0.5 CV", "MCC CV", "TP values"], rows))

    # Appendix H: T2S
    rows = []
    numbers["t2s"] = {}
    for mid in e.llm_ids():
        for variant, label in (("standard", "S2T"), ("t2s", "T2S")):
            r = llm_row(e, mid, variant, "pdp", ref="gold")
            if not r or not e.runs_for(mid, "t2s", "pdp"):
                continue
            numbers["t2s"][f"{mid}_{label}"] = r
            rows.append([r["model"], label, f"{r['precision']:.3f}", f"{r['recall']:.3f}", f"{r['f05']:.3f}",
                         f"{r['mcc']:.3f}", r["hallucinations"], r["tp"], r["fp"], r["fn"], r["tn"]])
    parts.append("\n## Appendix H: target-to-source vs source-to-target, PDP (gold)\n")
    parts.append(md_table(["Model", "Dir", "Precision", "Recall", "F0.5", "MCC", "Hall", "TP", "FP", "FN", "TN"], rows))

    # All runs, all references
    rows = []
    for r in e.runs:
        if not r["model_id"].startswith("L-"):
            continue
        cells = [r["run_id"], clean_name(r["model_name"])]
        for ref in ("gold", "goldb", "silver"):
            m = e.metrics(r["run_id"], ref)
            cells.append(f2(m and m["f05"]))
        c = e.cost(r["run_id"])
        cells.append(usd(c and c["total_usd"]))
        rows.append(cells)
    parts.append("\n## All LLM runs: F0.5 by reference\n")
    parts.append(md_table(["Run", "Model", "Gold", "Gold-B", "Silver", "Cost"], rows))

    # 3.7 Experiment 2
    numbers["exp2"] = {}
    if exp2_path.exists():
        c2 = connect(exp2_path)
        runs = [dict(r) for r in c2.execute(
            "SELECT r.*, m.* FROM runs r JOIN metrics m ON m.run_id = r.run_id WHERE r.status = 'completed' "
            "ORDER BY r.timestamp")]
        by_model: dict = {}
        for r in runs:
            by_model.setdefault(r["model_id"], {}).setdefault(r["schema"], r)
        rows, rows_schema, rows_speed = [], [], []
        for mid, sch in sorted(by_model.items()):
            if not all(s in sch for s in SCHEMAS):
                continue
            tot = sum(sch[s]["total"] for s in SCHEMAS)
            syn = sum(sch[s]["syntax_valid"] for s in SCHEMAS)
            fun = sum(sch[s]["functions_valid"] for s in SCHEMAS)
            full = sum(round(sch[s]["full_pass_rate"] * sch[s]["total"]) for s in SCHEMAS)
            cost = sum(sch[s]["total_cost_usd"] for s in SCHEMAS)
            secs = sum(sch[s]["total_time_seconds"] for s in SCHEMAS)
            d = {"total": tot, "syntax_rate": syn / tot, "functions_rate": fun / tot, "full_pass_rate": full / tot,
                 "cost": cost, "time_s": secs, "avg_time_s": secs / tot, "cost_per_transform": cost / tot,
                 "pdp_pass": sch["pdp"]["full_pass_rate"], "cdtl_pass": sch["cdtl"]["full_pass_rate"],
                 "function_hallucinations": tot - fun}
            d["model"] = EXP2_NAMES[suite][mid]
            d["tier"] = EXP2_TIER[mid]
            numbers["exp2"][mid] = d
            rows.append([d["model"], d["tier"], f"{d['syntax_rate'] * 100:.1f}%", f"{d['functions_rate'] * 100:.1f}%",
                         f"{d['full_pass_rate'] * 100:.1f}%", f"${cost:.3f}", f"{secs / 60:.1f} min"])
            rows_schema.append([d["model"], f"{d['pdp_pass'] * 100:.1f}%", f"{d['cdtl_pass'] * 100:.1f}%",
                                f"{(d['cdtl_pass'] - d['pdp_pass']) * 100:+.1f}%"])
            rows_speed.append([d["model"], f"{d['avg_time_s']:.1f}s", f"${d['cost_per_transform']:.4f}"])
        parts.append(f"\n## 3.7 Experiment 2, combined ({rows and numbers['exp2'][next(iter(numbers['exp2']))]['total']} transforms)\n")
        parts.append(md_table(["Model", "Tier", "Syntax Valid", "Functions Valid", "Full Pass", "Total Cost", "Total Time"], rows))
        parts.append("\n## 3.7 Experiment 2, schema difficulty\n")
        parts.append(md_table(["Model", "PDP Pass", "CDTL Pass", "Difference"], rows_schema))
        parts.append("\n## 3.7 Experiment 2, speed and cost\n")
        parts.append(md_table(["Model", "Avg Time/Transform", "Cost/Transform"], rows_speed))
        failures = [dict(r) for r in c2.execute(
            "SELECT r.model_id, r.schema, p.source_field, p.target_field, p.syntax_valid, p.functions_valid, "
            "p.validation_error FROM predictions p JOIN runs r ON r.run_id = p.run_id "
            "WHERE r.status = 'completed' AND (p.syntax_valid = 0 OR p.functions_valid = 0)")]
        numbers["exp2_failures"] = failures
        parts.append("\n## 3.7 Experiment 2, failures\n")
        parts.append(md_table(["Model", "Schema", "Source", "Target", "Syntax", "Functions", "Error"],
                              [[EXP2_NAMES[suite][f["model_id"]], f["schema"], f["source_field"], f["target_field"], f["syntax_valid"],
                                f["functions_valid"], (f["validation_error"] or "")[:80].replace("|", "/")]
                               for f in failures]))

    # Run inventory and totals
    total_cost = sum((e.cost(r["run_id"]) or {}).get("total_usd") or 0 for r in e.runs)
    numbers["exp1_total_cost"] = total_cost
    numbers["exp1_completed_runs"] = len(e.runs)
    parts.append(f"\n## Totals\n\nExp1 completed runs: {len(e.runs)}. Exp1 total LLM cost: ${total_cost:.2f}. "
                 f"Exp2 total cost: ${sum(d['cost'] for d in numbers['exp2'].values()):.2f}.\n")
    return "\n".join(parts) + "\n", numbers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=["v1", "v2"], default="v2")
    ap.add_argument("--ref", choices=["gold", "goldb"], default="goldb")
    ap.add_argument("--exp1-db", type=Path, help="override the exp1 database (e.g. a re-scored copy of v1)")
    args = ap.parse_args()
    global LLM_REF, TIER1_REF
    LLM_REF = TIER1_REF = args.ref
    if args.exp1_db:
        DBS[args.suite] = (args.exp1_db.resolve(), DBS[args.suite][1])
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text, numbers = build(args.suite)
    tag = f"{args.suite}_{args.ref}"
    (OUT_DIR / f"TABLES_{tag}.md").write_text(text)
    (OUT_DIR / f"numbers_{tag}.json").write_text(json.dumps(numbers, indent=1, default=str))
    print(f"wrote {OUT_DIR / f'TABLES_{tag}.md'}")


if __name__ == "__main__":
    main()
