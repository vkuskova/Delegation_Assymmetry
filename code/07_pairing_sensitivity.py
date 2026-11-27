#!/usr/bin/env python3
"""
07_pairing_sensitivity.py

Sensitivity of the stated-preference market counterfactuals to the
random-pairing assumption (reviewer request, WSDM '27 camera-ready).

The paper's baseline treats sender and receiver as independent draws from the
population, so the viable-dyad rate factorizes:
    V = E[p_dep] * E[p_eng],
and engagement per agent contact is the receiver-side mean, Q = E[p_eng].

Here we induce rank correlation between the sender's deployment propensity and
the receiver's engagement propensity through a Gaussian copula with parameter
rho, which covers assortative pairing (receptive users meet receptive users,
rho > 0) and disassortative pairing (rho < 0). Under correlated pairing,
    V(rho) = E[p_dep_i * p_eng_j]                       (volume)
    Q(rho) = E[p_dep_i * p_eng_j] / E[p_dep_i]          (engagement per contact)
Q is now the engagement rate among contacts actually made, which weights
receivers by their senders' deployment propensity; at rho = 0 it reduces to
E[p_eng].

Optionally (if instrument_b_agents.csv with a gender column is supplied), the
script also reports a gender-structured market in which every directed dyad is
cross-gender, with and without the copula correlation.

Usage:
    python3 07_pairing_sensitivity.py DATA_DIR OUT_DIR [--seed 11] [--n 4000000]

Inputs (from the public deposit):
    DATA_DIR/derived_scores.csv      resp_id, theta_send, theta_recv,
                                     p_deploy_{strict,soft}, p_engage_{strict,soft}
    DATA_DIR/instrument_b_agents.csv (optional) resp_id, gender

Outputs:
    OUT_DIR/pairing_sensitivity.csv
    OUT_DIR/pairing_sensitivity.tex   (booktabs rows for the paper)
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

RHOS = [-0.6, -0.3, 0.0, 0.3, 0.6]


def empirical_quantile(sorted_vals, u):
    """Map uniforms u in (0,1) to the empirical quantile function of sorted_vals."""
    n = len(sorted_vals)
    idx = np.minimum((u * n).astype(int), n - 1)
    return sorted_vals[idx]


def copula_moments(p_dep, p_eng, rho, n, rng):
    """E[p_dep_i p_eng_j] under a Gaussian copula with correlation rho on ranks."""
    z1 = rng.standard_normal(n)
    z2 = rho * z1 + np.sqrt(1.0 - rho ** 2) * rng.standard_normal(n)
    u1 = _ndtr(z1)
    u2 = _ndtr(z2)
    a = empirical_quantile(np.sort(p_dep), u1)
    b = empirical_quantile(np.sort(p_eng), u2)
    return float(np.mean(a * b))


def _ndtr(z):
    """Standard normal CDF; scipy if available, otherwise math.erf vectorised."""
    try:
        from scipy.special import ndtr
        return ndtr(z)
    except ImportError:  # pragma: no cover
        import math
        return np.vectorize(lambda x: 0.5 * (1.0 + math.erf(x / math.sqrt(2.0))))(z)


def analyse(p_dep, p_eng, n, rng):
    rows = []
    mean_dep = float(np.mean(p_dep))
    for rho in RHOS:
        if rho == 0.0:
            m = mean_dep * float(np.mean(p_eng))  # exact under independence
        else:
            m = copula_moments(p_dep, p_eng, rho, n, rng)
        rows.append(dict(rho=rho, V=m, Q=m / mean_dep))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--n", type=int, default=4_000_000)
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    d = pd.read_csv(os.path.join(args.data_dir, "derived_scores.csv"))
    out = []
    for op in ("strict", "soft"):
        p_dep = d[f"p_deploy_{op}"].to_numpy()
        p_eng = d[f"p_engage_{op}"].to_numpy()
        for r in analyse(p_dep, p_eng, args.n, rng):
            out.append(dict(market="population", operationalization=op, **r))

    # Optional gender-structured market (all directed dyads cross-gender)
    gpath = os.path.join(args.data_dir, "instrument_b_agents.csv")
    if os.path.exists(gpath):
        g = pd.read_csv(gpath)
        gcol = next((c for c in g.columns if c.lower() in ("female", "gender", "sex")), None)
        if gcol is not None and "resp_id" in g.columns:
            dg = d.merge(g[["resp_id", gcol]], on="resp_id", how="inner")
            if gcol.lower() == "female":  # numeric indicator in the release
                is_f = dg[gcol] == 1
                is_m = dg[gcol] == 0
            else:  # verbatim labels (EN or RU forms)
                vals = dg[gcol].astype(str).str.lower()
                is_f = vals.str.startswith(("f", "w", "ж"))
                is_m = vals.str.startswith(("m", "м"))
            print(f"cross-gender market: {int(is_f.sum())} women, {int(is_m.sum())} men "
                  f"among {len(dg)} linked complete cases", file=sys.stderr)
            for op in ("strict", "soft"):
                pd_f = dg.loc[is_f, f"p_deploy_{op}"].to_numpy()
                pe_f = dg.loc[is_f, f"p_engage_{op}"].to_numpy()
                pd_m = dg.loc[is_m, f"p_deploy_{op}"].to_numpy()
                pe_m = dg.loc[is_m, f"p_engage_{op}"].to_numpy()
                # directed dyads: M->F and F->M, each half of cross-gender traffic
                for rho in RHOS:
                    if rho == 0.0:
                        mf = pd_m.mean() * pe_f.mean()
                        fm = pd_f.mean() * pe_m.mean()
                    else:
                        mf = copula_moments(pd_m, pe_f, rho, args.n // 2, rng)
                        fm = copula_moments(pd_f, pe_m, rho, args.n // 2, rng)
                    V = 0.5 * (mf + fm)
                    Q = (mf + fm) / (pd_m.mean() + pd_f.mean())
                    out.append(dict(market="cross-gender", operationalization=op,
                                    rho=rho, V=V, Q=Q, V_MtoF=mf, V_FtoM=fm,
                                    Q_MtoF=mf / pd_m.mean(), Q_FtoM=fm / pd_f.mean()))
        else:
            print("instrument_b_agents.csv found but no gender/resp_id column; "
                  "skipping cross-gender market", file=sys.stderr)

    res = pd.DataFrame(out)
    res.to_csv(os.path.join(args.out_dir, "pairing_sensitivity.csv"), index=False)

    # LaTeX rows: one line per rho, strict/soft for V and Q, population market
    pop = res[res.market == "population"].pivot(index="rho", columns="operationalization",
                                                values=["V", "Q"])
    lines = []
    for rho in RHOS:
        lines.append(
            f"${rho:+.1f}$ & {100*pop.loc[rho,('V','strict')]:.1f}\\% & "
            f"{100*pop.loc[rho,('V','soft')]:.1f}\\% & "
            f"{100*pop.loc[rho,('Q','strict')]:.1f}\\% & "
            f"{100*pop.loc[rho,('Q','soft')]:.1f}\\% \\\\"
        )
    with open(os.path.join(args.out_dir, "pairing_sensitivity.tex"), "w") as f:
        f.write("\n".join(lines) + "\n")

    pd.set_option("display.width", 160)
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
