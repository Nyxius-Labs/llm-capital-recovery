# Release calendar review (2026-12-03)

`release_calendar.csv` is the calendar the analysis uses. It is rebuilt by
`python3 -I calendar/build_release_calendar.py .` from the project root and supersedes
`release_calendar_draft.csv` (the catalog-only draft of 2026-12-02, kept as an input).

## What changed from the draft

| | Draft (2026-12-02) | Calendar (2026-12-03) |
|---|---|---|
| Rows keyed on | archived catalog ids | demand-panel model versions (OpenRouter permaslugs), plus catalog rows for frontier labs |
| Panel coverage | 265 of 466 panel versions | all 395 panel versions (channels such as `:free`, `:thinking`, `:batch` folded into the model and listed in `channels`) |
| Panel tokens in a product line | – | 96.9% |
| Release dates | catalog listing date only | lab announcement (72 flagships, sourced) > Artificial Analysis > permaslug date > catalog listing > first day in top 50 |
| Panel tokens dated by a lab announcement or Artificial Analysis | 0% | 92.0% |
| Rows flagged for review | 123 | 14 (2.6% of panel tokens) |
| Stealth endpoints mapped | 7, several unverified | 20 of 22 confirmed (OpenRouter or lab sources) |

## Decisions made in the review

- **Product lines** were added for labs that entered the panel in 2026: Tencent HY (`hy`, `hy-flash`), Xiaomi MiMo (`mimo`, `mimo-pro`, `mimo-flash`, `mimo-omni`), NVIDIA Nemotron (`nemotron-ultra`, `-super`, `-small`), StepFun, Typesafe JEV, Meta Muse (`muse-spark`, `muse-other`), Poolside Laguna, Upstage Solar, inclusionAI Ling/Ring, Baidu ERNIE, Thinking Machines Inkling, and the 2024–25 Mistral, Llama, Amazon Nova and smaller Qwen models. Rules are in `LINES_V2`.
- **OpenAI tiers.** `gpt-flagship` rows carry a `tier`: Astra (top, from GPT-6), Sol (frontier, the default `gpt-5.6` alias), Terra (middle), Luna (cheapest). Successors are found within the tier, so GPT-5.6 Luna → GPT-6 Luna and GPT-5.6 Sol → GPT-6 Sol. `-pro` endpoints are a reasoning mode OpenRouter serves, not separate models, so they are marked as variants. There was never a GPT-6 Terra: GPT-5.6 Terra → GPT-6.1 Terra.
- **Preview to GA** is one model, not a succession (Gemini 2.5 Pro exp → preview → GA; Tencent HY3 preview → HY3; HY4 preview → HY4). The lab date is the GA date; the preview date is in `lab_preview_date`.
- **Dated checkpoints** of the same model more than 30 days apart count as successors (DeepSeek V4 Pro 2026-04-24 preview → 2026-08-13 general release), because OpenRouter traffic moves to the new checkpoint. Cheaper or modality variants (GLM `-turbo`, `-5v`, `-vl`, `-omni`, `-speciale`, `-customtools`, `-base`) are variants, not successors.
- **Announcement vs API date.** Artificial Analysis records announcements; OpenRouter's permaslug date and catalog listing record API availability, which can trail by one to three weeks (Claude Haiku 4.5 snapshot 2025-10-01, launched 2025-10-15; GPT-5.3 Codex announced 2026-02-05, API 2026-02-24; StepFun Step-5 preview 2026-09-18 vs 2026-10-08). `release_date` uses the announcement; the analysis can switch to API availability with `permaslug_date` / `catalog_listed`.
- **Stealth endpoints** (`stealth_aliases`, `stealth_first_day`, `lead_days_stealth_to_release`): 14 released models were served under a code name first, typically 4–13 days before launch; MiniMax M3.1 Flash ran as Space Bunny Alpha for 26 days. Most stealth endpoints were earlier checkpoints, so stealth-period tokens should be modeled as pre-launch demand, not as the released model.
- **Not in the calendar:** Owl Alpha was Meituan LongCat-2.0, which drew 15.4T tokens as a free stealth model but never reached the top 50 or OpenRouter's catalog under its own name. Union Alpha was Unbiased Pareto, a router over several models. Cypher Alpha and Aurora Alpha were never revealed.

## Still flagged (14 rows, 2.6% of panel tokens)

Announcement vs API-date gaps of 8–20 days with no lab date to settle them (StepFun Step-5 preview, Gemini 4 Argon and Carbon, Baidu ERNIE 5.5 Flash preview, inclusionAI Ling 3.0 Flash and its finance variant, Cohere North Mini Code, Qwen3.5 9B, GPT-5.3 Codex, two 2024 models); NVIDIA Nemotron 3 Super, whose permaslug date reads 2023-03-11 (a typo for 2026-03-11, which Artificial Analysis confirms); and the two unrevealed stealth endpoints. None changes a successor link.

## Sources

- `research/flagship_release_dates.csv`: 74 flagship versions with the lab's announcement or GA date, source URL and confidence (26 high, 46 medium, 2 low). "Medium" mostly means the date comes from the lab's own API changelog rather than an announcement post.
- `research/stealth_reveals.csv`: 22 stealth endpoints with the revealed model, date and source.
- `manual_dates.csv`: five 2023 Anthropic models, from Anthropic's announcements.
- Artificial Analysis free API snapshot of 2026-12-03 (`data/artificial_analysis/`).

## Pre-registration note

The calendar uses the Datasets API panel only for first and last day in the top 50, total tokens (to prioritize hand-checks) and channel flags. No decay, share-trajectory or half-life statistic was computed; see section 4a of `preregistration/02_preregistration_draft.md`.
