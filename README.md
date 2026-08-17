# Delegation Asymmetry in Agentic Recommender Systems — Reproducibility Bundle

Anonymized data, code, and results for the paper *"Delegation Asymmetry in
Agentic Recommender Systems: Measuring Two-Sided Receptivity in Online
Dating"* (under review, double-blind). Authors and platform are anonymized
during review; this bundle will be de-anonymized at camera-ready.

## Contents

```
data/       Anonymized survey data (analysis dataset of record) + audit log
code/       Analysis notebooks + release pipeline + table generator
results/    Canonical output CSVs (regenerable from data/ via code/)
CODEBOOK.md Full variable documentation, coding maps, anonymization details
LICENSE-DATA (CC BY 4.0)   LICENSE-CODE (MIT)
CHECKSUMS.sha256
```

## Data
Two unlinked survey samples from active users of a large dating platform:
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

`code/build_release.py` is the anonymization pipeline that produced `data/`
from the raw survey exports (raw exports are not distributed). It re-derives
the analysis coding from raw and asserts row-level equality before writing.
`code/make_tables.py` renders the paper's LaTeX tables from `results/`.

## Citation
Archived at DOI 10.5281/zenodo.21971273. Citation to the paper will be added at camera-ready.

## Licenses
Data: CC BY 4.0 (LICENSE-DATA). Code: MIT (LICENSE-CODE).
