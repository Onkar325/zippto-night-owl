# Zippto Night Owl: analysis report
See outputs/answers.md for the 12 answers with queries and outputs/data_quality.csv for the full data quality log.
# Appendix A: data quality
| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate order_id (includes duplicated refunds) | 3,702 extra rows | Keep one, preferring the app copy |
| UTC timestamps (legacy_pos) | 102,224 raw rows (17,710 would fall in the wrong day/night period) | Add 5h30m; duplicate pairs then agree exactly |
| City spellings (13 variants) | 102,359 raw rows | Use the city of the store |
| Test orders (C_TEST_QA, INR 1) | 917 raw, 900 after de-duplication | Removed |
| Refunds as negative rows (id ends -R) | 10,005 | Joined to the original order |
| Cancelled orders | 8,661 | Excluded |
Counts: 340,249 raw, 336,547 de-duplicated, 335,647 without tests, 316,981 delivered.
# Appendix B: unit economics (INR per order, since launch)
| Line | Night | Day |
|---|---|---|
| GMV | 475.08 | 575.30 |
| Discount | 10.84 | 11.73 |
| Net revenue (22% after discount + fee) | 113.71 | 138.99 |
| Rider | 58.00 | 34.81 |
| Packaging | 7.00 | 7.00 |
| Night store | 70.23 | 0.00 |
| Contribution margin | -21.52 | 97.17 |
By city, night margin per order: Hyderabad -52.14, Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77. Full city by hour-band table: outputs/unit_economics.csv.
# Appendix C: experiment
Randomisation: 20,902 control and 21,098 free (sample ratio p=0.34), city mix p=0.49, pre-launch orders p=0.83 and GMV p=0.53. No imbalance found. NIGHT15 promo use is similar in both groups.
| Metric (per user unless stated) | Control | Free | Difference (95% CI) | p |
|---|---|---|---|---|
| Any night order | 21.18% | 21.53% | +0.35 pt (-0.43 to 1.14) | 0.38 |
| Night orders | 0.650 | 0.747 | +0.097 (0.067 to 0.126) | <0.001 |
| Night AOV (per order) | 474.54 | 475.54 | +0.99 (-4.21 to 6.19) | 0.71 |
| Night variable margin | 40.30 | 27.82 | -12.48 (-14.16 to -10.80) | <0.001 |
| Total variable margin | 371.84 | 364.37 | -7.47 (-13.77 to -1.16) | 0.02 |
Could it be wrong? Eight weeks may miss long-run effects; several metrics were tested without correction, so the total-margin p=0.02 is the weakest result; the city decision is a projection, not something the experiment tested.
# Appendix D: bonus
**Do night users order more by day?** Comparing night users with others would be biased, since heavy users do more of both. The randomised comparison shows free delivery did not clearly raise day orders (+0.033 per user, p=0.28). This does not prove night access has no effect.
**Forecast:** about 510 night orders a day for the next 4 weeks (recent weekday average, outputs/forecast.csv). It assumes current pricing and stores.
