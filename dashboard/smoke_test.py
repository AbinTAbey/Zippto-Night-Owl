from pathlib import Path
import duckdb
from streamlit.testing.v1 import AppTest

root=Path(__file__).resolve().parents[1]
app=AppTest.from_file(str(root/'dashboard/app.py'),default_timeout=90).run()
assert not app.exception,app.exception
assert [s.label for s in app.selectbox]==['City','Hour band (IST)','Launch-relative week','Experiment group']
assert app.metric[3].label=='Margin / order (before shifts)'
assert app.expander[0].label=='Inspect individual orders'
def check(values):
    args=[str(root/'data/clean/fact.parquet')]+[x for v in values for x in (v,v)]
    expected=duckdb.connect().execute((root/'sql/kpis.sql').read_text(),args).fetchone()
    display=['—' if x is None else format(x,fmt) for x,fmt in zip(expected,[',.0f',',.0f',',.2f',',.2f','.1%','.1%'])]
    assert [tile.value for tile in app.metric]==display
check([None]*4)
for i,v in enumerate(['Mumbai','00-04',1,'control']):
    app.selectbox[i].set_value(v)
app.run()
assert not app.exception,app.exception
check(['Mumbai','00-04',1,'control'])
detail=app.dataframe[0].value
assert len(detail)>0 and set(detail.city)=={'Mumbai'} and set(detail.band)=={'00-04'}
assert set(detail.experiment_group)=={'control'} and detail.order_id.is_unique
app.selectbox[2].set_value(-7)
app.run()
assert not app.exception,app.exception
check(['Mumbai','00-04',-7,'control'])
print('Dashboard rendered and all six displayed KPIs matched SQL in three views.')
