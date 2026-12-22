"""Forecast post-launch demand in orders per assigned user."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

OUT = Path('report')
MODELS = ('Naive', 'Last-four mean', 'Linear trend', 'Damped trend')
SCENARIOS = {'Waiver continues': {'free_delivery': 0},
             'Waiver ends': {'control': 25},
             'Status quo': {'control': 25, 'free_delivery': 0}}


def predict(history, model, horizon):
    lead = np.arange(1, horizon + 1)[:, None]
    if model == 'Naive':
        return np.repeat(history[-1:], horizon, axis=0)
    if model == 'Last-four mean':
        return np.repeat(history[-4:].mean(axis=0, keepdims=True), horizon, axis=0)
    x = np.arange(len(history))
    slope = (x - x.mean()) @ history / ((x - x.mean()) ** 2).sum()
    level = history.mean(axis=0) + slope * (x[-1] - x.mean())
    step = lead if model == 'Linear trend' else np.cumsum(0.8 ** lead, axis=0)
    return np.maximum(level + slope * step, 0)


def build_forecast(db):
    daily = db.execute(Path('sql/forecast.sql').read_text()).df()
    assert daily.city_mismatches.sum() == 0, 'City exposure requires consistent customer and service cities.'
    daily = daily.drop(columns='city_mismatches')
    cities = sorted(daily.city.unique())
    keys = ['city', 'experiment_group']
    stratum = daily.groupby(keys).agg(assigned=('assigned','first'), orders=('orders','sum'),
        contribution=('contribution_excluding_fee','sum'), cost_per_night=('cost_per_night','first'))
    assert stratum.assigned.sum() == 42000
    daily_history=daily[['service_date','week',*keys,'orders']]
    daily_network=daily_history.groupby(['service_date','week','experiment_group'],as_index=False).orders.sum().assign(city='Network')
    pd.concat([daily_history,daily_network]).to_csv(OUT/'forecast_history_daily.csv',index=False)
    weekly = daily.groupby(['week', *keys],as_index=False).orders.sum()
    weekly_network=weekly.groupby(['week','experiment_group'],as_index=False).orders.sum().assign(city='Network')
    pd.concat([weekly,weekly_network]).to_csv(OUT/'forecast_history_weekly.csv',index=False)
    actual = weekly.pivot(index='week',columns=keys,values='orders').reindex(columns=stratum.index).to_numpy()
    exposure = stratum.assigned.to_numpy()
    rates = actual / exposure
    backtests = []
    for model in MODELS:
        fixed = predict(rates[:4],model,4)*exposure
        rolling = np.vstack([predict(rates[:i],model,1) for i in range(4,8)])*exposure
        for geo in ['Network',*cities]:
            mask=np.ones(len(exposure),dtype=bool) if geo=='Network' else stratum.index.get_level_values('city')==geo
            observed=actual[4:,mask].sum(axis=1)
            for method, forecast in [('Fixed origin',fixed),('Rolling origin',rolling)]:
                wape=np.abs(observed-forecast[:,mask].sum(axis=1)).sum()/observed.sum()
                backtests.append(dict(geography=geo,model=model,method=method,wape=wape))
    scores=pd.DataFrame(backtests)
    scores.to_csv(OUT/'forecast_backtest.csv',index=False)
    fixed_scores=scores.query("geography=='Network' and method=='Fixed origin'").set_index('model').wape
    rolling_scores=scores.query("geography=='Network' and method=='Rolling origin'").set_index('model').wape
    candidates=[m for m in MODELS[1:] if fixed_scores[m]<fixed_scores['Naive'] and rolling_scores[m]<rolling_scores['Naive']]
    selected=min(candidates,key=fixed_scores.get) if candidates else 'Naive'

    future=predict(rates,selected,4)
    sensitivity_rates=predict(rates,'Last-four mean',4).sum(axis=0)
    errors=rates[4:]-predict(rates[:4],selected,4)
    # Center residuals around the chosen point forecast, keeping each week together.
    errors-=errors.mean(axis=0)
    rng=np.random.default_rng(2026)
    draws=np.maximum(future+errors[rng.integers(0,4,size=(10000,4))],0)
    city_exposure=stratum.assigned.groupby('city').transform('sum').to_numpy()
    base_margin=(stratum.contribution/stratum.orders).to_numpy()
    city_index=stratum.index.get_level_values('city')
    arms=stratum.index.get_level_values('experiment_group')
    records=[]
    sensitivity=[]
    for scenario,fees in SCENARIOS.items():
        target=exposure if scenario=='Status quo' else city_exposure
        active=arms.isin(fees)
        contribution=base_margin+np.array([fees.get(arm,0) for arm in arms])
        for geo in ['Network',*cities]:
            mask=active & ((city_index==geo) if geo!='Network' else True)
            cost=stratum.loc[mask].groupby('city').cost_per_night.first().sum()*7
            if scenario!='Status quo':
                sensitivity_orders=sensitivity_rates[mask]*target[mask]
                sensitivity_before=sensitivity_orders @ contribution[mask]
                sensitivity.append(dict(scenario=scenario,geography=geo,model='Last-four mean',
                    window='Weeks 13-16',refund_treatment='Refund-adjusted',
                    orders=sensitivity_orders.sum(),margin_before_shifts=sensitivity_before,
                    shift_cost=4*cost,margin_after_shifts=sensitivity_before-4*cost))
            point=future[:,mask]*target[mask]
            simulations=draws[:,:,mask]*target[mask]
            weekly_orders=point.sum(axis=1)
            simulated_orders=simulations.sum(axis=2)
            before=point @ contribution[mask]
            simulated_before=simulations @ contribution[mask]
            for idx,period in enumerate([17,18,19,20,'Four weeks']):
                if period=='Four weeks':
                    orders, dist, margin, margin_dist, fixed=(weekly_orders.sum(),simulated_orders.sum(axis=1),
                        before.sum(),simulated_before.sum(axis=1),4*cost)
                else:
                    orders,dist,margin,margin_dist,fixed=(weekly_orders[idx],simulated_orders[:,idx],
                        before[idx],simulated_before[:,idx],cost)
                low,high=np.quantile(dist,[.1,.9])
                margin_low,margin_high=np.quantile(margin_dist-fixed,[.1,.9])
                records.append(dict(scenario=scenario,geography=geo,period=period,model=selected,
                    orders=orders,orders_p10=low,orders_p90=high,margin_before_shifts=margin,
                    shift_cost=fixed,margin_after_shifts=margin-fixed,margin_after_p10=margin_low,margin_after_p90=margin_high))
    forecast=pd.DataFrame(records)
    for _, group in forecast.groupby(['scenario','period']):
        network_row=group[group.geography=='Network'].iloc[0]
        for field in ['orders','margin_before_shifts','shift_cost','margin_after_shifts']:
            assert np.isclose(network_row[field],group.loc[group.geography!='Network',field].sum())
    forecast.to_csv(OUT/'forecast.csv',index=False)
    pd.DataFrame(sensitivity).to_csv(OUT/'forecast_sensitivity.csv',index=False)
    pd.DataFrame(future,index=pd.Index(range(17,21),name='week'),columns=stratum.index).stack(keys).rename(
        'orders_per_assigned_user').reset_index().to_csv(OUT/'forecast_arm_rates.csv',index=False)
    projected_daily=forecast[forecast.period!='Four weeks'].loc[:,['scenario','geography','period','orders']].rename(columns={'period':'week'})
    dates=pd.DataFrame({'date':pd.date_range(daily.service_date.max()+pd.Timedelta(days=1),periods=28),
                        'week':np.repeat(np.arange(17,21),7)})
    projected_daily=projected_daily.merge(dates,on='week')
    projected_daily['orders']/=7
    projected_daily.to_csv(OUT/'forecast_daily.csv',index=False)
    network=daily.groupby('service_date').orders.sum()
    from scipy.stats import chisquare
    weekday_p=chisquare(network.groupby(network.index.day_of_week).sum()).pvalue
    pd.DataFrame([dict(weekday_p=weekday_p,history_weeks=weekly.week.nunique(),
                       assigned=exposure.sum(),selected=selected)]).to_csv(OUT/'forecast_metadata.csv',index=False)
    draw_chart(weekly_network,forecast)


def draw_chart(history,forecast):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig,ax=plt.subplots(figsize=(7,2.8),layout='constrained')
    actual=history.groupby('week').orders.sum()
    ax.plot(actual.index,actual,'o-',label='Observed (half waived)',color='#142d3a')
    subset=forecast[(forecast.geography=='Network')&(forecast.period!='Four weeks')]
    for (scenario,data),color in zip(subset.groupby('scenario'),['#51667b','#00796f','#a64832'],strict=True):
        weeks=data.period.astype(int).to_numpy()
        ax.plot(weeks,data.orders,'o--',label=scenario,color=color)
        ax.fill_between(weeks,data.orders_p10,data.orders_p90,color=color,alpha=.13)
    ax.set(xlabel='Study week',ylabel='Night orders',xticks=range(actual.index.min(),int(subset.period.astype(int).max())+1))
    ax.legend(frameon=False,ncols=2,fontsize=8)
    ax.spines[['top','right']].set_visible(False)
    fig.savefig(OUT/'forecast.png',dpi=170)
    plt.close(fig)


if __name__=='__main__':
    with duckdb.connect() as connection:
        build_forecast(connection)
