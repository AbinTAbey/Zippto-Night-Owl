# Walkthrough
## Why normalize before deduplication?
Convert UTC timestamps to IST and standardize city names before comparing records. This lets one delivery logged in two representations count once. After removing exact copies, normalization collapses 2,569 additional rows. City spelling variants contribute to that count. Use creation time to place each delivery in its hour band.
## Worked delivery O0165463
Store SHYD03 fulfilled 29 night deliveries on 2026-09-30. Its INR 2,300.00 shift therefore contributed INR 79.31 of cost to this delivery.

Hyderabad, 2026-09-30 01:05:34 IST. All amounts below are INR. See [worked order](../report/worked_order.csv).

1. Subtract the 41.02 discount and 87.50 linked refund from the 273.44 basket to get 144.92 in net goods sales.
2. Retain 22% of net goods sales (31.88) and add the collected fee (0.00 after the waiver).
3. Deduct rider cost (58.00) and packaging (7.00) to get -33.12 before shifts.
4. Deduct this order's share of the store shift (79.31) to get -112.43 in refund-adjusted contribution. Q6 separately uses the brief definition, which omits refund reversals.
## Average night order waterfall (INR)

All 29,343 post-launch night deliveries. Each step divides a network total by delivered orders. Figures round only for display. Source: sql/economics.sql.

| Step | Change | Running amount |
|---|---:|---:|
| Gross basket | +475.08 | 475.08 |
| Discount | −10.84 | 464.24 |
| Linked refund | −12.92 | 451.32 |
| Cost of goods at the supplied margin | −352.03 | 99.29 |
| Reference delivery fee | +25.00 | 124.29 |
| Fee waived | −13.42 | 110.87 |
| Rider | −58.00 | 52.87 |
| Packaging | −7.00 | 45.87 |
| Store shift | −70.23 | -24.36 |

## How could the experiment be wrong?
- SRM and baseline selection: check report/assignment.csv city and overall, plus pre_orders and pre_gmv in experiment.csv. Equal counts do not prove unobserved balance. Use all assigned users including zero-order users.
- Contamination: no dual-arm IDs or night fee/arm mismatches. Shared households, spillovers and store congestion are unobserved.
- Policy transfer: the trial compares assigned cohorts. The paid forecast assumes formerly waived users behave like controls, since nobody in the trial had the waiver withdrawn.
- Novelty: weekly conversion slope declines. There is no follow-up beyond eight weeks. Weekly intervals are pointwise; primary inference is cumulative night conversion.
- Selection and power: AOV is order-weighted. Resample-equivalent delta inference clusters on user. Conditional baskets may change composition. City slices are smaller and exploratory. Secondary p-values are unadjusted.
- Substitution: day orders show +0.03 (95% CI -0.03 to +0.09) per assigned user; pre/post daytime difference-in-differences is +0.04 (95% CI -0.01 to +0.09). Neither resolves small displacement.
- Accounting: fixed shares change with volume and interference. Compare all-hours variable margin at fixed capacity. Cost changes at scale could alter the decision.
- Measurement: delivery duration proxies for on-time, with no actual delivery timestamps, sessions, inventory, ordered items or promo master. Fulfilled-user conversion includes supply failures. Stockout-adjusted demand and offer exposure cannot be identified.
- Source trace: sql/clean.sql, sql/users.sql, sql/weekly.sql, report/cleaning_log.csv, report/time_check.csv and src/experiment.py.
