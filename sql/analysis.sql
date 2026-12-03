-- Run against data/derived/titanic_local.sqlite.
-- 1. Class / sex survival, with denominators.
SELECT pclass, sex, COUNT(*) AS n, SUM(survived) AS survivors,
       ROUND(100.0 * AVG(survived), 2) AS survival_pct
FROM passengers GROUP BY pclass, sex ORDER BY pclass, sex;

-- 2. Family-size patterns within class.
SELECT pclass, family_band, COUNT(*) AS n, SUM(survived) AS survivors,
       ROUND(100.0 * AVG(survived), 2) AS survival_pct
FROM passengers GROUP BY pclass, family_band ORDER BY pclass, family_band;

-- 3. Shared-ticket labels (not necessarily families or bookings).
SELECT CASE WHEN t.ticket_size > 1 THEN 'Shared' ELSE 'Single record' END AS ticket_type,
       COUNT(*) AS n, ROUND(100.0 * AVG(p.survived), 2) AS survival_pct
FROM passengers p JOIN tickets t ON p.ticket_group = t.ticket_group
GROUP BY ticket_type;

-- 4. Outcome concordance within ticket labels, each unordered pair once.
SELECT COUNT(*) AS pairs, AVG(CASE WHEN a.survived=b.survived THEN 1.0 ELSE 0.0 END) AS concordance
FROM passengers a JOIN passengers b ON a.ticket_group=b.ticket_group AND a.passenger_id<b.passenger_id;

-- 5. Missingness by class.
SELECT pclass, COUNT(*) AS n, SUM(age_missing) AS age_missing,
       SUM(1-cabin_recorded) AS cabin_missing
FROM passengers GROUP BY pclass;
