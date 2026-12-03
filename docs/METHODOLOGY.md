# Methodology and model card

## Research design
Single historical passenger extract; no crew coverage is asserted. The outcome is `survived` as recorded by the supplied source. The raw file has 1,310 parsed rows, one completely empty; retain 1,309. Repeated names are not unique IDs. Unknown age remains explicit in descriptive summaries, and missing ages are not zero. All source-derived results use the uploaded teaching dataset only.

## Group dependence
Identical recorded ticket labels define a proxy group, not a verified family or booking. For all unordered passenger pairs in the same label, calculate the fraction with identical recorded outcomes. Conditional permutation independently shuffles outcome labels within class × sex × age-band strata (including unknown ages), 3,000 times, preserving outcome counts per stratum. The one-sided Monte Carlo p-value uses `(1 + exceedances)/(1 + permutations)`. Groups with more members contribute more pairs; exchangeability within strata is an assumption, and the analysis does not prove causal effects. Ticket labels may be reused. Family size is 1 + sibsp + parch; it is not group size.

## Adjusted association
Complete-case logistic regression with class × sex, age per 10 years, and listed family-band terms; cluster-robust covariance by ticket label. Report odds ratios and 95% confidence intervals. Small-family association is inconclusive after adjustment. Age missingness can introduce selection bias; no causal claims or correction for multiple exploratory comparisons. Class coefficients in the interaction model refer to the female reference level, not all passengers.

## Predictive evaluation
Five fixed candidate pipelines including a prior-only baseline. Split the whole dataset using the first fold of five-fold stratified group splitting, seed 1912. Compare candidates on training only with five-fold stratified grouped CV (seed 1913). Choose the highest mean training CV ROC-AUC; evaluate only the chosen candidate on the held-out ticket groups. Median imputation, missingness indicators, standardization and most-frequent/one-hot categorical encoding are fit inside pipelines. The raw ticket ID is not a predictor. Ticket size and fare divided by ticket size assume the full manifest is available before prediction; the derived fare is a proxy, not a verified per-person price. No boat, body, names, cabin or destination in predictors. Feature block permutation is descriptive and may generate unrealistic combinations; not causal. Holdout bootstrap resamples ticket groups; it reflects conditional test-sample uncertainty, not all model selection or data-source uncertainty. Fixed 0.5 threshold. Random-row CV is a sensitivity diagnostic, not model selection. No external validation; no real-world use.

## Provenance and reproducibility
Input: Inholland teaching extract supplied by the project owner, who confirms permission to redistribute it. Audit contains the input SHA-256. Python dependencies pinned to tested versions; minor numerical differences across platforms possible. The R workflow is configured for independent descriptive verification; see its execution result. The native ten-page Power BI report is generated from the same frozen research outputs and was rendered in Windows; see [BI guide](POWER_BI.md). CI validates the existing outputs, rebuilds Python and the PBIP, and compares the saved PBIX report metadata. It does not execute the saved VertiPaq model.

## Extensions

Ticket economics compares sum across rows, sum across distinct ticket/fare combinations and sums of one minimum or maximum observed fare per label. Repeated labels and differing fares are not resolved as true bookings. Do not describe the figures as audited revenue.

Graph edges link identical ticket labels and shared exact whitespace-separated cabin tokens, not inferred surnames or unverified kinship. Connected components use the union of edge sets. Edge counts overlap across types. The larger component split is a separate sensitivity experiment with a different held-out population; no model selection on that holdout. The original ticket split may share cabin-connected components and is labeled accordingly. Neither split proves full independence.

Fixed-model threshold diagnostics are exploratory on the original holdout; no threshold is optimized. Calibration uses five equal-width bins. Subgroup diagnostics report denominators and undefined rates; small samples and historical bias prevent fairness conclusions. Feature removal/imputation experiments use the original training groups only. Interventional SHAP for the linear model is exact in transformed log-odds space using the training transformed feature mean as reference. Grouped contributions sum to the predicted logit; this is not conditional SHAP or causal attribution. Individual examples are anonymous score percentiles, not a user-facing survival simulator.

The operational section uses post-event boat labels descriptively only; labels can be multiple, missing or appear on non-survivor records. Separate British design-capacity figures and independent R crew aggregates are not merged with passenger records. See SOURCES.md.
