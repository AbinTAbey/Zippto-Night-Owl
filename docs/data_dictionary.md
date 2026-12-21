# Source dictionary
Inferred from the delivered archive. Ranges include raw anomalies. Text ranges are lexical. Blanks are SQL NULL. Order time is creation time. All monetary fields use INR.

## cost_rider_by_hour (24 rows)
One price per IST clock hour (0 through 23), per delivered order.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| hour | BIGINT | 0 | 0.000 | 24 | 0 | 23 |
| rider_cost_per_order | DOUBLE | 0 | 0.000 | 3 | 34.0 | 58.0 |

## customers (42,000 rows)
One customer per customer_id. City is home city. signup_date is recorded registration date.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| customer_id | VARCHAR | 0 | 0.000 | 42000 | C000000 | C041999 |
| city | VARCHAR | 0 | 0.000 | 4 | Bengaluru | Mumbai |
| signup_date | DATE | 0 | 0.000 | 400 | 2025-06-30 | 2026-08-03 |

## experiment_assignment (42,000 rows)
One assignment per customer_id. assigned_at is the start date.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| customer_id | VARCHAR | 0 | 0.000 | 42000 | C000000 | C041999 |
| experiment_group | VARCHAR | 0 | 0.000 | 2 | control | free_delivery |
| assigned_at | DATE | 0 | 0.000 | 1 | 2026-09-28 | 2026-09-28 |

## orders (340,249 rows)
One source event per export row. order_id can recur. Refund events have their own suffixed ID.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| order_id | VARCHAR | 0 | 0.000 | 336547 | O0000000 | T0324914 |
| customer_id | VARCHAR | 0 | 0.000 | 40403 | C000000 | C_TEST_QA |
| store_id | VARCHAR | 0 | 0.000 | 28 | SBEN00 | SMUM06 |
| rider_id | VARCHAR | 0 | 0.000 | 240 | RBEN000 | RMUM059 |
| city | VARCHAR | 0 | 0.000 | 13 | BLR | mumbai |
| created_at | VARCHAR | 0 | 0.000 | 333070 | 2026-08-03 06:00:31 | 2026-11-23 04:33:26 |
| source_system | VARCHAR | 0 | 0.000 | 2 | app | legacy_pos |
| status | VARCHAR | 0 | 0.000 | 3 | CANCELLED | REFUNDED |
| gmv | DOUBLE | 0 | 0.000 | 105242 | -3166.67 | 4088.4 |
| discount | DOUBLE | 0 | 0.000 | 5120 | 0.0 | 75.0 |
| delivery_fee | DOUBLE | 0 | 0.000 | 3 | 0.0 | 25.0 |
| promo_code | VARCHAR | 280899 | 82.557 | 2 | NIGHT15 | SAVE15 |
| promised_minutes | BIGINT | 0 | 0.000 | 2 | 10 | 15 |
| delivered_minutes | DOUBLE | 18921 | 5.561 | 24 | 4.0 | 27.0 |
| is_test | BOOLEAN | 0 | 0.000 | 2 | False | True |

## riders (240 rows)
One rider per rider_id. City is the rider base.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| rider_id | VARCHAR | 0 | 0.000 | 240 | RBEN000 | RMUM059 |
| city | VARCHAR | 0 | 0.000 | 4 | Bengaluru | Mumbai |

## stores (28 rows)
One store per store_id. night_enabled determines fixed nightly cost.

| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |
|---|---|---:|---:|---:|---|---|
| store_id | VARCHAR | 0 | 0.000 | 28 | SBEN00 | SMUM06 |
| city | VARCHAR | 0 | 0.000 | 4 | Bengaluru | Mumbai |
| night_enabled | BOOLEAN | 0 | 0.000 | 2 | False | True |

## cost_sheet.json
One policy record. Values used directly in params.

{
  "gross_margin_on_goods": 0.22,
  "packaging_cost_per_order": 7.0,
  "night_store_cost_per_store_per_night_inr": 2300.0,
  "notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."
}

## Order fields
customer_id, store_id and rider_id join their respective dimensions. city is the source spelling. created_at and source_system jointly encode the IST creation instant. status separates deliveries, cancellations and refund postings. gmv is gross basket value or signed refund. discount reduces merchandise sales. delivery_fee is collected revenue. promo_code is optional. promised_minutes is the SLA and delivered_minutes the elapsed duration. is_test flags test traffic.