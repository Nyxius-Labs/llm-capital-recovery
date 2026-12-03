# Disclosure of data examined before registration

Project: Price Decline, Demand Decay, and Capital Recovery in the Frontier LLM Market (Yee and Crainic)
Date of this note: 2026-12-02. Archived as release `prereg-v0.1-disclosure` of the project repository `Nyxius-Labs/llm-capital-recovery`, deposited on Zenodo (which timestamps it and assigns a DOI) before any further data are pulled.

Before writing the pre-registration, we examined the following data in a feasibility pilot. All analyses of these data are **exploratory** and will be labeled that way in any paper.

1. **OpenRouter public rankings, archived.** Eight Internet Archive snapshots of `openrouter.ai/rankings` (2024-03-05, 2025-01-05, 2025-05-01, 2025-06-15, 2025-10-01, 2025-12-02, 2026-03-01, 2026-04-01). Each holds a trailing 52-week chart of weekly tokens for the top 9 models plus "Others". Chained, they cover the weeks of 2023-05-08 through 2026-03-30. In the 2026-03 snapshot we also saw, but did not analyze, the category, lab, language, tool and image charts.
2. **Statistics computed on (1).** Monthly half-lives of token share and volume from peak (median about 2 months, quartiles 1 / 2 / 3; flagship subset n = 9, median 1.5 to 2). Product-line vs version half-lives. A decomposition of share lost by 45 top-line versions into gains by the same product line (21%), the same lab's other lines (17%) and rivals plus "Others" (63%). SD of log half-life 0.55.
3. **OpenRouter current pages, 2026-12-02.** The `/api/v1/models` catalog (464 models with prices) and the weekly top-20 model-token block for the week of 2026-12-01. We computed lab shares of top-20 tokens.
4. **OpenRouter models catalog, archived.** 27 monthly Internet Archive snapshots of `/api/v1/models` (2023-07 to 2026-12), plus 66 usable daily snapshots (2024–2026) read only for `openrouter/*` stealth endpoints. Used only to build the release calendar and a table of stealth models (listing dates, prices, descriptions), not to compute outcomes.
5. **Ramp AI Index.** The live page (adoption Sep–Oct 2026; token spend and volume shares for the weeks ending Oct 30 and Nov 27, 2026) and one archived page (Sep 2026 table; 15 other archived pages were downloaded but contain no parsable vendor table). We computed Anthropic's share of Anthropic + OpenAI.
6. **Epoch AI** `frontier_ai_models.csv`: we counted rows with training-cost estimates (66 of 138) but did not analyze costs.

**Not examined:** any data from the OpenRouter Datasets API (`/api/v1/datasets/*`, top 50 daily from 2025-01-01; we read only its documentation); any model-level series beyond the top 9 or 20; any OpenRouter data from Balachandar and Matkovskyy (2026) or from OpenRouter directly; any Artificial Analysis price or quality data; any filings or revenue data; any case-level codes from published studies of enterprise AI deployments.

**Confirmatory data** will therefore be (a) model-level series not yet examined (the OpenRouter Datasets API, the Balachandar–Matkovskyy panel, or OpenRouter's own data), with every version-level estimate run on models whose tails fall outside the top-9 series above; and (b) all data collected by our daily collector from 2026-12-03 onward, in particular models first listed after the registration date.
