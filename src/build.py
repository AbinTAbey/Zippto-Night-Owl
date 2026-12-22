from pathlib import Path
import os
import json
import sys
import zipfile
import duckdb
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
RAW, CLEAN, REPORT = Path('data/raw'), Path('data/clean'), Path('report')
SQL = Path('sql')
if len(sys.argv) > 1:
    with zipfile.ZipFile(sys.argv[1]) as archive:
        for name in ('orders.csv','stores.csv','customers.csv','riders.csv','experiment_assignment.csv','cost_rider_by_hour.csv','cost_sheet.json'):
            target = RAW / name
            content = archive.read(name)
            if target.exists() and target.read_bytes() != content:
                raise ValueError(f'Existing raw file differs: {name}')
            if not target.exists():
                target.write_bytes(content)
db = duckdb.connect()
def query(sql):
    return db.execute(sql).df()
def save(name, df):
    df.to_csv(REPORT / (name+'.csv'), index=False)
def script(name):
    return (SQL/(name+'.sql')).read_text()
def table(name):
    return query('select * from '+name)
cost = json.loads((RAW/'cost_sheet.json').read_text())
dictionary = ['# Source dictionary','Inferred from the delivered archive. Ranges include raw anomalies. Text ranges are lexical. Blanks are SQL NULL. Order time is creation time. All monetary fields use INR.']
grain = {'orders':'One source event per export row. order_id can recur. Refund events have their own suffixed ID.',
'customers':'One customer per customer_id. City is home city. signup_date is recorded registration date.',
'stores':'One store per store_id. night_enabled determines fixed nightly cost.',
'riders':'One rider per rider_id. City is the rider base.',
'experiment_assignment':'One assignment per customer_id. assigned_at is the start date.',
'cost_rider_by_hour':'One price per IST clock hour (0 through 23), per delivered order.'}
rows=[]
for path in sorted(RAW.glob('*.csv')):
    name=path.stem
    options=", types={'created_at':'VARCHAR'}" if name=='orders' else ''
    db.execute(f"create table {name} as select * from read_csv_auto('{path.as_posix()}',sample_size=-1{options})")
    n=db.execute(f'select count(*) from {name}').fetchone()[0]
    dictionary += [f'\n## {name} ({n:,} rows)',grain[name],'','| Field | Inferred type | Missing | Missing % | Distinct | Min | Max |','|---|---|---:|---:|---:|---|---|']
    for col,typ,*_ in db.execute(f'describe {name}').fetchall():
        missing,unique,low,high=db.execute(f'select count(*)-count({col}),count(distinct {col}),min({col}),max({col}) from {name}').fetchone()
        dictionary.append(f'| {col} | {typ} | {missing} | {100*missing/n:.3f} | {unique} | {low} | {high} |')
    rows.append([name,n,n])
dictionary += ['\n## cost_sheet.json','One policy record. Values used directly in params.','',json.dumps(cost,indent=2),
'\n## Order fields','customer_id, store_id and rider_id join their respective dimensions. city is the source spelling. created_at and source_system jointly encode the IST creation instant. status separates deliveries, cancellations and refund postings. gmv is gross basket value or signed refund. discount reduces merchandise sales. delivery_fee is collected revenue. promo_code is optional. promised_minutes is the SLA and delivered_minutes the elapsed duration. is_test flags test traffic.']
Path('docs/data_dictionary.md').write_text('\n'.join(dictionary),encoding='utf8')
db.execute('create table params as select min(assigned_at) launch, ?::double rate, ?::double packaging, ?::double fixed from experiment_assignment',[cost['gross_margin_on_goods'],cost['packaging_cost_per_order'],cost['night_store_cost_per_store_per_night_inr']])
db.execute(script('clean'))
assert db.execute('select count(*)=count(distinct order_id) from normalized').fetchone()[0]
assert db.execute('select (select count(*) from fact)=(select count(*) from eligible)').fetchone()[0]
for name in ['fact','city_map','store_nights','normalized','customers','stores','riders','experiment_assignment','cost_rider_by_hour']:
    db.execute(f"copy {name} to 'data/clean/{name}.parquet' (format parquet,compression zstd)")
def count(sql):
    return db.execute(sql).fetchone()[0]
for row in rows:
    if row[0]=='orders': row[2]=count('select count(*) from normalized')
save('table_counts',pd.DataFrame(rows,columns=['table','raw_rows','normalized_rows']))
audit=[]
def check(issue,sql,action,why):
    audit.append([issue,sql,count(sql),action,why])
check('Identical extra copies','select count(*)-(select count(*) from (select distinct * from orders)) from orders','Collapse','Same payload')
check('Additional copies after city/time normalization','select (select count(*) from (select distinct * from orders))-count(*) from normalized','Collapse','Require one semantically unique row per order_id or fail')
check('Noncanonical city','select count(*) from orders o join city_map m on o.city=m.raw_city where o.city<>m.city','Map to city_map.city','Preserve stable city filters')
check('UTC events',"select count(*) from orders where right(created_at,1)='Z'",'Add 05:30','Explicit Z')
check('Naive app events',"select count(*) from orders where source_system='app' and length(created_at)=19",'Interpret as IST','Source convention agrees on duplicate instants')
check('Unknown time/city','select count(*) from normalized where placed_ist is null or city is null','Inspect','All retained events need known hour and city')
check('Signed refunds',"select count(*) from normalized where status='REFUNDED'",'Attach once to parent','Use original order date, no second fulfillment costs')
check('Orphan or inconsistent refunds',"""select count(*) from normalized r left join normalized o on r.order_id=o.order_id||'-R' where r.status='REFUNDED' and (o.order_id is null or o.status!='DELIVERED' or o.customer_id!=r.customer_id or r.gmv>=0 or -r.gmv>o.gmv or r.placed_ist<o.placed_ist)""",'Review','Validate parent and magnitude')
check('Test events','select count(*) from normalized where is_test','Exclude','Explicit source flag')
check('Non-test cancellations',"select count(*) from normalized where status='CANCELLED' and not is_test",'Exclude','No fulfilled sale or supplied cancellation cost')
for dim,key in [('stores','store_id'),('riders','rider_id'),('customers','customer_id'),('experiment_assignment','customer_id')]:
    check('Orphan '+dim,f'select count(*) from normalized o anti join {dim} d using({key})','Inspect','Avoid implicit join losses')
    check('Duplicate key '+dim,f'select count(*)-count(distinct {key}) from {dim}','Inspect','Prevent fanout')
check('Multiple experiment arms','select count(*) from (select customer_id from experiment_assignment group by 1 having count(distinct experiment_group)>1)','Inspect','Verify ITT identity')
check('Promo and discount disagreement',"select count(*) from normalized where (promo_code is null)!=(discount=0)",'Inspect','Code presence versus funded discount')
check('NIGHT15 outside night',"select count(*) from normalized where promo_code='NIGHT15' and hour(placed_ist)>=4",'Retain observed charge','Campaign eligibility is unavailable')
check('Invalid amounts or durations',"""select count(*) from normalized where (status!='REFUNDED' and (gmv<=0 or discount>gmv)) or discount<0 or delivery_fee<0 or delivered_minutes<0 or promised_minutes<=0 or (status='DELIVERED' and delivered_minutes is null)""",'Inspect','Negative elapsed time proxies for delivery before placement')
check('Order before signup','select count(*) from eligible e join customers c using(customer_id) where e.placed_ist::date<c.signup_date','Retain; flag in balance interpretation','Signup field may be inconsistent')
check('City differs from store','select count(*) from eligible e join stores s using(store_id) where e.city!=s.city','Inspect','Cross-check geography')
check('Fee inconsistent with night assignment',"""select count(*) from fact where week>0 and band='00-04' and delivery_fee!=case when experiment_group='control' then 25 else 0 end""",'Use actual fee and original assignment','Compliance check')
check('Night orders at disabled stores',"""select count(*) from fact f join stores using(store_id) where band='00-04' and not night_enabled""",'Retain orders; charge only enabled stores','Cost policy')
check('Refund exceeds discounted sale',"""select count(*) from fact where refund>gmv-discount""",'Retain signed adjustment','No discount reversal supplied')
check('Invalid amounts outside tests',"select count(*) from normalized where not is_test and status!='REFUNDED' and (gmv<=0 or discount>gmv or delivered_minutes<0)",'Inspect','Locate errors surviving test exclusion')
check('Orphan customers outside tests','select count(*) from normalized o anti join customers c using(customer_id) where not o.is_test','Inspect','Distinguish test-only orphan keys')
check('Missing promo','select count(*) from orders where promo_code is null','Retain','Blank denotes no recorded promotion')
check('Missing duration outside fulfilled sales',"select count(*) from orders where delivered_minutes is null and status!='DELIVERED'",'Exclude from SLA','No completed delivery')
save('cleaning_log',pd.DataFrame(audit,columns=['issue','detection_query','rows_affected','fix','rationale']))
stages=[('raw ledger','orders','true'),('distinct raw','(select distinct * from orders)','true'),('normalized ledger','normalized','true'),('without tests','normalized','not is_test'),('fulfilled parents','eligible','true')]
rec=[]
for label,source,predicate in stages:
    rec.append([label,*db.execute(f"select count(*),count(distinct order_id) filter(where status='DELIVERED'),sum(gmv),sum(gmv) filter(where status='DELIVERED') from {source} where {predicate}").fetchone()])
save('reconciliation',pd.DataFrame(rec,columns=['stage','rows','delivered_ids','signed_face_value','gross_delivered_gmv']))
for name in ['economics','night','night_checks','timing_diagnostics','goods_margin_sensitivity','control_proxy']:
    save(name,query(script(name)))
save('time_check',query("select week,count(*) orders,count(*) filter(where band='00-04') night_orders from fact group by 1 order by 1"))
save('worked_order',query("select f.*, n.orders as shift_orders, n.fixed_cost as shift_cost from fact f join store_nights n using (store_id, service_date) where band='00-04' and experiment_group='free_delivery' and refund>0 and discount>0 order by order_id limit 1"))
from experiment import analyze
analyze(db,script,save)
from stage1 import refresh
refresh(db)
from verify import verify
verify(db,script,save)
from publication import publish
from m3 import build_answers
build_answers(db)
from forecast import build_forecast
build_forecast(db)
publish()
print('Verified build complete.')


