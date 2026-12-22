from pathlib import Path
import duckdb
from streamlit.testing.v1 import AppTest

root=Path(__file__).resolve().parents[1]
app=AppTest.from_file(str(root/'dashboard/app.py'),default_timeout=90).run()
assert not app.exception,app.exception
assert [s.label for s in app.sidebar.selectbox]==['City','Hour band (IST)','Launch-relative week','Experiment group']
assert [tab.label for tab in app.tabs]==['Operating review','Demand forecast','Ask the Data']
assert app.metric[3].label=='Margin / order (before shifts)'
assert app.expander[0].label=='Inspect individual orders'
def check(values):
    args=[str(root/'data/clean/fact.parquet')]
    args.extend(x for v in values for x in (v,v))
    args.append(str(root/'data/clean/store_nights.parquet'))
    with duckdb.connect() as db:
        expected=db.execute((root/'sql/kpis.sql').read_text(),args).fetchone()
    display=['—' if x is None else format(x,fmt) for x,fmt in zip(expected[:6],[',.0f',',.0f',',.2f',',.2f','.1%','.1%'],strict=True)]
    display.append('—' if expected[6] is None else f'{expected[6]:+.2f} INR')
    assert app.metric[6].label=='Margin per order after night store cost (brief definition)'
    assert [tile.value for tile in app.metric]==display
check([None]*4)
for i,v in enumerate(['Mumbai','00-04','1','control']):
    app.sidebar.selectbox[i].set_value(v)
app.run()
assert not app.exception,app.exception
check(['Mumbai','00-04','1','control'])
detail=app.dataframe[0].value
assert len(detail)>0 and set(detail.city)=={'Mumbai'} and set(detail.band)=={'00-04'}
assert set(detail.experiment_group)=={'control'} and detail.order_id.is_unique
app.sidebar.selectbox[2].set_value('-7')
app.run()
assert not app.exception,app.exception
check(['Mumbai','00-04','-7','control'])
for band,brief in [('00-04','-21.52 INR'),('Day','+97.17 INR')]:
    filters=[None,band,'Post-launch',None]
    for selectbox,value in zip(app.sidebar.selectbox,filters,strict=True):
        selectbox.set_value(value)
    app.run()
    assert not app.exception,app.exception
    check(filters)
    assert app.metric[6].value==brief
print('All seven dashboard KPIs matched SQL in five views. Both post-launch margins matched the brief.')
