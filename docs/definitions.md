# Metric definitions

- **Order** is a delivered, non-test parent after semantic deduplication. The raw ledger contains 340,249 rows, falling to 339,116 after exact deduplication and 336,547 after normalization. The clean fact contains 316,981 deliveries. Raw delivered-row GMV is INR 181,599,936 versus INR 179,631,206 in the fact. See [reconciliation](../report/reconciliation.csv).
- **Time** uses placement time in Asia/Kolkata. Naive app timestamps are IST. Convert legacy UTC timestamps to IST. Night covers hours 00–03 inclusive. Other bands are 04–09, 10–15, 16–19 and 20–23. Week 1 starts on 28 Sep 2026 and corresponds to study week 9.
- **GMV** is gross parent basket value before discount and refund. **AOV** is GMV divided by delivered orders. Discount cost per order divides total discount by all delivered orders, including orders with no discount.
- **Refund** is a signed posting linked by the parent ID. The absolute amount reduces merchandise sales without charging fulfillment again. Refund rate uses refunded delivered parents over all delivered parents. Cancellation rate uses cancellations over deliveries plus cancellations, with both sets deduplicated and stripped of tests.
- **Margin** holds shifts fixed by default for the trial and dashboard. The accounting view allocates cost across deliveries at each store-night. See [margin definition](margin_definition.md).
- **On-time** is delivered minutes at or below promised minutes among delivered orders with observed durations.
- **Repeat rate** is the share of customers in the dashboard filter with at least two deliveries in that filter. The question bank's 30-day rate starts at the first post-launch delivery, includes only users with 30 observable days, and counts a second delivery within that window.
- **Experiment rates** include all assigned users, even those with zero orders. Night conversion is the share with any delivered night order. Orders and margin per user divide by assigned users. AOV is order-weighted and its uncertainty clusters by user.
- **Store-night** means one scheduled date for one enabled store. The denominator includes zero-order nights. Peak hour counts delivered orders and retains ties. New customers signed up on or after launch.

## Source checks

The ZIP has seven members. Promo codes are fields on order rows. The raw ledger contains 917 flagged test rows across 900 distinct order IDs, all for `C_TEST_QA`. After exact deduplication, normalization removes 2,569 more rows. Of the repeated order IDs, 1,547 are represented in both source systems. City-only variants explain the remaining reduction. See [cleaning log](../report/cleaning_log.csv) and [source checks](../src/stage1.py).

In the post-launch period, the delivery fee is INR 15 for both arms during the day and INR 25 for control versus zero for treatment at night. Network night volumes by weekday show no clear departure from an equal-volume profile in the observed weeks. See [fee counts](../report/fee_check.csv), [night volume by arm](../report/night_volume.csv) and [weekday counts](../report/night_weekday.csv).
