# Titanic | Native Power BI report

**[Download the Desktop-saved PBIX](Titanic.pbix)** — open in Power BI Desktop for Windows. The uploaded file contains ten pages, 95 visual containers and an embedded data model; it is 279,970 bytes (Git blob `43b5aab337f20278e39566c575d14d4bfe725525`). The generated PBIP is the editable source, not a second committed binary.

## Editable project

Download the latest successful `titanic-powerbi` artifact from [Research data quality](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/workflows/data-quality.yml). Extract the complete archive and open `Titanic.pbip` in Power BI Desktop for Windows. The import model embeds CSV snapshots as M binary literals, so refresh does not need internet credentials. This is a fixed research snapshot, not an external live connection.

## Ten report pages

1. Overview: passenger and survival KPIs, class and sex.
2. Inequality: age, class, sex and observed survival.
3. Embarkation maps: two native custom Shape Maps for count and survival. Modern Natural Earth country outlines serve solely as proxies for their respective ports; no claim about nationality or residence. See the [point map](https://anton-shuleshov.github.io/titanic-survival-intelligence/map.html) for approximate port coordinates.
4. Ticket economics: fare aggregation risk.
5. Groups & networks: family/ticket size, full-sample network components and conditional randomization.
6. Data quality: missing age/cabin coverage and outcome differences.
7. Model validation: grouped CV, ticket-held-out evaluation and imputation sensitivity.
8. Threshold lab: confusion counts at chosen threshold, independent full 101-point curve and frozen calibration summary.
9. Subgroups & SHAP: accuracy, recall, false-positive rates, denominators and global linear explanations.
10. Historical context: separate R aggregate groups and lifeboat design capacities vs recorded mentions.

Passenger tables form a star schema: DimClass, DimTicket and DimPort filter FactPassenger. Diagnostic and historical tables are disconnected deliberately; passenger filters must not reweight frozen holdout summaries. The map excludes the two unknown embarkation records; full-sample cards retain them. The generated model does not import passenger names or raw ticket strings. The nine original measures retain their formulas, with Survived renamed Recorded Survivors to avoid a column-name collision. Additional measures are built by the generator. The revised model has 16 tables: four passenger star-schema tables and 12 disconnected diagnostic or historical tables. See `build_audit.json` for generated measure and visual counts.

## Reproduce

From repository root, `python scripts/rebuild.py` reproduces the research. Then `python scripts/build_powerbi.py` creates the editable PBIP. The GitHub workflow executes both, compares the uploaded PBIX to the generated PBIP, and uploads the complete editable model and validation JSON. The generated `powerbi/Titanic/` directory is an artifact, not a committed binary.

## Desktop acceptance

Check 1,309 passengers, 500 recorded survivors, 38.2% observed survival, 929 distinct tickets, £43,550.49 passenger-row fare sum, £19,312.51 distinct ticket/fare sum. Check Cherbourg 270 records, 55.6% survival; select first class and verify 141 / 97 survivors (68.8%). Check non-default cutoff 0.30 (TN 130, FP 33, FN 33, TP 67), with the full curve still visible. Check holdout AUC 0.783 and accuracy 77.9%; threshold 0.50 counts TN 144, FP 19, FN 39, TP 61. On 3 December 2026 the owner opened all ten pages and both maps in Windows Desktop. The initial Threshold Lab showed five field errors, while the other pages rendered. The revised build separates the cutoff selector from the 101-point diagnostic curve, uses integer keys, and replaces misleading stacked bars with clustered bars. Exact passenger and missing-cabin counts use text display measures; numeric measures are retained. Owner screenshots of corrected build 8eb38f9 on 3 December 2026 confirmed all ten pages and both maps render, exact counts display, clustered comparison bars render independently, and all four default confusion counts match the frozen holdout (144, 19, 39, 61). The full Python rebuild and PBIP generation also passed [CI](https://github.com/anton-shuleshov/titanic-survival-intelligence/actions/runs/47137828484). Non-default threshold selection, map interactions, explicit refresh and reopening the saved PBIX remain separate checks. The owner saved and uploaded `Titanic.pbix`. Run `python scripts/validate_pbix.py` after regenerating the PBIP to compare archive integrity, page order, visual types, field bindings and geographic geometry. The audit does not decode or execute the embedded VertiPaq model. When making changes, save the matching `Titanic.pbix` only after testing.

Historical aggregates and boat record mentions are not passenger-level joins or occupancy estimates. Model diagnostics are frozen research outputs, not modern operational predictions.
