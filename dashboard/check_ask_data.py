"""Validate Stage 3 without using a live API key."""
import sys
from pathlib import Path
from unittest.mock import patch

import duckdb
import pandas as pd
from streamlit.testing.v1 import AppTest

from ask_sql import QueryStore, ROW_LIMIT, UnsafeQuery, bank_sql, validate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from m3 import format_answer


def expect_error(exception, call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except exception:
        return
    raise AssertionError(f'Expected {exception.__name__}')


def main():
    rejected = [
        'SELECT 1; SELECT 2',
        'INSERT INTO delivered_orders VALUES (1)',
        'UPDATE delivered_orders SET gmv=0',
        'DELETE FROM delivered_orders',
        'DROP TABLE delivered_orders',
        'CREATE TABLE example AS SELECT 1',
        'ALTER TABLE delivered_orders ADD COLUMN example INTEGER',
        "ATTACH 'example.duckdb' AS example",
        "COPY delivered_orders TO 'example.csv'",
        'PRAGMA version',
        'INSTALL httpfs',
        'LOAD httpfs',
        "SELECT * FROM read_parquet('example.parquet')",
        "SELECT * FROM 'example.csv'",
        'SELECT * FROM information_schema.tables',
        'SELECT * FROM duckdb_tables()',
        'SELECT * FROM snapshot_delivered_orders',
        'WITH t AS (SELECT * FROM not_a_view) SELECT * FROM t',
        'WITH RECURSIVE t AS (SELECT 1) SELECT * FROM t',
    ]
    for sql in rejected:
        expect_error(UnsafeQuery,validate,sql)

    store = QueryStore(ROOT)
    with store.connect() as db:
        assert db.execute("select current_setting('enable_external_access')").fetchone()==(False,)
        expect_error(duckdb.Error,db.execute,'CREATE TABLE example (id INTEGER)')
    simple = 'SELECT order_id, variable_margin, margin FROM delivered_orders ORDER BY order_id'
    assert len(store.run(simple))==ROW_LIMIT
    with_query = 'WITH c AS (SELECT city, COUNT(*) AS n FROM delivered_orders GROUP BY city) SELECT * FROM c'
    assert len(store.run(with_query))==4
    expect_error(TimeoutError,store.run,simple,timeout=0)

    for path in sorted((ROOT/'sql/qbank').glob('*.sql')):
        actual = store.run(bank_sql(path),trusted=True)
        expected = pd.read_csv(ROOT/'report/qbank'/f'{path.stem}.csv').head(ROW_LIMIT)
        pd.testing.assert_frame_equal(actual.reset_index(drop=True),expected,check_dtype=False,rtol=1e-8,atol=1e-8)
    answer_rows = [line.split('|') for line in (ROOT/'answers.md').read_text(encoding='utf8').splitlines()
                   if line.startswith('| ') and line.split('|')[1].strip().isdigit()]
    assert len(answer_rows)==12
    for row in answer_rows:
        number = int(row[1])
        result = store.run(bank_sql(ROOT/f'sql/m3/q{number:02}.sql'),trusted=True)
        answer = format_answer(number,list(result.itertuples(index=False,name=None)))
        assert sorted(answer.split(', '))==sorted(row[3].strip().split(', ')), number

    app=AppTest.from_file(str(ROOT/'dashboard/app.py'),default_timeout=90)
    app.run()
    assert not app.exception,app.exception
    assert any('disabled' in notice.value for notice in app.info)
    app.button(key='run_bank').click().run()
    assert not app.exception and any('delivered_orders' in code.value for code in app.code)
    assert any('delivered' in table.value and table.value['delivered'].iloc[0]==316981
               for table in app.dataframe)

    # Exercise session gating and rendering with a mocked provider.
    app.secrets['OPENAI_API_KEY'] = 'test-only'
    app.run()
    app.text_input[0].set_value('Count delivered orders')
    with patch('ask_data.generate_sql',return_value='SELECT COUNT(*) AS delivered FROM delivered_orders') as generate:
        next(button for button in app.button if button.label=='Generate and run SQL').click().run()
        assert not app.exception,app.exception
        assert generate.call_count==1 and 'variable_margin' in generate.call_args.args[1]
        assert app.session_state['generated_questions']==1
        assert any('COUNT(*)' in code.value for code in app.code)
        app.session_state['generated_questions']=10
        app.run()
        assert next(button for button in app.button if button.label=='Generate and run SQL').disabled
    print(f'{len(rejected)} prohibited statements rejected. Read-only mode, external access lock, row cap and timeout passed.')
    print('All 9 exploratory and 12 official answers matched. Keyless startup and mocked free text passed.')


if __name__=='__main__':
    main()
