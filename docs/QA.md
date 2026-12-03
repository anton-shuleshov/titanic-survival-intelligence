# Delivery verification

## Original local verification

- Source SHA-256 matches both original course archive raw copies.
- End-to-end Python rebuild completed all four stages, including local SQLite generation and extended validation; validated outputs confirmed again separately. The enclosing tool command timed out after the final PASS log was printed, so no successful process exit is claimed for that invocation.
- 1,309 records, 500 outcomes marked survived, 929 labels; 101 thresholds reconcile to the fixed confusion matrix at 0.5. Subgroup and calibration denominators reconcile. Graph nodes/edges, SHAP additivity, fare scenarios, SQL queries and BI relationship keys passed.
- Chromium executed the standalone HTML via in-memory content (local file navigation blocked by the test environment). All 26 embedded images loaded, navigation targets existed, all interactive controls were exercised, and no JavaScript errors were detected. Widths 1,440 and 390 px tested; mobile document had no horizontal overflow. Actual Safari file opening not independently tested.
- The R notebook is not executed here: Rscript unavailable. Power BI source tables and DAX supplied, not a native validated report. At original delivery the GitHub Actions template had not been run remotely. External publisher CSV download failed; exact source equivalence remains unverified. The project owner subsequently confirmed permission to publish the teaching extract. No full crew manifest or verified deck plan included.

## Subsequent GitHub and Desktop verification — 3 December 2026

- [Full independent Python rebuild and revised PBIP generation](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47137828484) succeeded.
- Owner screenshots show all ten revised pages, both maps, 1,309 passengers, 500 survivors, 929 labels, 1,014 missing cabins and the default 144/19/39/61 confusion counts. The earlier threshold errors and stacked comparison charts were corrected.
- Uploaded `powerbi/Titanic.pbix` has ten page definitions, 95 visual containers and an embedded model. The new CI check reconciles its ZIP CRC, page/visual identities, field bindings and map coordinates against regenerated PBIP. See the latest Actions result for pass/fail.
- Explicit refresh, non-default threshold selection, map clicks and reopening the saved PBIX are not established by static screenshots.
- The independent R workflow is now configured to render the notebook and compare descriptive counts and rates; check its execution result separately.

- First independent R CI run [47141135058](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47141135058) found a `dplyr::summarise()` name-shadowing defect: after `survived = sum(survived)`, `mean(survived)` operated on the scalar sum. R script and notebook now calculate `rate = survived / n`; the source data and Python/BI results are unchanged. The corrected [R run](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47141693894) passed: class/sex and family counts and rates, both fare totals, and R Markdown rendering. Artifact: `titanic-r-research`.
