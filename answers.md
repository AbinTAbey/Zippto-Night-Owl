# Business questions

| Slot | Question | Answer | SQL | Assumptions |
|---:|---|---|---|---|
| 1 | How many delivered orders remain after cleaning? | 316,981 | [q01](sql/m3/q01.sql) | Delivered, non-test parent orders across the full period. |
| 2 | Net GMV by city since launch, ranked. | Bengaluru 32,123,771.74, Mumbai 29,164,027.49, Gurugram 17,017,372.66, Hyderabad 16,815,852.52 | [q02](sql/m3/q02.sql) | Parent-date attribution. GMV less linked refunds. |
| 3 | Share of orders since launch that are night orders. | 16.89% | [q03](sql/m3/q03.sql) | IST creation time, midnight inclusive to 04:00 exclusive. |
| 4 | Average GMV of night and day orders since launch. | Night 475.08, Day 575.30 | [q04](sql/m3/q04.sql) | Gross basket value, before discounts and refunds. |
| 5 | On-time percentage for night and day orders since launch. | Day 66.58%, Night 80.31% | [q05](sql/m3/q05.sql) | Delivered minutes at or below promised minutes. |
| 6 | Contribution per night and day order since launch. | Night -21.52 (before shifts 48.71), Day 97.17 (before shifts 97.17) | [q06](sql/m3/q06.sql) | 22% × (GMV − discount) plus fee, less rider, packaging and all scheduled night shifts. Excludes refund reversal. The refund-adjusted view is INR -24.36 per night order. |
| 7 | City with the most negative contribution per night order. | Hyderabad -52.14 | [q07](sql/m3/q07.sql) | Same unadjusted-for-refunds contribution as Q6, with city shift costs. |
| 8 | Share of night customers placing two or more night orders. | 85.72%, alternative any-hour repeat 97.97% | [q08](sql/m3/q08.sql) | Two or more night orders divided by night-active customers. Alternative counts two or more orders at any hour among night-active customers. |
| 9 | Refunded GMV as a share of GMV for night and day. | Day 1.81%, Night 2.72% | [q09](sql/m3/q09.sql) | Absolute linked refunds divided by gross GMV, attributed to parent date. |
| 10 | How many duplicate order rows were removed? | 3,702 | [q10](sql/m3/q10.sql) | Exact duplicates plus additional rows removed after city and time normalization. |
| 11 | How many raw rows have UTC timestamps? | 102,224 | [q11](sql/m3/q11.sql) | Raw rows with explicit UTC Z suffix, including duplicates. |
| 12 | Night orders per assigned user by arm and percentage lift. | 0.7467 vs 0.6501, lift 14.85% | [q12](sql/m3/q12.sql) | All assigned users, including zero-order users. Lift is treatment/control minus one. |
