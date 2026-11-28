"""
Steps 6 and 7 - comparison tables built from the recorded Step 5 runs (no LLM calls here).

Step 6: one 2x2 table per metric (rows = correction method Statistical / ML, columns = LLM Gemma / Qwen).
Step 7: time (seconds) and cost (tokens) of each LLM x method, plus the Steps 3-4 calls for context.

Usage:   python step67_tables.py
Inputs:  output/step5/metrics.csv, output/step5/synthetic.csv, output/llm_usage.csv, output/step3_4/summary.csv
Outputs: output/step6_7/step6_tables.md, step6_long.csv, step7_tables.md, step7_long.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("output/step6_7")
METHODS = ["Statistical", "ML"]
LLMS = ["Gemma", "Qwen"]

# (column in metrics.csv or derived, label, format, explanation)
STEP6 = [
    ("ok", "Code ran (valid output)", "yn", "Did the generated code run and return the required output, within 3 retries?"),
    ("real_accuracy", "Accuracy (real log)", "f2", "Claim-level detection vs the 22 Step 1 claims: (TP+TN)/100"),
    ("real_precision", "Precision (real log)", "f2", "Of the claims the code changed, share that are in the Step 1 list"),
    ("real_recall", "Recall (real log)", "f2", "Of the 22 Step 1 claims, share the code found"),
    ("real_f1", "F1 (real log)", "f2", "Harmonic mean of precision and recall (real log)"),
    ("real_cases_in_order", "Claims in normative order after fix", "pct", "Correctness: share of the 100 claims whose corrected timestamps follow Register > Verify > Evaluate > Approve > Close"),
    ("syn_accuracy", "Accuracy (synthetic)", "f2", "Event-level detection, 5 synthetic logs with 20 known errors each"),
    ("syn_precision", "Precision (synthetic)", "f2", "Event-level precision, synthetic logs"),
    ("syn_recall", "Recall (synthetic)", "f2", "Event-level recall, synthetic logs"),
    ("syn_f1", "F1 (synthetic)", "f2", "Event-level F1, synthetic logs"),
    ("syn_mae_min", "MAE of corrected timestamps (min)", "f0", "Mean absolute error between corrected and true timestamp (synthetic)"),
    ("syn_median_ae_min", "Median absolute error (min)", "f0", "Median of the same error: less sensitive to a few very wrong repairs"),
    ("syn_within_60min", "Repairs within 60 min of truth", "pct", "Share of corrected events that land within one hour of the true time"),
    ("syn_order_restored", "Order restored (synthetic)", "pct", "Share of altered claims whose order is normative after the fix"),
    ("hallucination_rate", "Hallucination rate", "pct", "Share of failed checks: code failed, timestamps left empty, timestamps changed without being flagged, numbers in the LLM's summary that do not match its own output"),
    ("retries", "Retries needed", "f0", "Times the code had to be sent back with the error message (max 3)"),
]


def fmt(v, kind):
    if isinstance(v, float) and np.isnan(v):
        return "-"
    if kind == "yn":
        return "yes" if bool(v) else "no"
    if kind == "pct":
        return f"{v:.0%}"
    if kind == "f0":
        return f"{v:,.0f}"
    return f"{v:.2f}"


def hallucination_rate(r):
    """Failed checks / total checks. A failed run counts as fully invalid (rate 1)."""
    if not r["ok"]:
        return 1.0
    # checks: no NaT left (1), no silent changes (1), runs on each of the 5 synthetic logs (5),
    # each number > 10 in its own summary matches its output (n)
    failed = (r["nat_left"] > 0) + (r["silent_changes"] > 0) + r["syn_runs_failed"] + r["answer_unverified"]
    total = 1 + 1 + 5 + max(r["answer_numbers"], 1)
    return failed / total


def table_2x2(m, col, kind):
    t = pd.DataFrame(index=METHODS, columns=LLMS, dtype=object)
    for meth in METHODS:
        for llm in LLMS:
            row = m[(m["method"] == meth) & (m["provider"] == llm)]
            v = row[col].iloc[0] if len(row) and col in row else np.nan
            t.loc[meth, llm] = fmt(v, kind)
    return t


def md_table(t, corner):
    lines = [f"| {corner} | " + " | ".join(t.columns) + " |", "|---" * (len(t.columns) + 1) + "|"]
    lines += [f"| **{i}** | " + " | ".join(str(x) for x in r) + " |" for i, r in t.iterrows()]
    return "\n".join(lines)


def step6(m):
    m = m.copy()
    m["hallucination_rate"] = m.apply(hallucination_rate, axis=1)
    md = ["# Step 6 - error tables (rows: correction method, columns: LLM)\n",
          "Real log: detection is compared with the 22 claims found by code in Step 1 (ground truth). "
          "Synthetic: the same generated code is run on 5 copies of the log with 20 injected errors each "
          "(known true timestamps), so the correction itself can be scored.\n"]
    long = []
    for col, label, kind, expl in STEP6:
        t = table_2x2(m, col, kind)
        md += [f"### {label}\n", f"_{expl}_\n", md_table(t, "Method \\ LLM"), ""]
        for meth in METHODS:
            for llm in LLMS:
                long.append({"metric": label, "method": meth, "llm": llm, "value": t.loc[meth, llm]})
    if "syn_mae_A" in m:
        md.append("### MAE per error type, synthetic (min)\n")
        md.append("A = missing, B = hour only, C = Approve shifted 15 min before Evaluate, D = Evaluate/Approve swapped\n")
        cols = [c for c in ["syn_mae_A", "syn_mae_B", "syn_mae_C", "syn_mae_D"] if c in m]
        t = m.set_index(m["provider"] + " / " + m["method"])[cols].map(lambda v: fmt(v, "f0"))
        t.columns = [c[-1] for c in cols]
        md += [md_table(t, "LLM / method"), ""]
    md.append("### Hallucination checks, raw counts\n")
    t = m.set_index(m["provider"] + " / " + m["method"])[["ok", "nat_left", "silent_changes", "syn_runs_failed",
                                                           "answer_numbers", "answer_unverified"]]
    md += [md_table(t.astype(object).map(lambda v: int(v) if isinstance(v, float) else v), "LLM / method"), ""]
    return "\n".join(md), pd.DataFrame(long)


def step7(m, usage, s34):
    md = ["# Step 7 - time and cost\n",
          "Both LLMs run locally with Ollama (AMD RX 9070 XT, 16 GB), so the money cost is $0; cost is measured "
          "in tokens. LLM seconds exclude the time to load the model into the GPU (reported apart).\n"]
    m = m.copy()
    m["total_tokens"] = m["input_tokens"] + m["output_tokens"]
    m["tokens_per_s"] = m["output_tokens"] / m["llm_seconds"]
    rows = [("llm_seconds", "LLM time to write the code, all attempts (s)", 1),
            ("input_tokens", "Input tokens", 0), ("output_tokens", "Output tokens", 0),
            ("total_tokens", "Total tokens", 0), ("tokens_per_s", "Output speed (tokens/s)", 1),
            ("retries", "Retries", 0), ("fix_runtime_s", "Run time of the generated code (s)", 3)]
    long = []
    for col, label, digits in rows:
        t = pd.DataFrame({l: [_cell(m, me, l, col, digits) for me in METHODS] for l in LLMS}, index=METHODS)
        md += [f"### {label}\n", md_table(t, "Method \\ LLM"), ""]
        for meth in METHODS:
            for llm in LLMS:
                long.append({"metric": label, "method": meth, "llm": llm, "value": t.loc[meth, llm]})

    if usage is not None and len(usage):
        md.append("### All LLM calls by step (from output/llm_usage.csv)\n")
        if "load_seconds" not in usage:
            usage["load_seconds"] = 0.0
        usage["step_group"] = usage["step"].astype(str).str.split("-").str[0].map(
            {"3": "Step 3 questions", "4": "Step 4 summaries", "5": "Step 5 corrections"}).fillna("other")
        g = usage.groupby(["step_group", "provider"]).agg(
            calls=("seconds", "size"), seconds=("seconds", "sum"), mean_s=("seconds", "mean"),
            load_s=("load_seconds", "sum"), input_tokens=("input_tokens", "sum"),
            output_tokens=("output_tokens", "sum")).round(1).reset_index()
        md += [g.to_markdown(index=False), ""]
    if s34 is not None and len(s34):
        md.append("### Steps 3-4 per LLM (batch of 5 questions + 4 traces)\n")
        g = s34.groupby(["step", "provider"]).agg(items=("item", "size"), ok=("ok", "sum"),
                                                   mean_s=("seconds", "mean"), mean_in=("input_tokens", "mean"),
                                                   mean_out=("output_tokens", "mean")).round(1).reset_index()
        md += [g.to_markdown(index=False), ""]
    return "\n".join(md), pd.DataFrame(long)


def _cell(m, meth, llm, col, digits):
    r = m[(m.method == meth) & (m.provider == llm)]
    if not len(r) or pd.isna(r[col].iloc[0]):
        return "-"
    return f"{r[col].iloc[0]:,.{digits}f}"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m = pd.read_csv("output/step5/metrics.csv")
    for c in ["nat_left", "silent_changes", "syn_runs_failed", "answer_numbers", "answer_unverified"]:
        m[c] = m[c].fillna(0)
    usage = pd.read_csv("output/llm_usage.csv") if Path("output/llm_usage.csv").exists() else None
    s34 = pd.read_csv("output/step3_4/summary.csv") if Path("output/step3_4/summary.csv").exists() else None
    md6, long6 = step6(m)
    md7, long7 = step7(m, usage, s34)
    (OUT / "step6_tables.md").write_text(md6, encoding="utf-8")
    (OUT / "step7_tables.md").write_text(md7, encoding="utf-8")
    long6.to_csv(OUT / "step6_long.csv", index=False)
    long7.to_csv(OUT / "step7_long.csv", index=False)
    print(md6)
    print(md7)


if __name__ == "__main__":
    main()
