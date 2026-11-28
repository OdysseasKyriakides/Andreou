"""
Step 8 - builds the final Word report from the saved outputs of Steps 1-7 (no LLM calls).

Usage:   python build_report.py --url https://<public-app-link> [--author "Name, ID"]
Inputs:  output/step1_errors.csv, output/step2/*, output/step2_corrected/comparison.csv,
         output/step3_4/summary.csv, output/step5/metrics.csv, output/step6_7/*.csv, output/llm_usage.csv
Output:  output/BPM_GenAI_Report.docx
Run step67_tables.py first so the Step 6-7 tables are current.
"""
import argparse
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Cm, Pt, RGBColor

from step1_report_docx import COLORS, TYPES, add_table, classify
from step5_fix import METHOD_PROMPTS, SYSTEM_STEP5

OUT = Path("output")
LLMS = ["Gemma", "Qwen"]
METHODS = ["Statistical", "ML"]

REFERENCES = [
    "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5-32.",
    "Dixit, P. M., Suriadi, S., Andrews, R., Wynn, M. T., ter Hofstede, A. H. M., Buijs, J. C. A. M., & "
    "van der Aalst, W. M. P. (2018). Detection and interactive repair of event ordering imperfection in "
    "process logs. In CAiSE 2018, LNCS 10816, pp. 274-290. Springer.",
    "Fischer, D. A., Goel, K., Andrews, R., van Dun, C., Wynn, M. T., & Röglinger, M. (2020). Enhancing event "
    "log quality: Detecting and quantifying timestamp imperfections. In BPM 2020, LNCS 12168, pp. 309-326. Springer.",
    "Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. The Annals of "
    "Statistics, 29(5), 1189-1232.",
    "Leys, C., Ley, C., Klein, O., Bernard, P., & Licata, L. (2013). Detecting outliers: Do not use standard "
    "deviation around the mean, use absolute deviation around the median. Journal of Experimental Social "
    "Psychology, 49(4), 764-766.",
    "Rogge-Solti, A., Mans, R. S., van der Aalst, W. M. P., & Weske, M. (2013). Improving documentation by "
    "repairing event logs. In PoEM 2013, LNBIP 165, pp. 129-144. Springer.",
    "Suriadi, S., Andrews, R., ter Hofstede, A. H. M., & Wynn, M. T. (2017). Event log imperfection patterns "
    "for process mining: Towards a systematic approach to cleaning event logs. Information Systems, 64, 132-150.",
    "van der Aalst, W. M. P. (2016). Process Mining: Data Science in Action (2nd ed.). Springer.",
    "Verenich, I., Dumas, M., La Rosa, M., Maggi, F. M., & Teinemaa, I. (2019). Survey and cross-benchmark "
    "comparison of remaining time prediction methods in business process monitoring. ACM Transactions on "
    "Intelligent Systems and Technology, 10(4), 34:1-34:34.",
]


# ---------------------------------------------------------------- helpers
def para(doc, text, bold=False, italic=False, size=None, align=None, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def rich(doc, parts, style=None):
    """parts: list of str or (str, 'b'|'i'|'c') - c = code font"""
    p = doc.add_paragraph(style=style)
    for part in parts:
        text, fmt = (part, "") if isinstance(part, str) else part
        r = p.add_run(text)
        r.bold = "b" in fmt
        r.italic = "i" in fmt
        if "c" in fmt:
            r.font.name = "Consolas"
            r.font.size = Pt(9)
    return p


def bullets(doc, items):
    for it in items:
        rich(doc, it if isinstance(it, list) else [it], style="List Bullet")


def code_block(doc, text, size=7.5):
    p = doc.add_paragraph()
    r = p.add_run(text.strip("\n"))
    r.font.name = "Consolas"
    r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(4)
    return p


def caption(doc, text):
    para(doc, text, italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER)


def picture(doc, path, width_cm=16):
    if Path(path).exists():
        doc.add_picture(str(path), width=Cm(width_cm))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


def cell(m, method, llm, col):
    r = m[(m["method"] == method) & (m["provider"] == llm)]
    return r[col].iloc[0] if len(r) and col in r else None


def table_2x2(doc, label, values, expl=None):
    doc.add_heading(label, level=3)
    if expl:
        para(doc, expl, italic=True, size=9)
    add_table(doc, ["Method \\ LLM"] + LLMS, [[m] + [values[(m, l)] for l in LLMS] for m in METHODS], [4, 4, 4])


def pct(v):
    return "-" if v is None or pd.isna(v) else f"{v:.0%}"


def f2(v):
    return "-" if v is None or pd.isna(v) else f"{v:.2f}"


# ---------------------------------------------------------------- sections
def cover(doc, url, author):
    for _ in range(3):
        doc.add_paragraph()
    para(doc, "ΜΗΥΠ 521 (463) - Advanced Topics in Software Engineering", size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "Academic year 2026-2027, Winter semester", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    para(doc, "BPM-GenAI Assignment", bold=True, size=26, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "Process mining and generative AI on an insurance-claims event log", size=14,
         align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    para(doc, author, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
    para(doc, "Submission: 30/11/2026", size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
    for _ in range(2):
        doc.add_paragraph()
    p = para(doc, "Web link to the system (Steps 3, 4 and 5):", bold=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(url)
    r.bold = True
    r.font.size = Pt(14)
    r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
    para(doc, "The public copy shows the recorded runs of both LLMs (the LLMs run locally with Ollama, which a "
              "public server cannot reach); with Ollama running, the same app makes live calls. "
              "All code-based parts (data, trace facts, scoring) run live in both modes.",
         italic=True, size=9, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def intro(doc, url):
    doc.add_heading("1. Introduction, data and tools", level=1)
    rich(doc, ["Link to the system: ", (url, "b")])
    para(doc, "The log has 100 insurance claims (cases) and 500 events, given as CSV and XES. The two files hold "
              "identical timestamps (checked by code). Columns: CaseID, Activity, Timestamp, User, Cost. There are "
              "5 activities (Register Claim, Verify Documents, Evaluate Claim, Approve Claim, Close Claim), 5 users "
              "(User_A ... User_E) and one claim per day from 2026-09-01 to 2026-12-09.")
    para(doc, "Steps 1 and 2 use only code (Python, pandas, PM4PY), as the brief requires. Steps 3-5 use two LLMs. "
              "Both run locally on the author's PC with Ollama (AMD RX 9070 XT 16 GB GPU), so there are no API keys, "
              "quotas or money costs, and every run can be repeated:")
    add_table(doc, ["Name", "Ollama model", "Base model", "Settings"],
              [["Gemma", "bpm-gemma4", "Google Gemma 4 12B (general model)", "temperature 0, top_k 1, seed 42, "
                                                                            "context 16k, thinking off"],
               ["Qwen", "bpm-qwen", "Alibaba Qwen 2.5 Coder 14B (code model)", "temperature 0, top_k 1, seed 42, "
                                                                               "context 16k"]],
              [2.2, 2.8, 5.5, 6])
    para(doc, "")
    para(doc, "Main design idea for Steps 3-5: the LLM never computes numbers or edits the data itself. It writes "
              "Python code, the application runs that code in a sandbox on the real log (only pandas, numpy, "
              "scikit-learn, datetime and math are allowed; no files, no eval), and shows the code next to the "
              "result. If the code fails, the error and the failing line are sent back to the LLM (up to 3 "
              "retries). This keeps answers grounded in the data and makes hallucinations measurable.")
    add_table(doc, ["File", "Role"], [
        ["step1_timestamp_errors.py, step1_report_docx.py", "Step 1: detect timestamp errors (code only)"],
        ["step2_*_miner.py, step2_compare.py, pm_common.py", "Step 2: alpha / heuristic / inductive miner"],
        ["app.py (Streamlit)", "GUI with tabs for Steps 3, 4, 5 and the Step 6-7 tables"],
        ["assistant.py", "Step 3 questions (LLM writes pandas code), Step 4 trace summaries + number check"],
        ["step5_fix.py", "Step 5 prompts, code generation with retries, scoring"],
        ["llm.py, safe_exec.py", "Ollama client with time/token log; sandbox for generated code"],
        ["step34_run_both.py, step5_run_both.py", "Batch runs of both LLMs (evidence for the report)"],
        ["step67_tables.py, step2_on_corrected.py, build_report.py", "Steps 6-7 tables, re-mining, this report"],
    ], [7, 9.5])


def step1(doc):
    doc.add_heading("2. Step 1 - Timestamp errors (code only)", level=1)
    para(doc, "step1_timestamp_errors.py loads the log with pandas and PM4PY and applies five checks to every "
              "event: (1) missing or unparseable timestamp, (2) timestamp format different from the dominant "
              "format YYYY-MM-DDTHH:MM:SS, (3) day/month swap test, (4) timestamp earlier than the previous event "
              "of the same case in file order, (5) precedence violation against the order followed by most cases "
              "(directly-follows statistics). An event can fail several checks; it is then given one error type.")
    err = pd.read_csv(OUT / "step1_errors.csv", dtype=str, keep_default_na=False)
    ev = err.groupby("row").agg(case=("case", "first"), activity=("activity", "first"),
                                ts_raw=("ts_raw", "first"), checks=("check", lambda s: ", ".join(sorted(set(s)))))
    ev["type"] = [classify(c, t) for c, t in zip(ev["checks"], ev["ts_raw"])]
    ev["n"] = ev["case"].str.extract(r"(\d+)").astype(int)
    ev = ev.sort_values(["type", "n"])
    rows = []
    for t, (name, expl) in TYPES.items():
        g = ev[ev["type"] == t]
        rows.append([t, name, len(g), ", ".join(g["case"].str.replace("Case_", "")), expl])
    add_table(doc, ["Type", "Error", "Events", "Cases", "Explanation"], rows, [1, 3.2, 1.3, 3.5, 8],
              fills=[COLORS[r[0]] for r in rows])
    para(doc, "")
    para(doc, f"Total: {len(ev)} suspicious events in {ev['case'].nunique()} of 100 cases. In all 5 type C cases "
              "Approve Claim is exactly 15 minutes earlier than the Evaluate Claim written before it, which points "
              "to a systematic, injected error. Type D cases are consistent in themselves (file order and time "
              "agree), so from the data alone it cannot be decided whether two timestamps were swapped or the "
              "process really ran in that order; they are reported as candidates. Missing timestamps make PM4PY "
              "drop the event (Case_77 loses Register Claim, so one case starts with Verify Documents).")
    para(doc, "This list of 22 cases is used as the ground truth for scoring the corrections in Steps 5 and 6.")
    doc.add_heading("All detected errors", level=3)
    add_table(doc, ["Case", "Activity", "Timestamp in file", "Checks failed", "Type"],
              [[r.case, r.activity, r.ts_raw or "(empty)", r.checks, r.type] for r in ev.itertuples()],
              [2, 3.2, 3.6, 6.2, 1.2], fills=[COLORS[t] for t in ev["type"]])
    para(doc, "More detail (one explanation per event): output/Step1_Timestamp_Errors.docx.", italic=True, size=9)


def step2(doc):
    doc.add_heading("3. Step 2 - Process discovery: alpha, heuristic and inductive miner", level=1)
    para(doc, "Each miner runs with PM4PY on two versions of the log: RAW (as given; events without a timestamp "
              "cannot be placed and are dropped) and CLEAN (without the 22 cases of Step 1; a reference, not a "
              "correction). Settings: heuristic dependency threshold 0.5, inductive noise threshold 0.")
    var = pd.read_csv(OUT / "step2/variants.csv")
    doc.add_heading("Process variants in the raw log", level=3)
    add_table(doc, ["Variant (ordered by timestamp)", "Cases", "Error types (Step 1)"],
              [[v.variant, v.cases, v.error_types] for v in var.itertuples()], [10, 1.5, 5])
    para(doc, "")
    comp = pd.read_csv(OUT / "step2/comparison.csv", index_col=0)
    doc.add_heading("Metrics", level=3)
    add_table(doc, ["Metric"] + list(comp.columns), [[i] + list(r) for i, r in comp.iterrows()],
              [4.2] + [2.1] * len(comp.columns))
    para(doc, "")
    texts = {
        "alpha": "The alpha miner only uses directly-follows relations and has no noise handling. Approve Claim "
                 "follows Evaluate Claim in most cases but precedes it in the 12 type C/D cases, so it sees both "
                 "orders and models the two activities as parallel. Missing timestamps (type A) add direct "
                 "start -> Verify and Register -> Evaluate links. The net is not a sound workflow net and no raw "
                 "trace fits perfectly; its precision of 1.0 is not meaningful on an unsound net.",
        "heuristic": "The heuristic miner uses frequencies, so the frequent order Evaluate -> Approve keeps a strong "
                     "dependency and the rare reversed order is treated as noise. It adds a silent transition to "
                     "skip Register Claim (Case_77). The net is sound and 84% of the traces fit perfectly; the "
                     "swapped/shifted cases do not.",
        "inductive": "The inductive miner (noise threshold 0) guarantees a sound net that replays every trace "
                     "(fitness 1.0). To do so it makes Register and Verify skippable, Evaluate optional and puts "
                     "Approve and Evaluate in parallel. This over-generalises (precision 0.73): the model allows "
                     "approving a claim without evaluating it.",
    }
    for miner, text in texts.items():
        doc.add_heading(f"{miner.capitalize()} miner", level=2)
        picture(doc, OUT / f"step2/{miner}_raw.png", 16)
        caption(doc, f"{miner.capitalize()} miner, raw log")
        picture(doc, OUT / f"step2/{miner}_clean.png", 13)
        caption(doc, f"{miner.capitalize()} miner, clean log (reference)")
        para(doc, text)
    doc.add_heading("Conclusion of Step 2", level=2)
    bullets(doc, [
        "On the clean log all three miners find the same sequential model Register -> Verify -> Evaluate -> "
        "Approve -> Close with fitness, precision and simplicity 1.0, so all differences come from the errors.",
        "Alpha: most sensitive; one wrong order turns a sequence into concurrency and the net becomes unsound.",
        "Heuristic: most robust; frequency thresholds keep the main flow, at the cost of not fitting the "
        "affected traces.",
        "Inductive: always sound and fitting, but it absorbs the errors into the model (lower precision).",
    ])
    cc = OUT / "step2_corrected/comparison.csv"
    if cc.exists():
        doc.add_heading("Re-mining after the Step 5 corrections", level=2)
        c = pd.read_csv(cc, index_col=0)
        keep = ["variants", "fitness_tbr_perc_fit_traces", "fitness_tbr_avg", "precision", "simplicity", "sound"]
        c = c.loc[keep]
        add_table(doc, ["Metric"] + [x.replace(" (", "\n(") for x in c.columns], [[i] + list(r) for i, r in c.iterrows()],
                  [3.2] + [1.5] * len(c.columns))
        para(doc, "")
        para(doc, "After the LLM-generated corrections the log has 2-3 variants instead of 5. The remaining second "
                  "variant is the 7 type D claims, which no correction changed (the prompt describes only missing, "
                  "hour-only and out-of-order timestamps, and type D is consistent in time). With Gemma's "
                  "corrections the alpha miner now produces a sound net that fits every trace. Qwen's statistical "
                  "correction left one timestamp empty, so one event is still dropped and the alpha net stays unsound.")


def steps34(doc):
    s = pd.read_csv(OUT / "step3_4/summary.csv")
    doc.add_heading("4. Step 3 - Digital assistant (questions -> tables and charts)", level=1)
    para(doc, "Tab \"Step 3\" of the app takes a question in English. The LLM gets the schema of two DataFrames "
              "(events and one row per claim) and replies with pandas/plotly code that assigns a result table, an "
              "optional chart and a one-sentence answer built from computed values. The app runs the code in the "
              "sandbox and shows the table, the chart and the code. With \"Both\" selected the two LLMs answer side "
              "by side. Because the numbers come from executed code, the LLM cannot invent them; a wrong answer can "
              "only come from wrong code, which is visible to the user.")
    q = s[s["step"] == 3]
    add_table(doc, ["Q", "LLM", "OK", "Retries", "Time (s)", "Tokens in/out", "Chart", "Answer"],
              [[r.item, r.provider, "yes" if r.ok else "no", int(r.retries), f"{r.seconds:.1f}",
                f"{int(r.input_tokens)}/{int(r.output_tokens)}", "yes" if r.chart else "no", str(r.answer)[:220]]
               for r in q.itertuples()], [0.8, 1.4, 0.9, 1.2, 1.3, 1.9, 1.1, 8.4])
    from assistant import EXAMPLES_STEP3
    para(doc, "")
    para(doc, "Questions: " + "; ".join(f"Q{i} {x}" for i, x in enumerate(EXAMPLES_STEP3, 1)), italic=True, size=9)
    para(doc, "The brief's example uses User_42 and $500; the log only has User_A ... User_E, so Q1 uses User_A. "
              "Full answers, tables and code of both LLMs: output/step3_4/results.md (also visible in the app).",
         italic=True, size=9)
    doc.add_heading("Correctness of the answers (checked by hand against pandas)", level=3)
    para(doc, "Code that runs is not necessarily right. Each result was compared with an independent pandas "
              "computation:")
    add_table(doc, ["Q", "Gemma", "Qwen"], [
        ["Q1", "Correct for the reading 'claims User_A worked on whose total cost > $400' (61 claims)",
         "Correct for the reading 'claims where User_A's own events cost > $400' (32 claims). The question is "
         "ambiguous; each LLM chose one meaning and the code shows which"],
        ["Q2", "Partly wrong: Evaluate Claim does have the longest mean wait (80.1 min), but '0.27% of the total' "
               "divides a mean by a sum; the true share of Evaluate is 26.2%",
         "Correct: the top 3 by total wait (Close, Evaluate, Verify) are 77.7% of all waiting time"],
        ["Q3", "Correct (same totals per user as pandas)", "Correct (same totals)"],
        ["Q4", "Wrong definition: counts variants in file order (93 / 7) instead of by timestamp (83 / 12 / 3 / 1 / 1), "
               "although the schema says to use variant_by_time", "Same mistake as Gemma"],
        ["Q5", "Correct: mean claim duration per ISO week (e.g. week 36: 5.15 h)",
         "Wrong metric: mean waiting time per event (minutes), not claim duration"],
    ], [1, 7.7, 7.8])
    para(doc, "")
    para(doc, "Score: Gemma 3 correct, 1 partly wrong, 1 wrong; Qwen 3 correct, 2 wrong. None of the wrong answers "
              "contains invented numbers: every number comes from code. The errors are wrong choices of column or "
              "formula, which the user can see in the code shown next to each answer.")

    doc.add_heading("5. Step 4 - Trace summary with enhancement", level=1)
    para(doc, "Tab \"Step 4\" takes a case ID. Code first computes the facts of the trace: each activity with its "
              "user, time and cost, the waiting time before each activity, the total duration and cost, the "
              "bottleneck (longest wait, and how it compares with the median of that step over all claims) and "
              "any data-quality issue from Step 1. The LLM only receives these facts and writes the narrative. "
              "Afterwards every number in the text is compared with the facts; numbers that are not found are "
              "shown as possible hallucinations.")
    t = s[s["step"] == 4]
    for case, g in t.groupby("item", sort=False):
        doc.add_heading(case, level=3)
        for r in g.itertuples():
            nums = f"{int(r.numbers_verified)}/{int(r.numbers)}" if pd.notna(r.numbers) else "-"
            rich(doc, [(f"{r.provider}", "b"), f" ({r.seconds:.1f} s, {int(r.input_tokens)}+{int(r.output_tokens)} "
                                               f"tokens, numbers verified {nums}): ", (str(r.answer), "i")])
    para(doc, "Case_1 is a normal claim, Case_5 has a shifted timestamp (type C), Case_13 a truncated one (type B) "
              "and Case_77 a missing one (type A), so the summaries also show how each LLM reports data-quality "
              "issues.", italic=True, size=9)
    para(doc, "In all 8 summaries every number was found in the facts (no hallucinated numbers), and both LLMs "
              "mention the data-quality issue of Cases 5, 13 and 77. Gemma names every user in order and quotes the "
              "benchmark it compares with; Qwen is shorter and converts units (for example 81 min as 1.35 h). "
              "Both follow the enhancement idea of the brief: waiting times, cost against the average claim, and "
              "the bottleneck stage.")


def step5(doc, m):
    doc.add_heading("6. Step 5 - Correcting the timestamps with two LLMs and two methods", level=1)
    doc.add_heading("6.1 Short literature review and choice of methods", level=2)
    para(doc, "Event-log quality is a known obstacle for process mining. Suriadi et al. (2017) collect recurring "
              "imperfection patterns of real logs, several of which concern timestamps (for example wrong or "
              "imprecise times entered by people, or timestamps at a coarser granularity than the event). Fischer "
              "et al. (2020) assess timestamp quality along accuracy, completeness, consistency and uniqueness. Our "
              "error types fit this frame: type A is a completeness problem, type B an accuracy/precision problem "
              "(hour only) and types C/D are consistency problems (order against the process). Dixit et al. (2018) "
              "detect ordering imperfections with timestamp-based indicators and repair them using domain "
              "knowledge of the expected order, which is the same idea as giving the normative order to the LLM.")
    rich(doc, [("Statistical method. ", "b"),
               "Rogge-Solti et al. (2013) repair missing events by estimating their time from the duration "
               "distributions of the process model (stochastic Petri nets with Bayesian networks). We use a simple "
               "version of this idea: for each pair of consecutive activities the typical waiting time is estimated "
               "from the valid events, and a wrong timestamp is rebuilt from its valid neighbours in the same claim. "
               "The median is used instead of the mean because the errors themselves create outliers (negative or "
               "very long waits), and the median is robust to them (Leys et al., 2013). Advantages: transparent, "
               "needs very little data, no training, easy to check by hand."])
    rich(doc, [("Machine-learning method. ", "b"),
               "Predicting times from the features of an event is the core task of predictive process monitoring; "
               "the survey of Verenich et al. (2019) compares many such methods and finds that regression on "
               "features of the case and its events (activity, resource, time features), often with tree "
               "ensembles, is a strong and practical baseline. We therefore ask the LLM to train one scikit-learn "
               "regressor (random forest, Breiman 2001; gradient boosting, Friedman 2001; linear or k-NN) that "
               "predicts the waiting time of an event from activity, user, cost, hour and weekday, and to rebuild "
               "a wrong timestamp as previous valid timestamp + predicted wait. Advantage: can use more context "
               "than one median per transition. Risk: with only ~480 valid events and weak features it can overfit "
               "or extrapolate badly."])
    doc.add_heading("6.2 Set-up", level=2)
    bullets(doc, [
        "Each LLM gets the same system prompt (schema, normative order, the three kinds of errors, rules) and one "
        "of two method prompts. It is NOT told which events are wrong: its code must detect and correct them. "
        "The prompts are in Appendix A.",
        "Output contract: a copy of the 500 events with is_error and timestamp_fixed (never empty), and a short "
        "summary built from computed values.",
        "Tab \"Step 5\" of the app runs this live for any LLM/method; the batch step5_run_both.py produced the "
        "results below (generated code in output/step5/*.py, corrected logs in output/step5/*_corrected.csv).",
        "Scoring on the real log: claim-level detection against the 22 claims of Step 1, and the share of claims "
        "in normative order after the fix.",
        "Scoring on synthetic errors (the correction itself): the same generated code runs on 5 copies of the "
        "log where 20 errors (5 of each type A-D) were injected into error-free claims, so the true timestamps "
        "are known: event-level precision/recall/F1, absolute error of the repaired time (MAE), share within 60 "
        "minutes, order restored.",
        "Hand-written reference (not an LLM, sanity check): real F1 0.81, synthetic F1 0.89, MAE 44 min.",
    ])
    doc.add_heading("6.3 Results", level=2)
    rows = []
    for meth in METHODS:
        for llm in LLMS:
            ok = bool(cell(m, meth, llm, "ok"))
            rows.append([f"{llm} / {meth}", "yes" if ok else "no", int(cell(m, meth, llm, "retries")),
                         f2(cell(m, meth, llm, "real_f1")), pct(cell(m, meth, llm, "real_cases_in_order")),
                         f2(cell(m, meth, llm, "syn_f1")),
                         "-" if not ok else f"{cell(m, meth, llm, 'syn_mae_min'):,.0f}",
                         "-" if not ok else f"{cell(m, meth, llm, 'syn_median_ae_min'):,.0f}",
                         (str(cell(m, meth, llm, "answer")) if ok else "Failed: " + str(cell(m, meth, llm, "error")))[:200]])
    add_table(doc, ["LLM / method", "Code ran", "Retries", "F1 real", "Claims in order", "F1 synth.",
                    "MAE (min)", "Median AE (min)", "LLM summary / error"], rows,
              [2.6, 1.2, 1.2, 1.1, 1.4, 1.2, 1.3, 1.4, 6.6])
    para(doc, "")
    doc.add_heading("Observations", level=3)
    bullets(doc, [
        "Gemma / Statistical worked on the first attempt and matches the hand-written reference: it detects all "
        "missing, hour-only and shifted (A, B, C) errors with no false positives (precision 1.0), and its repairs "
        "are typically about half an hour from the true time. It misses the 7 type D claims (recall 0.68): those "
        "are consistent in time, so a rule based on 'earlier than the previous activity' cannot see them.",
        "Qwen / Statistical also worked first time, but its detection is weaker (recall 0.41): it did not treat "
        "hour-only timestamps as errors (0 of 5), and it left the missing Register Claim of Case_77 empty, breaking "
        "the output contract. "
        "Its summary says 'Corrected 9 events across 100 claims', while it corrected 9 claims: a wrong statement "
        "about its own result (hallucination).",
        "Gemma / ML needed 2 retries. Its detection is identical to its statistical version (same rules), but the "
        "random-forest repairs are much worse on average (MAE about 36 hours). The cause is one case: when the "
        "missing event is the first of its claim (Register Claim) there is no previous timestamp, and the code "
        "takes the anchor from another claim, so the repaired time lands on 13 September, days or weeks away. "
        "Its median error (40 min) is close to the statistical one: most repairs are fine, a few are very wrong.",
        "Qwen / ML failed after 3 retries: first it trained on rows with missing targets (NaN), then on mismatched "
        "feature columns, and finally it overwrote the events table with only the feature columns and crashed "
        "(KeyError 'timestamp'). Each retry fixed one problem and introduced another.",
        "Environment note: with pandas 3 the first runs failed for both LLMs when writing nanosecond timestamps "
        "into a microsecond column; the log is now loaded with nanosecond precision (the pandas 2 default the "
        "models were trained on), the same for all four runs. The prompts were not changed between runs.",
    ])


def step6(doc, m):
    doc.add_heading("7. Step 6 - Error tables (2x2 per metric)", level=1)
    para(doc, "Rows: correction method (Solution A = Statistical, Solution B = ML). Columns: Model A = Gemma, "
              "Model B = Qwen. '-' means the code of that combination never produced a valid output, so the "
              "metric cannot be computed (it is counted in the hallucination / invalid-output rate instead).")
    long = pd.read_csv(OUT / "step6_7/step6_long.csv", dtype=str)
    expl = {
        "Accuracy (real log)": "Claim-level detection against the 22 Step 1 claims: (TP + TN) / 100.",
        "Precision (real log)": "Share of the claims the code changed that are in the Step 1 list.",
        "Recall (real log)": "Share of the 22 Step 1 claims that the code found.",
        "Claims in normative order after fix": "Correctness: claims whose corrected timestamps follow the "
                                               "normative order.",
        "Accuracy (synthetic)": "Event level, 5 synthetic logs with 20 known errors each.",
        "MAE of corrected timestamps (min)": "Mean absolute difference between the corrected and the true "
                                             "timestamp (synthetic logs).",
        "Hallucination rate": "Failed checks / all checks per run: no empty timestamps left (1), no timestamp "
                              "changed without being flagged (1), the code runs on each of the 5 synthetic logs (5), "
                              "every number above 10 in the LLM's own summary matches its output. A run whose code "
                              "never worked counts as 100%.",
    }
    for metric, g in long.groupby("metric", sort=False):
        vals = {(r.method, r.llm): r.value for r in g.itertuples()}
        table_2x2(doc, metric, vals, expl.get(metric))
    doc.add_heading("Mean absolute error per error type, synthetic logs (minutes)", level=3)
    cols = ["syn_mae_A", "syn_mae_B", "syn_mae_C", "syn_mae_D"]
    add_table(doc, ["LLM / method", "A missing", "B hour only", "C shifted", "D swapped"],
              [[f"{r.provider} / {r.method}"] + ["-" if pd.isna(getattr(r, c)) else f"{getattr(r, c):,.0f}" for c in cols]
               for r in m.sort_values(["method", "provider"], ascending=[False, True]).itertuples()],
              [4, 3, 3, 3, 3])
    para(doc, "")
    para(doc, "Summary: the method matters less than the model for detection (Gemma's two solutions detect the same "
              "events), but it matters a lot for the correction itself: the statistical method gives small, stable "
              "errors, while the ML method of Gemma has a few very large errors on missing timestamps. Gemma is "
              "better than Qwen on every quality metric, and Qwen could not produce a working ML solution.")
    para(doc, "Limit of the automatic hallucination check: it compares numbers above 10 with the counts of the "
              "LLM's own output, so it does not catch Qwen's statistical summary 'Corrected 9 events across 100 "
              "claims' (100 is the number of claims in the log, but only 9 were corrected). Counted by hand, Qwen's "
              "statistical run has 2 failed checks out of 8 (25%), not 1 (12.5%).")


def step7(doc, m):
    doc.add_heading("8. Step 7 - Time and cost", level=1)
    para(doc, "Both LLMs run locally, so the money cost is $0 and cost is measured in tokens. LLM time is the "
              "response time of all attempts (including retries), without the time to load the model into the GPU, "
              "which is listed separately below. The run time of the generated correction code is measured "
              "on the real log (mean of the synthetic runs).")
    long = pd.read_csv(OUT / "step6_7/step7_long.csv", dtype=str)
    for metric, g in long.groupby("metric", sort=False):
        table_2x2(doc, metric, {(r.method, r.llm): r.value for r in g.itertuples()})
    u = OUT / "llm_usage.csv"
    if u.exists():
        usage = pd.read_csv(u)
        usage["group"] = usage["step"].astype(str).str.split("-").str[0].map(
            {"3": "Step 3", "4": "Step 4", "5": "Step 5"}).fillna("other")
        g = usage.groupby(["group", "provider"]).agg(calls=("seconds", "size"), seconds=("seconds", "sum"),
                                                     mean_s=("seconds", "mean"), load_s=("load_seconds", "mean"),
                                                     tin=("input_tokens", "sum"), tout=("output_tokens", "sum"))
        doc.add_heading("All LLM calls of the final runs, per step", level=3)
        add_table(doc, ["Step", "LLM", "Calls", "Total s", "Mean s / call", "Mean load s", "Input tokens",
                        "Output tokens"],
                  [[i[0], i[1], int(r.calls), f"{r.seconds:.1f}", f"{r.mean_s:.1f}", f"{r.load_s:.1f}",
                    f"{int(r.tin):,}", f"{int(r.tout):,}"] for i, r in g.iterrows()],
                  [1.6, 1.6, 1.3, 1.7, 2.2, 2, 2.4, 2.4])
        para(doc, "")
    sec = {(me, l): cell(m, me, l, "llm_seconds") for me in METHODS for l in LLMS}
    para(doc, "Observations: the statistical prompts are answered in about 15-18 s with one call. The ML runs "
              f"needed retries, so they cost 5-8 times more tokens and {sec[('ML','Gemma')]:.0f}-"
              f"{sec[('ML','Qwen')]:.0f} s; every retry resends the whole conversation, so input tokens grow with "
              "each attempt. Qwen writes shorter replies (fewer output tokens) but is slightly slower per call in "
              "Steps 3-4 (5.4 s against 4.1 s for a question; it is the larger model, 14B against 12B), and Gemma "
              "needs fewer attempts overall. A Step 3 answer or Step 4 summary costs about 4-5 s and 700-1,100 "
              "tokens with either model. The generated correction code itself runs in well under 0.1 s for "
              "both methods; training the random forest is not a cost factor at this data size. Loading a model "
              "into the GPU takes about 7-8 s; the two models do not fit in 16 GB together, so they are unloaded "
              "in turn.")


def conclusions(doc):
    doc.add_heading("9. Conclusions and limitations", level=1)
    bullets(doc, [
        "The log contains 22 timestamp errors of four types; code finds all of them, and they explain every "
        "difference between the models of the three miners.",
        "Letting the LLM write code instead of answering directly keeps the numbers grounded in the data and "
        "makes errors visible and measurable (code shown, numbers verified, corrections scored).",
        "For timestamp repair on a small log, the simple statistical method is as good as or better than ML: "
        "same detection, much smaller worst-case error, fewer tokens and no retries.",
        "Gemma 4 12B was more reliable than Qwen 2.5 Coder 14B in this task, although Qwen is code-specialised.",
        "Limitations: one run per combination (temperature 0, fixed seed, so runs repeat); 100 claims only; type "
        "D cases cannot be classified as errors from the data alone; the synthetic errors imitate the real ones, "
        "so scores on other kinds of errors may differ.",
    ])
    doc.add_heading("How to run", level=2)
    code_block(doc, """pip install -r requirements.txt
ollama create bpm-gemma4 -f models/gemma.Modelfile
ollama create bpm-qwen   -f models/qwen.Modelfile
python step1_timestamp_errors.py --csv insurance_claims_log.csv
python step2_alpha_miner.py; python step2_heuristic_miner.py; python step2_inductive_miner.py; python step2_compare.py
python -m streamlit run app.py          # GUI for Steps 3, 4, 5 (+ Step 6-7 tables)
python step34_run_both.py; python step5_run_both.py; python step67_tables.py; python build_report.py --url ...""", 8)


def references(doc):
    doc.add_heading("References", level=1)
    for r in REFERENCES:
        para(doc, r, size=10)


def appendix(doc):
    doc.add_heading("Appendix A - Step 5 prompts", level=1)
    para(doc, "System prompt (both LLMs, both methods):", bold=True)
    code_block(doc, SYSTEM_STEP5)
    for k, v in METHOD_PROMPTS.items():
        para(doc, f"Method prompt - {k}:", bold=True)
        code_block(doc, v)
    f = OUT / "step5/Gemma_Statistical.py"
    if f.exists():
        doc.add_heading("Appendix B - Code generated by Gemma (statistical method)", level=1)
        code_block(doc, f.read_text(encoding="utf-8"), 7)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="[PUBLIC LINK - to be added]")
    ap.add_argument("--author", default="[Student name - Student ID]")
    ap.add_argument("--out", default=str(OUT / "BPM_GenAI_Report.docx"))
    args = ap.parse_args()

    m = pd.read_csv(OUT / "step5/metrics.csv")
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(11)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)
    cover(doc, args.url, args.author)
    intro(doc, args.url)
    step1(doc)
    step2(doc)
    steps34(doc)
    step5(doc, m)
    step6(doc, m)
    step7(doc, m)
    conclusions(doc)
    references(doc)
    appendix(doc)
    doc.save(args.out)
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
