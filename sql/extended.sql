-- Run after scripts/analyze.py and scripts/extend.py.
SELECT size, outcome, COUNT(*) AS component_count FROM network_components GROUP BY size,outcome ORDER BY size,outcome;
SELECT p.pclass, COUNT(*) AS records, AVG(p.survived) AS observed_survival, AVG(p.cabin_recorded) AS cabin_coverage FROM passengers p GROUP BY p.pclass;
SELECT SUM(fare) AS passenger_row_sum FROM passengers;
SELECT SUM(fare) AS distinct_ticket_fare_sum FROM (SELECT DISTINCT ticket_group,fare FROM passengers WHERE fare IS NOT NULL);
SELECT SUM(fare_min) AS one_minimum_per_ticket FROM (SELECT ticket_group,MIN(fare) AS fare_min FROM passengers GROUP BY ticket_group);
SELECT boat, design_capacity_british_inquiry, passenger_records_mentioning, multi_label_records FROM boat_records;
