"""Refresh Stage 1 outputs from the cleaned tables."""
from pathlib import Path
from zipfile import ZipFile

import duckdb
import pandas as pd
from scipy.stats import chisquare, ttest_ind


def refresh(db):
    def query(path):
        return db.execute(Path(path).read_text(encoding='utf8')).df()

    bonus = query('sql/bonus_a.sql')
    effects = pd.read_csv('report/experiment.csv').set_index('metric')
    for metric, label in [('day_orders', 'Post-launch ITT'), ('day_change', 'Pre/post DiD')]:
        row = effects.loc[metric]
        bonus = pd.concat([bonus, pd.DataFrame([dict(comparison='Effect', cohort=label,
            effect=row.effect, low=row.low, high=row.high, p=row.p)])], ignore_index=True)
    observed = db.execute("""select experiment_group,
        count(*) filter(where week>0 and band!='00-04') -
        count(*) filter(where week<=0 and band!='00-04') as change
        from read_parquet('data/clean/fact.parquet') group by customer_id,experiment_group""").df()
    treatment=observed.loc[observed.experiment_group=='free_delivery','change']
    control=observed.loc[observed.experiment_group=='control','change']
    restricted=ttest_ind(treatment,control,equal_var=False)
    interval=restricted.confidence_interval()
    bonus=pd.concat([bonus,pd.DataFrame([dict(comparison='Selected users',
        cohort='Pre/post DiD, any delivery',users=len(observed),
        effect=treatment.mean()-control.mean(),low=interval.low,high=interval.high,
        p=restricted.pvalue)])],ignore_index=True)
    bonus.to_csv('report/bonus_a.csv', index=False)
    query('sql/night_volume.sql').to_csv('report/night_volume.csv', index=False)

    specs = [
        ('Orders, GMV and AOV by city, IST band and week', 'Gross basket before discounts and refunds. Repeated and test deliveries inflate raw GMV.'),
        ('Refund and cancellation rates by city and IST band', 'Use normalized event rows for cancellations and linked refunds for delivered parents. Raw refund events cannot serve as parent counts.'),
        ('On-time rate by city, night versus day', 'Delivered and timed only. Raw duplicates weight deliveries multiple times and UTC shifts the band.'),
        ('SAVE15 and NIGHT15 use by arm and band', 'Count promo codes on unique delivered parents. Raw counts also include non-deliveries and duplicate events.'),
        ('Orders per scheduled store-night and zero-order share', 'Include every scheduled night even with zero orders. A raw order-only grouping omits empty shifts.'),
        ('Best and worst stores and riders by on-time rate', 'Use observed delivery times, preserve ties and report sample sizes. Raw repeats can change rankings.'),
        ('30-day repeat rate by arm', 'Cohort on first post-launch delivery with 30 observable days. Raw repeats can count the same delivery twice.'),
        ('Night orders from new and existing customers', 'New means signed up on or after launch. Raw tests and mixed time zones distort counts.'),
        ('Peak local hour and discount cost per order by city', 'Rank by cleaned volume. Discount per order includes zero-discount deliveries. Raw UTC hours and duplicates can move peaks.'),
    ]
    lines = ['# Question bank', '', 'Run each DuckDB query from the repository root. The answer column shows representative cleaned results and the linked CSV contains the full breakdown.', '',
             '| Question | Answer | Raw versus cleaned | SQL |', '|---|---|---|---|']
    paths = sorted(Path('sql/qbank').glob('*.sql'))
    Path('report/qbank').mkdir(exist_ok=True)
    for i, (path, (question, contrast)) in enumerate(zip(paths, specs, strict=True)):
        result = query(path)
        output = Path('report/qbank') / (path.stem + '.csv')
        result.to_csv(output, index=False)
        samples = [
            lambda d: f'{d.orders.sum():,} orders, INR {d.gmv.sum():,.0f} GMV, INR {d.gmv.sum()/d.orders.sum():.2f} AOV.',
            lambda d: f'Network refund rate {d.refunded.sum()/d.delivered.sum():.2%}, cancellation rate {d.cancelled.sum()/d.attempts.sum():.2%}.',
            lambda d: ', '.join(f'{key} {(rows.on_time*rows.measured).sum()/rows.measured.sum():.2%}' for key, rows in d.groupby('period')),
            lambda d: ', '.join(f'{key} {value:,} orders' for key,value in d.groupby('promo_code').orders.sum().items()),
            lambda d: f'{d.iloc[-1].orders_per_night:.2f} orders per scheduled night, {d.iloc[-1].zero_share:.2%} zero-order nights.',
            lambda d: ', '.join(f'{r.id} {r.on_time:.1%} ({r.measured:,})' for r in d.itertuples()),
            lambda d: ', '.join(f'{r.experiment_group} {r.repeat_30d:.2%} ({r.eligible:,} eligible)' for r in d.itertuples()),
            lambda d: ', '.join(f'{r.cohort} {r.orders:,}' for r in d.itertuples()),
            lambda d: ', '.join(f'{r.city} {r.hour:02d}:00, INR {r.discount_per_order:.2f}/order at peak' for r in d[d.hour_rank==1].itertuples()),
        ]
        lines.append(f'| {question} | {samples[i](result)} [Full answer]({output.as_posix()}) | {contrast} | [{path.name}]({path.as_posix()}) |')
    Path('qbank.md').write_text('\n'.join(lines)+'\n',encoding='utf8')

    # Compare delivered weekly volumes and check raw assertions using the original ZIP.
    dow = db.execute("""select dayofweek(service_date) weekday,count(*) orders
        from read_parquet('data/clean/fact.parquet') where week between 1 and 8 and band='00-04'
        group by 1 order by 1""").df()
    dow['uniform_p']=chisquare(dow.orders).pvalue
    dow.to_csv('report/night_weekday.csv',index=False)
    fees=db.execute("""select case when band='00-04' then 'Night' else 'Day' end period,
        experiment_group,delivery_fee,count(*) orders from read_parquet('data/clean/fact.parquet')
        where week between 1 and 8 group by all order by 1,2,3""").df()
    fees.to_csv('report/fee_check.csv',index=False)
    with ZipFile('zippto_night_owl_v1.zip') as archive:
        orders=pd.read_csv(archive.open('orders.csv'))
        tests=orders[orders.is_test]
        print('ZIP members:', sorted(archive.namelist()))
        print('Test rows and distinct IDs:',len(tests), tests.order_id.nunique(), tests.customer_id.unique())
        print('Repeated IDs logged in both systems:',
              (orders.groupby('order_id').source_system.nunique()>1).sum())
    print(dow.to_string(index=False))
    print(fees.to_string(index=False))


if __name__=='__main__':
    with duckdb.connect() as connection:
        refresh(connection)
