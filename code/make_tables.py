#!/usr/bin/env python3
"""Generate LaTeX tables for the WSDM 2027 paper from analysis CSVs.

Usage:  python make_tables.py [DATA_DIR] [OUT_DIR]
Defaults: DATA_DIR = Drive folder or local dir with the CSVs; OUT_DIR = ./tables
Reads:  item_parameters_2d.csv, latent_regression_2d.csv, market_sim.csv,
        factor_scores.csv, model_comparison.csv, [bootstrap_ci.csv if present]
Writes: tables/tab_items.tex, tab_regression.tex, tab_market.tex,
        tab_descriptives.tex, tab_comparison.tex
Re-run whenever an analysis CSV changes; main.tex \\input{}s these files.
"""
import sys, os, re
import pandas as pd
import numpy as np

DATA = sys.argv[1] if len(sys.argv) > 1 else "."
OUT  = sys.argv[2] if len(sys.argv) > 2 else "tables"
os.makedirs(OUT, exist_ok=True)

ITEM_LABELS = {
    "Y1": "First reaction to concept",
    "Y2": "Attitude to agent configuration",
    "Y3": "Deploy own agent",
    "Y4": "Engage counterpart's agent",
    "Y5": "Agent--agent pre-conversation",
    "Y6": "Human--agent group chat",
    "Y7": "Overall value rating (1--10)",
}
COV_LABELS = {
    "female": "Female", "age": "Age band", "tenure": "Platform tenure",
    "match_enough": "Match volume", "conv": "Match$\\to$conversation rate",
    "neg_emo": "Negative affect (stalled matches)", "lang_en": "Language: EN",
}


def wrap_tab(colspec, header, body):
    h = (header + " \\\\\n\\midrule\n") if header else ""
    return ("\\begin{tabular}{" + colspec + "}\n\\toprule\n" + h + body.rstrip() + "\n\\bottomrule\n\\end{tabular}\n")

def w(name, body):
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        f.write(body)
    print("wrote", path)

# ---------- 1. item parameters ----------
it = pd.read_csv(os.path.join(DATA, "item_parameters_2d.csv"))
def parse_thr(s):
    s = str(s).replace("np.float64", "")
    return [float(x) for x in re.findall(r"-?\d+\.\d+|-?\d+(?![\d.])", s)]
MAXB = 4
rows = []
for _, r in it.iterrows():
    b = parse_thr(r["thresholds"])
    cells = [f"${x:.2f}$" for x in b] + ["---"] * (MAXB - len(b))
    rows.append(f"{r['item']} & {'S' if r['dimension']=='send' else 'R'} & {r['a']:.2f} & " + " & ".join(cells) + " \\\\")
w("tab_items.tex", wrap_tab("lcrrrrr",
    "Item & Dim. & $a$ & $b_1$ & $b_2$ & $b_3$ & $b_4$", "\n".join(rows)))

# ---------- 2. latent regression (+ bootstrap CI when available) ----------
lr = pd.read_csv(os.path.join(DATA, "latent_regression_2d.csv"), index_col=0)
boot_path = os.path.join(DATA, "bootstrap_ci.csv")
boot = pd.read_csv(boot_path, index_col=0) if os.path.exists(boot_path) else None
def ci_key(cov, side):
    base = cov
    return f"beta_{base}_{side}"
def ci_str(key):
    if boot is not None and key in boot.index:
        return f" [{boot.loc[key,'lo95']:.2f}, {boot.loc[key,'hi95']:.2f}]"
    return ""
rows = []
for cov in lr.index:
    bs, br = lr.loc[cov, "beta_send"], lr.loc[cov, "beta_receive"]
    cs = ci_str(ci_key(cov,"send")); cr = ci_str(ci_key(cov,"recv"))
    rows.append(f"{COV_LABELS.get(cov, cov)} & ${bs:+.2f}${cs} & ${br:+.2f}${cr} \\\\")
w("tab_regression.tex", wrap_tab("lrr", "Covariate & $\\beta_{\\mathrm{send}}$ & $\\beta_{\\mathrm{recv}}$", "\n".join(rows)))

# ---------- 3. market simulation ----------
ms = pd.read_csv(os.path.join(DATA, "market_sim.csv"))
SCEN = {"baseline": "Baseline (unconstrained)",
        "male->female": "Male $\\to$ female contacts",
        "female->male": "Female $\\to$ male contacts",
        "reciprocity gate": "Reciprocity gate",
        "routing top 10%": "Routing: top 10\\% receivers",
        "routing top 25%": "Routing: top 25\\% receivers",
        "routing top 50%": "Routing: top 50\\% receivers",
        "routing top 75%": "Routing: top 75\\% receivers"}
piv = ms.pivot_table(index="scenario", columns="propensity",
                     values=["viable_dyad_rate", "engagement_per_contact"])
order = [s for s in SCEN if s in piv.index]
rows = []
for s in order:
    v_s = piv.loc[s, ("viable_dyad_rate", "strict")]
    e_s = piv.loc[s, ("engagement_per_contact", "strict")]
    v_o = piv.loc[s, ("viable_dyad_rate", "soft")]
    e_o = piv.loc[s, ("engagement_per_contact", "soft")]
    rows.append(f"{SCEN[s]} & {v_s:.3f} & {e_s:.3f} & {v_o:.3f} & {e_o:.3f} \\\\")
w("tab_market.tex", wrap_tab("lrrrr", " & \\multicolumn{2}{c}{Strict} & \\multicolumn{2}{c}{Soft} \\\\\n\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\nScenario & Vol. & Qual. & Vol. & Qual.", "\n".join(rows)))

# ---------- 4. descriptives ----------
fs = pd.read_csv(os.path.join(DATA, "factor_scores.csv"))
n = len(fs)
def pct(mask): return f"{100*mask.mean():.1f}\\%"
AGE = {0:"18--24",1:"25--34",2:"35--44",3:"45+"}
TEN = {0:"$<$1 month",1:"Several months",2:"$>$1 year"}
rows = [f"Female & {pct(fs['female']==1)} \\\\"]
for k,v in AGE.items(): rows.append(f"Age {v} & {pct(fs['age']==k)} \\\\")
for k,v in TEN.items(): rows.append(f"Tenure: {v} & {pct(fs['tenure']==k)} \\\\")
rows.append(f"EN-language instrument & {pct(fs['lang_en']==1)} \\\\")
w("tab_descriptives.tex", wrap_tab("lr", "", "\n".join(rows)))

# ---------- 5. model comparison ----------
mc = pd.read_csv(os.path.join(DATA, "model_comparison.csv"))
rows = []
for _, r in mc.iterrows():
    b = f"{r['BIC']:,.1f}"
    if r['BIC'] == mc['BIC'].min(): b = f"\\textbf{{{b}}}"
    rows.append(f"{r['model']} & {r['neg_logL']:,.1f} & {int(r['params'])} & {b} \\\\")
w("tab_comparison.tex", wrap_tab("lrrr", "Model & $-\\log L$ & Params & BIC", "\n".join(rows)))

print("done.")
