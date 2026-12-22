# Night demand forecast

Run `python src/forecast.py` from the repository root. [SQL](../sql/forecast.sql) counts cleaned night deliveries from study weeks 9–16 by date, city and assignment arm. It builds a complete calendar including any zero-order dates. Forecasts cover weeks 17–20. Daily projections divide each weekly estimate equally across seven days, consistent with the observed weekday test. Historical files contain both city and network rows.

The models fit weekly orders per assigned user by city and arm. The naive model repeats the last observed rate. The four-week mean averages the latest four observations. Linear trend fits ordinary least squares. Damped trend uses the same fitted endpoint and discounts successive slope increments by a factor of 0.8. Negative rate forecasts are floored at zero.

Fixed-origin WAPE trains on weeks 9–12 and predicts 13–16. Rolling-origin WAPE predicts the same four weeks one ahead using data available before each target week. WAPE divides total absolute error by total actual orders after summing strata for the relevant geography. Model selection compares network status quo WAPE and requires improvement over naive on both backtests. See [backtest results](../report/forecast_backtest.csv).

For universal waiver or paid delivery, each city's arm rate is multiplied by the city's entire assigned population. The network adds these city estimates across 42,000 users. Status quo keeps the original randomized counts. Forecast contribution uses each city and arm's historical refund-adjusted contribution per order excluding fees, then adds INR 0 for waived orders or INR 25 for paid orders. Each network scenario pays INR 2,300 × 16 stores × 28 nights.

The 80% model-based intervals use percentile bounds from resampling the four fixed-origin holdout residual vectors, centered by city and arm around the final point forecast. Each vector preserves contemporaneous dependence across cities and arms. Future week draws are independent. Four-week endpoints come from simulated totals. With only eight weeks of history, the residual sample is small and coverage is unvalidated. There was no clear day-of-week pattern and arm volumes converged by week 16. Nobody in the experiment had the waiver withdrawn. The paid scenario assumes the control arm's rate and order mix transfer to formerly treated users. The intervals exclude that policy uncertainty.

The [last-four-week sensitivity](../report/forecast_sensitivity.csv) uses mean arm rates from weeks 13–16 with the same refund-adjusted margin and shift schedule. Ending the waiver still improves projected contribution in each city and network-wide.

[Weekly and four-week forecasts](../report/forecast.csv) · [Daily projections](../report/forecast_daily.csv) · [Arm rates](../report/forecast_arm_rates.csv) · [Daily history](../report/forecast_history_daily.csv) · [Weekly history](../report/forecast_history_weekly.csv) · [Chart](../report/forecast.png)
