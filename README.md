# Titanic — Beyond the Numbers
**Titanic Survival Intelligence | Social inequality · Ticket economics · Human networks · Explainable machine learning**

A historical data investigation developed from Inholland R, dplyr and SQL coursework. It examines how analytical grain, missing data, related observations and evaluation choices affect conclusions. It is not a competition leaderboard submission or a modern emergency prediction system.

[![Research data quality](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/workflows/data-quality.yml/badge.svg)](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/workflows/data-quality.yml)

## Explore the project
[Open the research website](https://anton-shuleshov.github.io/titanic-survival-intelligence/) or open [index.html](index.html) locally in Safari or another modern browser. All 26 charts and interactive controls are embedded; no installation or internet is needed. The report includes cohort filtering, a fare aggregation calculator, a graph of the 30 largest connected components, a 101-threshold ML laboratory and three anonymous linear SHAP explanations.

[**Interactive geographic map**](https://anton-shuleshov.github.io/titanic-survival-intelligence/map.html) — compare embarkation ports by passenger class, count and observed survival; includes offline geographic geometry and a class-composition comparison.

[**Download Power BI report (.pbix)**](powerbi/Titanic.pbix) · [Native Power BI — 10-page editable project](powerbi/README.md) · [Download build artifact](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/workflows/data-quality.yml). Includes two embarkation Shape Maps, disconnected ML diagnostics and historical context. Corrected build: all ten pages, both maps and default threshold counts confirmed by owner Windows Desktop screenshots; non-default interactions and saved PBIX acceptance remain pending.

## Selected findings
- 1,309 passenger records; 500 recorded survivors; 929 distinct ticket labels. Women in first class have 96.5% observed survival versus 49.1% in third class. Small listed families have a higher raw rate, but their adjusted association is inconclusive.
- Summing recorded fares at passenger grain yields £43,550.49; summing distinct ticket/fare combinations yields £19,312.51. This 2.26× discrepancy demonstrates aggregation risk, not a verified historical revenue figure.
- Shared-ticket pairs have 74.5% outcome concordance versus 57.2% under conditional randomization (3,000 permutations). The combined ticket/cabin proxy graph contains 788 distinct edges and 902 connected components.
- Logistic regression leads five candidate pipelines in training group CV (ROC-AUC 0.869); its separate ticket-held-out AUC is 0.783 and accuracy 77.9%. An alternative whole-component split yields AUC 0.845 on a different holdout, with zero component overlap. Scores are not directly comparable.
- The fixed threshold produces similar overall accuracy by sex but substantially different recall (91.9% versus 10.5%). Subgroup denominators and calibration are reported; this is not a fairness certification.

## Reproduce
Tested in Python 3.13 with pinned dependencies. From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/rebuild.py
python scripts/build_powerbi.py
python scripts/validate_pbix.py
```

The original source is required at `data/raw/titanic.txt`. Rebuild executes cleaning, statistics, ML, graph analysis, SQLite/BI exports, report rendering and validation. Run `python scripts/validate_extended.py` to check existing outputs without retraining. On Windows activate with `.venv\\Scripts\\activate` in cmd. Use `Titanic.Rproj` in RStudio, install dplyr, ggplot2, scales, knitr and rmarkdown, and knit `research.Rmd` for an independent descriptive analysis. The [independent R build](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47141693894) passed on 3 December 2026, reconciling class/sex, family and fare results with Python and rendering the R Markdown notebook.

## Files
| Location | Purpose |
| --- | --- |
| `index.html` | Self-contained research website |
| `scripts/analyze.py` | Core statistics, grouped ML and SQL database |
| `scripts/extend.py` | Fare scenarios, graph, model diagnostics, historical context and BI exports |
| `scripts/build_extended_report.py` | Generate complete HTML and charts |
| `scripts/validate_extended.py` | Validate extended outputs and SQL/BI invariants |
| `scripts/rebuild.py` | End-to-end rebuild |
| `research.Rmd`, `Titanic.Rproj` | Independent RStudio notebook |
| `data/derived/titanic_local.sqlite` | Local database; use `sql/analysis.sql` and `sql/extended.sql` |
| `powerbi/` | Desktop-saved PBIX, source tables, DAX, base theme and reproducible 10-page PBIP |
| `outputs/` | Machine-readable findings and visualizations |
| `docs/` | Sources, methodology, data dictionary, QA and limitations |
| `.github/workflows/` | Automated validation and full Python rebuild on GitHub Actions |

## Data and scope
The primary data are the Inholland teaching extract supplied by the project owner. Historical context uses separate published R aggregates and British inquiry design capacities. See [sources](docs/SOURCES.md) and [methodology](docs/METHODOLOGY.md).

The project owner confirms permission to distribute the supplied teaching data; no independent legal verification is claimed. The corrected report rendered all ten pages and both maps in Windows Desktop. The uploaded PBIX has ten page definitions, 95 visual containers and an embedded model. The [successful CI structure comparison](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47141693577) is separate from native DAX execution, refresh and reopening. Independent R verification passed ([run](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47141693894)). The [first independent GitHub Actions run](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47102503989) successfully validated committed outputs and reproduced the full Python pipeline. No complete individual crew manifest or deck plan is included. Original coursework is unchanged.
