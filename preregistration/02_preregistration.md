# Pre-registration

Title: Price Decline, Demand Decay, and Capital Recovery in the Frontier LLM Market
Authors: Brandon Yee, Jacob Crainic
Registration: release `prereg-v1.0` of the project repository `Nyxius-Labs/llm-capital-recovery`, archived on Zenodo with its own DOI. It cites the disclosure release `prereg-v0.1-disclosure` (Zenodo, 2026-12-03, doi:10.5281/zenodo.24766800) and its correction `prereg-v0.1.1-disclosure` (doi:10.5281/zenodo.24767029). The structure follows the OSF Preregistration template for secondary data. Read `01_disclosure_of_data_already_examined.md` first; it is part of this registration.

## 1. Research questions

1. How fast does the price of fixed LLM capability fall (ρ), by quality tier? *Input re-estimate.*
2. How fast does demand for a frontier model decay after its peak (λ), at the version level and the product-line level?
3. **Of the demand a model loses, what share goes to the same lab's successors and what share to rivals?** *Core contribution.*
4. Given (1) to (3), training-cost estimates and a cost of capital, how many frontier versions earn back their training cost within their revenue life?

## 2. Definitions

All assignments below come from `calendar/release_calendar.csv`, built by `calendar/build_release_calendar.py` at the commit tagged `prereg-v1.0`. Hand corrections after filing are listed in the deviations table.

- **Version:** an OpenRouter model permaslug. Channel endpoints (`:free`, `:thinking`, `:batch`, `:beta`) are folded into the base version. Cheaper and modality variants (`-fast`, `-mini` of a dated release, `-base`, vision or audio twins) are separate versions flagged `variant_flag` and are not flagships. A preview endpoint and the generally available model it became are one version.
- **Product line:** lab × line as assigned in the calendar's `line` column (for example claude-opus, gemini-pro, gpt-main, deepseek-v).
- **Release date:** the lab's announcement date when the calendar records one with high or medium confidence; otherwise the Artificial Analysis release date; otherwise the permaslug date; otherwise the first day in the top 50. Robustness: the first day any code-named, preview or `created` endpoint serving the model appears, from the calendar's `stealth_first_day` and `lab_preview_date` columns.
- **Successor:** a later version in the same product line, including a dated checkpoint released more than 30 days after the previous one. A preview turning into the generally available model is not a succession.
- **Paid tokens:** tokens of the base version, excluding its `:free` endpoint where the data separate them. Where they do not, total tokens are used and the version is flagged.
- **Peak:** the calendar month with the highest paid-token share among all models in the panel, at least 2 months after the panel starts.
- **Half-life h:** months from the peak month until monthly share first falls below half of peak. Right-censored if it has not happened by the end of the outcome window. A version that drops out of the top 50 is interval-censored: its share that day lies between zero and the fiftieth-place share, and h lies between the last month known to be above half of peak and the first month known to be below it. λ = ln 2 / h.
- **Frontier flagship:** a version that, on its release date, has the highest output price per million tokens among all non-variant versions its lab released in the preceding 180 days, where at least one such earlier version exists, and whose lab carries at least 1% of all top-50 tokens over the panel. The price is the lab's own signal of which model it ranks highest. Robustness definitions: (a) the top 5 of the Artificial Analysis Intelligence Index among models available within 30 days of release, using the index snapshot nearest to the release date in the archive; (b) the lab's own naming of its top tier (Opus, Pro, Max, the main GPT line). Applying the primary rule to the calendar at filing gives 52 flagships released from 2025-01-01 to 2026-10-02 across 10 labs (this count uses only the calendar columns listed in section 4a).

## 3. Hypotheses and pre-registered readings

Every estimate is reported against its readings, whichever range it falls in.

**H1 (input).** At the quality of the leading model one year earlier, ρ is between 1.6 and 3.9 log points a year, and smaller for the top quality tier than for the middle tier (direction already reported by Du 2026; we re-estimate).
Readings: < 0.7, frontier price stabilizing; 0.7–2.3, contracts lose most value within a year; > 2.3, no supplier holds price beyond a few months.

**H2a (version decay).** The median half-life of frontier flagships is between 1 and 3 months (pilot median about 2, exploratory).
Readings: < 1 month, model revenue is essentially launch-window revenue; 1–3, the earlier illustrative 6-month half-life overstates revenue life by 2–6×; > 3, decay is slower than the pilot suggests, and we will report why (sample, paid-only definition, top-50 censoring).

**H2b (programming lock-in).** Within the same version, the half-life of programming-category traffic exceeds the half-life of all traffic by a ratio of at least 1.4. Test: paired one-sided test on log half-lives; Cox model stratified by version as robustness.
Readings: ≥ 2, integration into developer tools sustains revenue; 1.25–2, modest lock-in; < 1.25, no lock-in protection. Power: with n = 40 versions, SD of log half-life 0.55–0.8 and within-version correlation 0.5, power is 0.78–0.98 at a ratio of 1.41 (`pilot/out/power_table.txt`). Minimum sample: if fewer than 25 flagships have an observed or interval-censored half-life in both series, H2b is reported as descriptive only and no test is run.

**H3 (decomposition; core).** Of the paid-token share a flagship loses between its peak and its half-life month, more than 50% goes to other labs' models. One-sided test against 50%, bootstrap by lab. For censored versions the window ends at the last observed month. (Pilot, exploratory: 63% to rivals and smaller models, 21% to the same product line, 17% to the lab's other lines.)
Readings: > 60% to rivals, decay is competition and the lab-level revenue life is short too; 40–60%, mixed; < 40%, decay is mainly self-replacement, so the lab-level revenue life is much longer than the version-level life.
Event-study complement: weekly log share of incumbent flagships around (i) same-line successor releases and (ii) releases of rival flagships with an equal or higher Intelligence Index, with 8 pre-weeks (joint pre-trend test) and 12 post-weeks, version and week fixed effects, standard errors clustered by lab, and a heterogeneity-robust estimator (Sun–Abraham; imputation as robustness). The event week is the first day of the earliest endpoint serving the entering model (code name, preview or listing). Prediction, one-sided: the post-release decline in incumbent share per unit of quality gap is larger for rival releases than for same-lab successors.

**H4 (recovery, model level).** Using T = 1 / (r + δ), with δ the decay of the version's revenue (paid tokens × posted price) estimated directly, fewer than half of frontier flagships reach the break-even peak annual API revenue C / (g T).
- r = 0.10 (sensitivity 0.08 and 0.15).
- C = Epoch final-run cost across its 90% interval, times an R&D-compute multiplier of 1×, 3× (headline) and 10×. Sources: Cottier et al. (2024, arXiv:2405.21015 v2) put total compute at 1.2–4× the final run (median 2.2×); Denain and Wu (Epoch AI, 2026-03-23) estimate that final runs were about 10% of OpenAI's 2024 R&D compute, 12% at Z.ai and 12–23% at MiniMax. The multiplier applies on Epoch's own cost basis and covers compute only, not staff or data.
- g = 0.4, 0.6 (headline) and 0.8. Sources: blended margins near 40% at OpenAI (2024–25, press reports of company documents) and Anthropic (FY2025, 39.5% from its S-1/A of 2026-11-17); Anthropic's 9M-2026 cost of revenue implies 85.5% before sales and marketing and about 66% after; SemiAnalysis estimates API margins above 80%.
Readings: the share of flagships above break-even in each (multiplier, g, r) cell. The claim is supported if the share is below one half in the headline cell (3×, 0.6, 0.10). Flagships without an Epoch estimate use training FLOP × Epoch's FLOP-per-dollar trend and are flagged; flagships with neither are excluded from H4 and counted. The firm-level analysis is limited to two illustrative cases (a lab selling only its own models, a cloud provider serving many labs' models) and is exploratory.

## 4. Data and sampling

- **Demand:** the OpenRouter Datasets API panel (daily tokens for the top 50 models from 2025-01-01, with tool-calling and eleven category series), pulled 2026-12-03 after the v0.1 disclosure and extended daily by `collector/run_daily.sh`, which also collects the rankings page and the Ramp AI Index from 2026-12-02. Model-by-week data from the Balachandar–Matkovskyy panel or from OpenRouter directly are not part of the confirmatory sample. If they arrive, they will be added by an addendum release filed before any analysis of them, and used to replace interval censoring below the top 50.
- **Sample window:** flagships released from 2025-01-01 to 2026-09-30. Outcome data end on 2026-12-31, so every flagship has at least 3 months of follow-up; later months are not added to the confirmatory estimates.
- **Prices and quality:** Artificial Analysis free endpoint (daily snapshots from 2026-12-03, with release dates and blended prices), archived Artificial Analysis and OpenRouter catalog snapshots for earlier prices; LMArena leaderboard as a second quality measure (break at 2025-05-20).
- **Training cost:** Epoch `frontier_ai_models.csv`, cost columns (2023 USD).
- **Market check:** Ramp AI Index token spend and volume shares, weekly from the collector.
- **Exclusions:** free-only endpoints; versions in the top 50 on fewer than 28 days; image, audio, embedding and moderation models.

## 4a. Uses of the confirmatory data before filing

The Datasets API panel was pulled on 2026-12-03, after the v0.1 disclosure. Before this registration was filed it was used only to build the release calendar (`calendar/build_release_calendar.py`): for each model version, its first and last day in the top 50, its total tokens while in the top 50 (to choose which versions get hand-checked release dates), and whether a `:free` endpoint exists. The same columns were used to count how many flagships the primary definition yields (section 2) and each lab's share of top-50 tokens over the whole panel. No half-life, decay rate, share trajectory, decomposition or test statistic was computed on it. Artificial Analysis snapshots (from 2026-12-03) were used for release dates and for checking which flagship definition can be applied: one snapshot of current index scores cannot rank older models at their release dates, which is why the index definition is a robustness check that uses archived snapshots.

## 5. Analysis plan

- Half-lives: Kaplan–Meier by group with interval censoring (Turnbull estimator); Cox proportional hazards with quality rank at release, price relative to the frontier, open weights (yes/no) and lab fixed effects as covariates; standard errors clustered by lab.
- Product-line half-life: the same definitions applied to the summed share of all versions in a line.
- Composition: re-estimate excluding the 3 largest apps by tokens (from the apps block, available from 2026-12-02) and excluding categories with fewer than 10 flagships.
- Multiple hypotheses: H1–H4 are tested at 5% each and reported with Holm-adjusted p-values alongside.
- Deviations from this plan will be listed in a deviations table in the paper.

## 6. Timeline

Filed as release `prereg-v1.0`. Outcome analysis of data collected after the v0.1 disclosure starts only after the release is archived on Zenodo; the only uses before filing are listed in section 4a.
