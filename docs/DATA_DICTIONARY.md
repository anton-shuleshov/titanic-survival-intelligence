# Data dictionary

| Source field | Interpretation |
|---|---|
| pclass | Recorded passenger class, 1–3 |
| survived | Recorded binary outcome |
| name | Recorded name, not a unique identifier |
| sex | Recorded sex categories |
| age | Recorded age in years; fractional values for infants |
| sibsp | Recorded siblings/spouses aboard |
| parch | Recorded parents/children aboard |
| ticket | Recorded ticket label, string |
| fare | Recorded fare, historical monetary value; unit/booking interpretation needs source confirmation |
| cabin | Recorded cabin designation(s), often absent |
| embarked | Recorded embarkation code |
| boat | Post-event lifeboat information; not a predictor |
| body | Post-event body identifier; not a predictor |
| home.dest | Free-text home/destination, not verified nationality |

Derived: `passenger_id` is the row surrogate; `ticket_group` maps identical ticket labels to surrogate identifiers; `ticket_size` is count of records with that label; `family_size` = sibsp + parch + 1; `family_band` = no listed relatives, 2–4, 5+; `age_band` uses half-open bins 0–12, 12–18, 18–30, 30–45, 45–60, 60+ with explicit Unknown; `fare_per_listed_ticket_member` is fare divided by ticket record count; `cabin_recorded`, `age_missing` are presence flags.

The aggregate cube contains class, sex, listed family band and age band, plus `n` and `survived`. Rows are disjoint groups. Survival rate must be calculated as SUM(survived)/SUM(n), not mean of row rates. Small cohorts should be interpreted cautiously.
