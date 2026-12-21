from pathlib import Path
import numpy as np
import pandas as pd

def verify(db,script,save):
    raw=Path('data/raw')
    o=pd.read_csv(raw/'orders.csv')
    utc=o.created_at.str.endswith('Z')
    time=pd.to_datetime(o.loc[~utc,'created_at'])
    z=pd.to_datetime(o.loc[utc,'created_at'],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    o['local']=pd.concat([time,z])
    o=o.drop_duplicates('order_id').loc[lambda d: ~d.is_test].copy()
    refund=o[o.status=='REFUNDED'].set_index('order_id').gmv
    d=o[o.status=='DELIVERED'].copy()
    d['refund']=-((d.order_id+'-R').map(refund).fillna(0))
    nights=d[(d.local.dt.hour<4)&(d.local>=pd.Timestamp('2026-09-28'))]
    import json
    costs=json.loads((raw/'cost_sheet.json').read_text())
    riders=pd.read_csv(raw/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    fixed=pd.read_csv(raw/'stores.csv').night_enabled.sum()*56*costs['night_store_cost_per_store_per_night_inr']
    cm=((nights.gmv-nights.discount-nights.refund)*costs['gross_margin_on_goods']+nights.delivery_fee-nights.local.dt.hour.map(riders)-costs['packaging_cost_per_order']).sum()-fixed
    assign=pd.read_csv(raw/'experiment_assignment.csv')
    rates=assign.assign(converted=assign.customer_id.isin(nights.customer_id)).groupby('experiment_group').converted.mean()
    delta=rates.free_delivery-rates.control
    result=pd.read_csv('report/night.csv').set_index('city').loc['All cities']
    effect=pd.read_csv('report/experiment.csv').set_index('metric').effect
    checks=[('Post night orders',len(nights),result.orders),('Post night total contribution',cm,result.total_margin),('ITT conversion difference',delta,effect['Night conversion']),('Fulfilled gross GMV',d.gmv.sum(),db.execute('select sum(gmv) from fact').fetchone()[0])]
    f=pd.read_parquet('data/clean/fact.parquet')
    night_mask=(f.week>0)&(f.band=='00-04')
    assert pd.read_parquet('data/clean/store_nights.parquet').orders.sum()==night_mask.sum()
    f['brief_margin']=costs['gross_margin_on_goods']*(f.gmv-f.discount)+f.delivery_fee-f.rider_cost-f.packaging
    f.loc[night_mask,'brief_margin']-=fixed/night_mask.sum()
    for filters in [(None,None,None,None),('Mumbai','00-04',1,'control'),('Bengaluru','10-16',0,None),('Hyderabad','00-04',-7,None)]:
        sub=f
        for col,v in zip(['city','band','week','experiment_group'],filters):
            if v is not None: sub=sub[sub[col]==v]
        args=['data/clean/fact.parquet',*[a for v in filters for a in (v,v)],'data/clean/store_nights.parquet']
        actual=db.execute(script('kpis'),args).fetchone()
        freq=sub.customer_id.value_counts()
        expected=[len(sub),sub.gmv.sum(),sub.gmv.mean(),sub.variable_margin.mean(),(freq>=2).mean(),(sub.delivered_minutes<=sub.promised_minutes).mean(),sub.brief_margin.mean()]
        for metric,x,y in zip(['orders','gmv','aov','margin','repeat','SLA','brief margin'],expected,actual,strict=True):
            checks.append([str(filters)+' '+metric,x,np.nan if y is None else y])
    qa=pd.DataFrame(checks,columns=['check','independent_pandas','sql'])
    qa['passed']=np.isclose(qa.independent_pandas,qa.sql,atol=1e-6,rtol=1e-10,equal_nan=True)
    save('qa',qa)
    assert qa.passed.all(),qa[~qa.passed]
    assert np.isclose(f.allocated_fixed.sum(),fixed-result.idle_fixed)
    assert Path('data/clean/fact.parquet').stat().st_size<100_000_000

