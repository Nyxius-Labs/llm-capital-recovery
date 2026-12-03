# Pre-registration (DRAFT for the authors to edit before filing)

Title: Price Decline, Demand Decay, and Capital Recovery in the Frontier LLM Market
Authors: Brandon Yee, Jacob Crainic
Registration: published as release `prereg-v1.0` of the project repository `Nyxius-Labs/llm-capital-recovery`, archived on Zenodo with its own DOI and citing the disclosure release `prereg-v0.1-disclosure` (Zenodo, 2026-12-03, doi:10.5281/zenodo.24766800). Structure follows the OSF Preregistration template for secondary data. Read `01_disclosure_of_data_already_examined.md` first; it is part of this registration.

Items marked **[DECIDE]** are choices only the authors can make. The numbers proposed here come from the pilot and from published estimates.

## 1. Research questions

1. How fast does the price of fixed LLM capability fall (ρ), by quality tier? *Input re-estimate.*
2. How fast does demand for a frontier model decay after its peak (λ), at the version level and the product-line level?
3. **Of the demand a model loses, what share goes to the same lab's successors and what share to rivals?** *Core contribution.*
4. Given (1) to (3), training-cost estimates and a cost of capital, how many frontier versions earn back their final-run training cost within their tenure?

## 2. Definitions

- **Version:** an OpenRouter model permaslug, merging `:free`/`:beta` variants and excluding `-fast`, `-base` and other channel variants (`calendar/build_calendar.py`, VARIANT rule).
- **Product line:** lab × tier (for example claude-sonnet, gemini-pro, gpt-flagship), as assigned in `calendar/release_calendar_draft.csv` after hand review.
- **Release date:** the earliest of the first stealth or preview endpoint serving the model, the OpenRouter listing date (`created`), and the lab's general-availability date.
- **Peak:** the month with the highest paid-token share (free variants excluded), at least 2 months after the panel starts.
- **Half-life h:** months from peak until monthly paid-token share first falls below half of peak. Right-censored if it has not happened by the end of the data. λ = ln 2 / h.
- **Frontier flagship:** a version that ranked in the top 3 of the Artificial Analysis Intelligence Index (or LMArena, robustness) within 30 days of release. **[DECIDE: index and cut-off]**

## 3. Hypotheses and pre-registered readings

**H1 (input).** At the quality of the leading model one year earlier, ρ is between 1.6 and 3.9 log points a year, and smaller for the top tier than the middle tier (direction already reported by Du 2026; we re-estimate).
Readings: < 0.7, frontier price stabilizing; 0.7–2.3, contracts lose most value within a year; > 2.3, no supplier holds price beyond a few months.

**H2a (version decay).** The median version half-life of frontier flagships is between 1 and 3 months (pilot median about 2, exploratory).
Readings: < 1 month, model revenue is essentially launch-window revenue; 1–3, the proposal's illustrative 6-month half-life overstates revenue life by 2–6×; > 3, decay is slower than the pilot suggests, and we will report why (sample, paid-only definition).

**H2b (programming lock-in).** Within the same version, the half-life of programming-category traffic exceeds overall traffic by a ratio of at least 1.4 (paired test on log half-lives; Cox model stratified by version as robustness).
Readings: ≥ 2, integration into developer tools sustains revenue; 1.25–2, modest lock-in; < 1.25, no lock-in protection. Power: n = 40 versions, SD 0.55–0.8, within-version correlation 0.5 gives power 0.78–0.98 at the discounted prior (ratio 1.41); see `pilot/out/power_table.txt`. **[DECIDE: minimum n; if the category data yield < 25 versions, report H2b as descriptive only]**

**H3 (decomposition; core).** Of the paid-token share a flagship loses between its peak and its half-life month, more than 50% goes to other labs' models (pilot, exploratory: 63% to rivals and "Others", 21% to the same product line, 17% to the lab's other lines).
Readings: > 60% to rivals, decay is competition and lab-level revenue life is short too; 40–60%, mixed; < 40%, decay is mainly self-replacement (a "release treadmill"), so lab-level revenue life is much longer than version-level life.
Event-study complement: weekly log share of incumbent versions around (i) same-line successor releases and (ii) releases of rival flagships of equal or higher quality, with 8 pre-weeks (joint pre-trend test) and 12 post-weeks, version and week fixed effects, standard errors clustered by lab, heterogeneity-robust estimator (Sun–Abraham or imputation). Pre-registered prediction: the post-release decline in incumbent share is larger for rival releases than for same-lab successors, *per unit of quality gap*. **[DECIDE: whether to state this direction or leave it two-sided]**

**H4 (recovery, model level).** Using T = 1 / (r + δ), with δ the decay of the version's revenue (paid tokens × posted price) estimated directly, r = 0.10 (0.08–0.15 sensitivity), Epoch final-run costs across their 90% intervals, and an R&D-compute multiplier of 1×, 2× and 4× **[DECIDE: multiplier values and source]**, fewer than half of frontier flagships reach the break-even peak annual API revenue C / (g T) for g ∈ {0.4, 0.6} **[DECIDE: margin range and source]**.
Readings: report the share of flagships above break-even for each (multiplier, g, r) cell. The firm-level analysis is reduced to two illustrative archetypes and is exploratory.

## 4. Data and sampling

- Demand: the OpenRouter Datasets API panel (daily tokens for the top 50 models from 2025-01-01, plus tool-calling and category series; pulled 2026-12-03, after the v0.1 disclosure, and extended daily), model-by-week tokens and spend from the Balachandar–Matkovskyy panel and/or OpenRouter directly if they arrive, and our daily collector (`collector/run_daily.sh`, from 2026-12-02). **[DECIDE: which sources arrive before filing; if none, the confirmatory sample is the collector data only, and the minimum follow-up for a half-life is 6 months]**
- Prices and quality: Artificial Analysis V2 API (free or Pro endpoint) and archived leaderboard snapshots; LMArena leaderboard dataset as robustness (break at 2025-05-20).
- Training cost: Epoch `frontier_ai_models.csv`, cost columns (2023 USD); versions without estimates are imputed from training FLOP × Epoch FLOP/$ and flagged.
- Market cross-check: Ramp AI Index token spend and volume shares, weekly from the collector.
- Exclusions: free-only endpoints; versions listed fewer than 4 weeks; vision, image, audio, embedding and moderation models.

## 4a. Uses of the confirmatory data before filing

The Datasets API panel was pulled on 2026-12-03, after the v0.1 disclosure. Before this registration is filed it is used only to build the release calendar (`calendar/build_release_calendar.py`): for each model version, its first and last day in the top 50, its total tokens while in the top 50 (to decide which versions get hand-checked release dates), and whether a `:free` twin exists. No half-life, decay rate, share trajectory, decomposition or test statistic is computed on it before filing. Artificial Analysis snapshots (from 2026-12-03) are used for release dates and, in the analysis, for prices and quality.

## 5. Analysis plan

- Half-lives: Kaplan–Meier by group; Cox proportional hazards with covariates quality rank at release, price relative to the frontier, open weights (y/n), and lab fixed effects; SEs clustered by lab.
- Composition: re-estimate excluding the top 3 apps by tokens (from the apps block) and excluding BYOK traffic.
- Everything is reported against the readings above, whichever range the estimate falls in.
- Deviations from this plan will be listed in a "deviations" table in the paper.

## 6. Timeline

Filing date: **[DECIDE]**. Data collected after the v0.1 disclosure (2026-12-03) are not analyzed for outcomes before filing; the only uses before filing are listed in section 4a.
