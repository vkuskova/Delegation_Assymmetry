# Codebook — Two-Sided Agent Receptivity Surveys (Anonymized Release)

Two survey instruments fielded to active users of a large Russian-language
dating platform (platform anonymized during peer review); respondents were
recruited via an in-app prompt shown to active users. This release is the
**analysis dataset of record** for the accompanying paper: all published
quantities reproduce exactly from these files via the released notebooks.

- `instrument_b_agents.csv` — autonomous-agent receptivity survey (N = 2,617;
  RU form fielded 2025-W46–2025-W51, EN form concurrently).
- `derived_scores.csv` — model-derived quantities for the 2,499 complete cases
  (linked by `resp_id`).
- `instrument_a_genfeatures.csv` — generative-features survey (N = 2,894;
  fielded 2026-W12–W14).
- `anonymization_audit.json` — k-anonymity audit log (k ≥ 5).

## Anonymization applied
1. Contact field (Instrument A, 1,037 entries) dropped without being read.
2. All free text removed; Instrument A free-text "other" ratings are represented
   by `*_nonresponse = 1`.
3. Exact timestamps coarsened to ISO week (`iso_week`).
4. k-anonymity (k ≥ 5) audited on gender × age_band × language. One violating
   cell (EN female 45+, n = 3) resolved by local recoding: EN female 35–44/45+
   merged to "35+" (12 records' band label; 3 records' numeric `age` code 3→2).
5. Rows shuffled (fixed seed) and assigned opaque ids (`B#####`, `A#####`).

## instrument_b_agents.csv

| Column | Description |
|---|---|
| resp_id | Opaque respondent id (B#####) |
| lang | Survey form: `ru` / `en` |
| iso_week | Submission week (ISO 8601, e.g. 2025-W47) |
| Y1_verbatim / Y1 | First reaction to the agent concept; codes: very interesting (2); neutral (1); didn't seem trustworthy (0); not interesting (0) |
| Y2_verbatim / Y2 | Attitude to configuring agent activity/tone; useful—saves time (2); too complicated (1); risky (0) |
| Y3_verbatim / Y3 | Deploy own agent ("agent talks with a potential partner while you are away"); want to try (2); might try (1); don't want an agent responding for me (0) |
| Y4_verbatim / Y4 | Engage someone else's agent ("someone's AI agent responded to you"); would engage (2); might engage (1); weird—only a real person (0); react negatively (0) |
| Y5_verbatim / Y5 | Agent-to-agent pre-conversation; super idea (3); funny—would watch (2); doubtful—why are we needed (1); strange and frightening (0) |
| Y6_verbatim / Y6 | Mixed human–agent group chat; super idea (2); funny—would participate (1); doubtful / strange (0) |
| Y7_raw_1to10 / Y7 | Overall product value 1–10; binned 1–2(0) 3–4(1) 5–6(2) 7–8(3) 9–10(4) |
| gender | Verbatim gender label (RU/EN form wording) |
| female | 0 = male, 1 = female |
| age | 18–24(0) 25–34(1) 35–44(2) 45+(3); EN-female rows: 3 recoded to 2 (see audit) |
| age_band | Display band; EN female: "35+" merges 35–44/45+ |
| tenure | first month(0) several months(1) over a year(2) |
| match_enough | very few(0) not many(1) enough(2) too many(3) |
| conv | matches→conversations: very few(0) <half(1) >half(2) almost all(3) |
| neg_emo | negative feelings about stalled matches: no(0) neutral(1) yes(2) |
| lang_en | 1 = EN form |
| decay_reason | Attributed reason conversations stall (closed-choice, original language) |
| coping | Strategy for stalled matches (closed-choice, original language) |

Russian and English verbatim option wordings for every item, and the full
RU↔EN correspondence, are embedded in the coding maps of
`code/build_release.py` (single source of truth).

## derived_scores.csv
EAP factor scores and model-implied endorsement propensities under the 2D
graded response model of the paper, computed on this release:
`theta_send`, `theta_recv`, `p_deploy_strict/soft` (item Y3),
`p_engage_strict/soft` (item Y4). Strict = top category; soft = half-credit
for the intermediate category. Regenerate via `wsdm_grm_market.ipynb`.

## instrument_a_genfeatures.csv

| Column | Description |
|---|---|
| resp_id | Opaque id (A#####) |
| iso_week | Submission week |
| idea1_profile / idea2_tips / idea3_couple | Interest: not interesting(0) interesting(1) very interesting(2) |
| idea*_nonresponse | 1 = respondent used the free-text "other" option (text not released) |
| best_of_three | idea1 / idea2 / idea3 / none |
| interest_increase | engagement won't increase(0) unsure(1) probably yes(2) definitely yes(3) |
| gender | M / F |
| age_band | 18-24 / 25-34 / 35-44 / 45+ |
| usage_freq | rarely use app(0) weekly or less(1) several times a week(2) |
| ai_usage | never(0) rarely(1) sometimes(2) regularly(3) |

## Provenance & reproducibility
Instrument B and A samples are not linked. The 2,499 complete cases are rows
of `instrument_b_agents.csv` with no missing item or covariate.
Pipeline order: `wsdm_grm_market.ipynb` (model, scores, counterfactuals,
figures) → `wsdm_robustness.ipynb` (DIF, partial invariance, coding
sensitivity, bootstrap CIs) → `wsdm_validation.ipynb` (paired asymmetry
evidence, 1D gap, LCA diagnostics, leave-Y4-out cross-validated routing
validation, predictive baselines).
