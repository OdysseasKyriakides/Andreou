"""
Step 2 again, on the logs corrected in Step 5: do the three miners now find the normative process?

For each corrected log written by step5_run_both.py (output/step5/<LLM>_<method>_corrected.csv)
the alpha, heuristic and inductive miners run with the same settings as in Step 2.

Usage:   python step2_on_corrected.py
Outputs: output/step2_corrected/<log>_<miner>.png, comparison.csv
"""
from pathlib import Path

import pandas as pd
import pm4py

from pm_common import evaluate  # also puts Graphviz on PATH

SRC = Path("output/step5")
OUT = Path("output/step2_corrected")
MINERS = {
    "alpha": lambda log: pm4py.discover_petri_net_alpha(log),
    "heuristic": lambda log: pm4py.discover_petri_net_heuristics(log, dependency_threshold=0.5),
    "inductive": lambda log: pm4py.discover_petri_net_inductive(log, noise_threshold=0.0),
}


def load_corrected(path):
    df = pd.read_csv(path, dtype={"CaseID": str})
    df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    df = df.dropna(subset=["Timestamp"])
    return pm4py.format_dataframe(df, case_id="CaseID", activity_key="Activity", timestamp_key="Timestamp")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for f in sorted(SRC.glob("*_corrected.csv")):
        name = f.stem.replace("_corrected", "")
        log = load_corrected(f)
        for miner, discover in MINERS.items():
            net, im, fm = discover(log)
            try:
                pm4py.save_vis_petri_net(net, im, fm, str(OUT / f"{name}_{miner}.png"), rankdir="LR")
            except Exception as e:  # Graphviz not installed: metrics are still computed
                print(f"  (no picture: {type(e).__name__})")
            rows[f"{miner} ({name})"] = evaluate(log, net, im, fm)
            print(f"[{name} | {miner}] fitness {rows[f'{miner} ({name})']['fitness_tbr_avg']}, "
                  f"precision {rows[f'{miner} ({name})']['precision']}, "
                  f"variants {rows[f'{miner} ({name})']['variants']}")
    comp = pd.DataFrame(rows)
    comp.to_csv(OUT / "comparison.csv")
    print(comp.to_string())


if __name__ == "__main__":
    main()
