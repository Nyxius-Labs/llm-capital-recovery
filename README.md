# Price Decline, Demand Decay, and Capital Recovery in the Frontier LLM Market

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24766799.svg)](https://doi.org/10.5281/zenodo.24766799)

Brandon Yee and Jacob Crainic

How long does a frontier large language model earn revenue after its peak? How much of the demand it loses goes to rival labs rather than to its own lab's next model? And does that revenue cover what the model cost to train? This repository holds the project's pre-registration, the code for the data collection and the feasibility pilot, and the derived tables. Each milestone is a GitHub release archived on Zenodo, which records the date independently and assigns a DOI.

## Releases

| Tag | Contents | Status |
|---|---|---|
| `prereg-v0.1-disclosure` | [`preregistration/01_disclosure_of_data_already_examined.md`](preregistration/01_disclosure_of_data_already_examined.md): every dataset examined in the feasibility pilot before registration. Analyses of those data are exploratory; data pulled after this release are confirmatory. | Released 2026-12-03, [10.5281/zenodo.24766800](https://doi.org/10.5281/zenodo.24766800) |
| `prereg-v0.1.1-disclosure` | Wording correction to v0.1: removes an institutional affiliation from the README byline and rewords one "not examined" item in the disclosure note. The list of data examined is unchanged, and v0.1 remains the timestamp of record. | Released 2026-12-03, [10.5281/zenodo.24767029](https://doi.org/10.5281/zenodo.24767029) |
| `prereg-v1.0` | Hypotheses, pre-registered ranges, estimators, sample rules and analysis plan; cites the v0.1 DOI | Planned |
| `data-v1.0` | Public panel dataset (prices, token demand, training costs, release calendar) | Planned |
| `paper-v1.0` | Working paper and replication code | Planned |

## Repository layout

| Path | What it is |
|---|---|
| `preregistration/` | Disclosure note and the pre-registration draft (the draft is a work in progress until `prereg-v1.0`) |
| `collector/run_daily.sh` | Daily run (cron 06:17 UTC and after reboot): the four steps below, then `health_check.py` (writes `data/HEALTH.txt`) |
| `collector/collect_daily.py` | Daily forward collector: OpenRouter model catalog and prices, OpenRouter rankings data blocks, Ramp AI Index |
| `collector/backfill_datasets.py` | Backfill and daily extension from OpenRouter's documented Datasets API (top 50 models a day from 2025-01-01; tool-calling and category series) |
| `collector/pull_artificial_analysis.py` | Daily snapshot of Artificial Analysis model data (release dates, indices, prices, speed) |
| `calendar/` | Release calendar (`release_calendar.csv`, built by `build_release_calendar.py`): every model version in the demand panel with product line, tier, release date and its source, stealth aliases and same-line successor. Review notes in `calendar/REVIEW.md`; sourced release dates and stealth reveals in `calendar/research/` |
| `pilot/` | Exploratory pilot: half-lives from archived rankings, own-successor vs rival decomposition, OpenRouter vs Ramp check, power and retrodesign |

Raw third-party captures (Internet Archive copies of OpenRouter and Ramp pages) and the collected data are not committed. The scripts rebuild them: they download only public pages and documented APIs.

## Data sources and citation

- OpenRouter usage data: "Source: OpenRouter (openrouter.ai/rankings), as of {date}" (Datasets API data are CC BY 4.0).
- Artificial Analysis (artificialanalysis.ai); Ramp AI Index (ramp.com/data/ai-index); Epoch AI model data (epoch.ai/data); Internet Archive Wayback Machine.

## License

Code: MIT ([LICENSE](LICENSE)). Documents and derived tables: CC BY 4.0 ([LICENSE-docs](LICENSE-docs)). Cite with [CITATION.cff](CITATION.cff) or the Zenodo DOI of the release you use. All versions: [10.5281/zenodo.24766799](https://doi.org/10.5281/zenodo.24766799).
