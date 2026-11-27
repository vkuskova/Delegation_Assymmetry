# Delegation Asymmetry in Agentic Recommender Systems — Reproducibility Bundle

Data, code, and results for the paper *"Delegation Asymmetry in Agentic
Recommender Systems: Measuring Two-Sided Receptivity in Online Dating"*,
Proceedings of the Twentieth ACM International Conference on Web Search and
Data Mining (WSDM '27), February 15–19, 2027, Hong Kong.
Paper DOI: 10.1145/3862322.3863517. Dataset DOI: 10.5281/zenodo.21971273.
The surveys were fielded on the dating platform Fledge.Love (Fleamily, Inc.),
named here with the platform's permission.

## Contents

```
data/       Anonymized survey data (analysis dataset of record) + audit log
code/       Analysis notebooks + release pipeline + table generator
            + pairing-structure sensitivity script (camera-ready addition)
results/    Canonical output CSVs (regenerable from data/ via code/)
CODEBOOK.md Full variable documentation, coding maps, anonymization details
LICENSE-DATA (CC BY 4.0)   LICENSE-CODE (MIT)
CHECKSUMS.sha256
```

## Data
Two unlinked survey samples from active users of the platform:
- **Instrument B** (`instrument_b_agents.csv`, N = 2,617; RU + EN forms,
  Nov–Dec 2025): seven ordinal items on receptivity to autonomous
  conversational agents, spanning both roles (deploying one's own agent;
  being on the receiving end of someone else's), plus six ordinal covariates.
- **Instrument A** (`instrument_a_genfeatures.csv`, N = 2,894; Mar–Apr 2026):
  interest in three passive generative-AI features.
- **Derived** (`derived_scores.csv`, N = 2,499 complete cases): EAP factor
  scores and model-implied endorsement propensities.

Anonymization: contact info dropped unread; free text removed; timestamps
coarsened to ISO week; k ≥ 5 audit on gender × age band × language (one cell
locally recoded — see `data/anonymization_audit.json`); rows shuffled with
opaque ids. **The released files are the analysis dataset of record**: every
number, table, and figure in the paper reproduces exactly from this bundle.
The data files are unchanged from the version analyzed in the submitted
manuscript; the camera-ready revision added code and results only (item 4
below).

## Reproducing the paper
Run the notebooks in order (Google Colab or local Jupyter; each installs its
own dependencies — `autograd`, `scikit-learn`, `pandas`, `matplotlib`).
Point `BASE` at the directory containing `data/*.csv`.

1. `code/wsdm_grm_market.ipynb` — 1D/2D graded response models with latent
   regression (marginal ML, Gauss–Hermite quadrature, autograd gradients);
   EAP scores; endorsement propensities; random-pairing market
   counterfactuals; Figures 1–2.
2. `code/wsdm_robustness.ipynb` — item-level DIF (language, gender), partial
   invariance, coding sensitivity, 200-replicate nonparametric bootstrap
   (reduced-quadrature replicates, intervals recentered on full-precision
   estimates; canonical seed scheme documented in the cell).
3. `code/wsdm_validation.ipynb` — paired Y3/Y4 model-free asymmetry evidence;
   1D-model threshold gap; LCA diagnostics (BIC trajectory, entropy, restart
   stability, K=4→K=5 mapping); leave-Y4-out five-fold cross-validated
   routing validation; predictive baselines.
4. `code/07_pairing_sensitivity.py` — sensitivity of the market
   counterfactuals to the random-pairing assumption (added at camera-ready in
   response to reviewer feedback). The paper's baseline draws sender and
   receiver independently, so the viable-dyad rate factorizes as
   E[p_dep] · E[p_eng]. This script induces rank correlation ρ between a
   sender's deployment propensity and the receiver's engagement propensity
   through a Gaussian copula (ρ ∈ {−0.6, −0.3, 0, 0.3, 0.6}; ρ > 0 is
   assortative pairing, ρ < 0 disassortative) and recomputes the viable-dyad
   rate V(ρ) = E[p_dep,i · p_eng,j] and engagement per agent contact
   Q(ρ) = V(ρ) / E[p_dep], the engagement rate among contacts actually made.
   At ρ = 0 both reduce exactly to the paper's baseline (4.4% / 12.8% and
   11.6% / 25.6%, strict / soft). If `instrument_b_agents.csv` is present in
   the data directory, the script also reports a gender-structured market in
   which every directed dyad is cross-gender. Monte Carlo with 4,000,000
   dyads per cell, seed 11 (`--seed`, `--n` to change). Inputs:
   `data/derived_scores.csv` (and optionally `data/instrument_b_agents.csv`).
   Outputs: `results/pairing_sensitivity.csv` and
   `results/pairing_sensitivity.tex` (the rows of the paper's
   pairing-sensitivity table). Dependencies: `numpy`, `pandas`, and `scipy`
   (optional; falls back to `math.erf`). Usage:

   ```
   python3 code/07_pairing_sensitivity.py data results
   ```

`code/build_release.py` is the anonymization pipeline that produced `data/`
from the raw survey exports (raw exports are not distributed). It re-derives
the analysis coding from raw and asserts row-level equality before writing.
`code/make_tables.py` renders the paper's LaTeX tables from `results/`.

## Human-subjects review
Secondary analysis of de-identified survey data collected by the platform for
product research; determined not to constitute human subjects research by the
University of Notre Dame Institutional Review Board (protocol 26-08-10287).

## Licenses
Data: CC BY 4.0 (LICENSE-DATA). Code: MIT (LICENSE-CODE).
