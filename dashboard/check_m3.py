"""Compare official metrics with dashboard source data."""
from pathlib import Path

import duckdb

root=Path(__file__).resolve().parents[1]
with duckdb.connect() as db:
    import os
    os.chdir(root)
    def query(n):
        return db.execute((root/f'sql/m3/q{n:02}.sql').read_text()).fetchall()
    total=query(1)[0][0]
    dashboard=db.execute("""select count(*),avg((band='00-04')::int)
        from read_parquet('data/clean/fact.parquet') where week>0""").fetchone()
    assert total>=dashboard[0] and abs(query(3)[0][0]-dashboard[1])<1e-12
    for period,rate in query(5):
        actual=db.execute("""select avg((delivered_minutes<=promised_minutes)::int)
            from read_parquet('data/clean/fact.parquet') where week>0
            and (case when band='00-04' then 'Night' else 'Day' end)=?""",[period]).fetchone()[0]
        assert abs(rate-actual)<1e-12
    print('Official order share and on-time rates match dashboard data.')
