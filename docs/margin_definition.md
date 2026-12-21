# Contribution in INR

Official Q6 excludes refund reversals and deducts all scheduled night shifts, including any with zero orders. The report and CFO memo use the refund-adjusted view, reversing linked refunds at the goods margin rate. See `sql/m3/q06.sql` and `report/m3_margin.csv` for Q6.
Use delivered, non-test parent orders, attributed to placement in IST. The rider schedule joins on integer local hour. Packaging applies once even when a subsequent refund reverses part of the sale. The supplied 22% goods margin already represents retained merchandise revenue.

1. Gross merchandise value is the original positive basket. Net goods sales = GMV − recorded discount − absolute linked refund.
2. Goods revenue = 0.22 × net goods sales. The sheet specifies a goods rate and omits a separate refund accounting rule. Assume refunds reverse merchandise sales at that rate. A face-value cash loss would reduce contribution further if suppliers do not share refund costs.
3. Add actual collected delivery fee. For a night control order the reference is INR 25. The waiver is reference minus actual. Keep it visible in the bridge. Subtracting it again would double-count it. Outside night, INR 15 is a comparison rate, and the difference includes any other reductions.
4. Variable contribution = goods revenue + actual fee − rider cost − INR 7 packaging. Corporate overhead, cancellation costs, taxes and unrecorded costs are outside the sheet.
5. Every enabled store incurs INR 2,300 per night throughout the 56-day post period. Divide by deliveries at that store on that calendar night. Zero-delivery nights still count in city P&L. No observation has an idle store-night here. All filters inherit the original allocation.
6. Break-even volume = nightly fixed cost / mean contribution before fixed cost at the observed mix. Round up to a whole order when setting an operating target. The low/high scenarios change the fixed charge by ±25%. Pooling all fixed charges within city instead changes individual allocations while preserving that city's total. Zero fixed cost represents already-committed capacity.
7. Experiment economics show allocated and variable outcomes per **assigned** user. At fixed capacity, use the latter for a fee-policy decision. Allocation shifts part of a common bill from control to treatment when their order volumes differ.

See sql/clean.sql, sql/economics.sql, sql/night.sql and sql/users.sql. The full city/hour bridge is report/economics.csv. Each band is left-inclusive, right-exclusive, using the creation hour. Hour 04 belongs to the morning band. Pre-launch dates are included in dashboard history; operating P&L compares the post-launch period.

## Goods margin sensitivity

The notes field of data/raw/cost_sheet.json specifies 22% x (GMV - discount) + delivery fee and charges every enabled store-night since launch. Applying the rate to linked refunds is an accounting assumption.

Network average in INR per post-launch night delivery. Fees, discounts, refunds, fulfillment costs and the shift schedule are identical across rows.

| Scenario | Goods margin | Before shifts | After shifts |
|---|---:|---:|---:|
| No-COGS strawman (not economically meaningful) | 100% | +397.90 | +327.67 |
| Lower margin | 18% | +27.82 | -42.42 |
| Cost sheet | 22% | +45.87 | -24.36 |
| Higher margin | 26% | +63.92 | -6.31 |

Night orders cover variable costs in all four scenarios. At goods margins of 18%, 22% and 26%, the network loses money after store shifts. The sign reverses when the literal brief credits every rupee of net merchandise sales and omits the cost of goods sold. The network breaks even at a goods margin of 27.40%, holding volume, fees and costs fixed.

The schedule covers 16 enabled stores x 56 nights = 896 store-nights.

Source: `sql/goods_margin_sensitivity.sql` and `report/night.csv`.
