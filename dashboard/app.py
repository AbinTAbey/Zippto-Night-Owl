from pathlib import Path
import duckdb
import plotly.express as px
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]
file=str(ROOT/'data/clean/fact.parquet')
st.set_page_config(page_title='Zippto | Night Owl',layout='wide')
st.title('Night Owl operating review')
st.caption('Delivered orders by creation time in IST. Amounts in INR. Week 1 starts on launch day, 28 September 2026.')
conn=duckdb.connect()
fields=['city','band','week','experiment_group']
choices=[]
for col,title in zip(fields,['City','Hour band (IST)','Launch-relative week','Experiment group']):
    values=[r[0] for r in conn.execute(f'select distinct {col} from read_parquet(?) order by 1',[file]).fetchall()]
    if col=='week':
        values=['Post-launch',*[str(value) for value in values]]
    elif col=='band':
        values=['Day',*values]
    choices.append(st.sidebar.selectbox(title,[None,*values],format_func=lambda x:'All' if x is None else str(x)))
args=[file]+[item for value in choices for item in (value,value)]
metrics=conn.execute((ROOT/'sql/kpis.sql').read_text(),[file,str(ROOT/'data/clean/store_nights.parquet'),*args[1:]]).fetchone()
for tile,label,val,fmt in zip(st.columns(6),['Orders','GMV (INR)','AOV (INR)','Margin / order (before shifts)','Repeat rate','On time'],metrics,[',.0f',',.0f',',.2f',',.2f','.1%','.1%']):
    help_text=('Includes refund reversals and excludes store shifts. The refund-adjusted post-launch night margin is INR -24.36 per order after store costs.' if label.startswith('Margin') else None)
    tile.metric(label,'—' if val is None else format(val,fmt),help=help_text)
brief=metrics[6]
st.metric('Margin per order after night store cost (brief definition)',
          '—' if brief is None else f'{brief:+.2f} INR',
          help='Excludes refund reversals. Applies the full scheduled night store cost across all post-launch night orders, with the per-order charge held fixed under filters. The refund-adjusted view includes refunds and gives INR -24.36 per post-launch night order after shifts.')
st.caption('Repeat rate counts customers with two or more deliveries within the selection. On time means delivered within promised minutes. Margin deducts rider and packaging costs with shifts held fixed.')
where="""(? is null or city=?)
    and (? is null or list_contains([band,case when band<>'00-04' then 'Day' end],?))
    and (? is null or list_contains([week::varchar,case when week>0 then 'Post-launch' end],?))
    and (? is null or experiment_group=?)"""
trend=conn.execute(f'select week,city,avg(variable_margin) as contribution from read_parquet(?) where {where} group by all order by week',args).df()
if trend.empty:
    st.info('No delivered orders match this selection.')
else:
    st.plotly_chart(px.line(trend,x='week',y='contribution',color='city',markers=True,labels={'week':'Launch-relative week','contribution':'Contribution per order (INR)'}),width='stretch')
    with st.expander('Inspect individual orders'):
        st.caption('Latest 100 matching deliveries')
        st.dataframe(conn.execute(f'select order_id,placed_ist,city,band,store_id,experiment_group,gmv,discount,refund,delivery_fee,variable_margin,allocated_fixed,margin as accounting_view_margin from read_parquet(?) where {where} order by placed_ist desc,order_id limit 100',args).df(),hide_index=True)
conn.close()
