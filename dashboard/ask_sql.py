"""Read-only analytics over materialized copies of the public cleaned data."""

import tempfile
from pathlib import Path
from threading import Timer
from time import monotonic

import duckdb
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import Scope, traverse_scope

ROW_LIMIT = 200
TIMEOUT_SECONDS = 5
SOURCES = {
    'delivered_orders': 'data/clean/fact.parquet',
    'order_events': 'data/clean/normalized.parquet',
    'store_nights': 'data/clean/store_nights.parquet',
    'customers': 'data/clean/customers.parquet',
    'experiment_assignments': 'data/clean/experiment_assignment.parquet',
    'cleaning_log': 'report/cleaning_log.csv',
}
NODE_TYPES = frozenset("""
Select With CTE Subquery Union Identifier Table TableAlias Column Star Literal Null Boolean
Alias From Join Where Group Having Qualify Order Ordered Limit Offset Distinct
And Or Not EQ NEQ GT GTE LT LTE Is In Between Like ILike Exists
Add Sub Mul Div Neg Mod Paren Case If Cast TryCast DataType DataTypeParam
Window WindowSpec Filter Interval Var Bracket
""".split())
FUNCTIONS = frozenset("""
ABS AVG CEIL COALESCE COUNT COUNT_IF DATE_DIFF DATE_PART DATE_TRUNC DAY EXTRACT
FLOOR GREATEST HOUR LAG LEAD LEAST LOWER MAX MEDIAN MIN MONTH NULLIF RANK
DENSE_RANK ROUND ROW_NUMBER STDDEV STDDEV_POP SUM UPPER WEEK YEAR
""".split())


class UnsafeQuery(ValueError):
    """A generated query falls outside the analytics subset."""


def validate(sql):
    if len(sql) > 6000:
        raise UnsafeQuery('SQL exceeds the length limit.')
    try:
        statements = [statement for statement in sqlglot.parse(sql, read='duckdb') if statement is not None]
    except sqlglot.errors.SqlglotError as exc:
        raise UnsafeQuery('SQL could not be parsed.') from exc
    if len(statements) != 1 or not isinstance(statements[0], (exp.Select, exp.Union)):
        raise UnsafeQuery('Use one SELECT or WITH statement.')
    tree = statements[0]
    nodes = list(tree.walk())
    if len(nodes) > 300:
        raise UnsafeQuery('SQL exceeds the complexity limit.')
    for node in nodes:
        if isinstance(node, exp.With) and node.args.get('recursive'):
            raise UnsafeQuery('Recursive CTEs are disabled.')
        if isinstance(node, exp.Table) and (
            not isinstance(node.this, exp.Identifier) or node.db or node.catalog
        ):
            raise UnsafeQuery('Use unqualified names from the available views.')
        if type(node).__name__ in NODE_TYPES:
            continue
        if isinstance(node, exp.Func):
            name = node.name if isinstance(node, exp.Anonymous) else node.sql_name()
            if name.upper() in FUNCTIONS:
                continue
        raise UnsafeQuery(f'SQL construct {type(node).__name__} is disabled.')
    try:
        scopes = traverse_scope(tree)
        for scope in scopes:
            for _, source in scope.selected_sources.values():
                if isinstance(source, Scope):
                    continue
                if not isinstance(source, exp.Table) or source.name.lower() not in SOURCES:
                    raise UnsafeQuery('Only the available views may be read.')
    except sqlglot.errors.SqlglotError as exc:
        raise UnsafeQuery('SQL references could not be resolved.') from exc
    return tree.sql(dialect='duckdb')


def bank_sql(path):
    """Resolve file reads in repository-authored questions to their matching views."""
    sql = path.read_text(encoding='utf8')
    for view, filename in SOURCES.items():
        reader = 'read_csv_auto' if filename.endswith('.csv') else 'read_parquet'
        sql = sql.replace(f"{reader}('{filename}')", view)
    return sql.strip().rstrip(';')


class QueryStore:
    """File-backed snapshot built once from trusted paths, queried in READ_ONLY mode."""

    def __init__(self, root):
        self.directory = tempfile.TemporaryDirectory(prefix='zippto-ask-')
        self.path = Path(self.directory.name) / 'analytics.duckdb'
        with duckdb.connect(str(self.path), config={'threads': 2}) as db:
            for view, filename in SOURCES.items():
                source = str(root / filename)
                relation = db.read_csv(source) if filename.endswith('.csv') else db.read_parquet(source)
                relation.create(f'snapshot_{view}')
                db.execute(f'create view {view} as select * from snapshot_{view}')

    def connect(self):
        return duckdb.connect(str(self.path), read_only=True, config={
            'enable_external_access': False,
            'autoinstall_known_extensions': False,
            'autoload_known_extensions': False,
            'lock_configuration': True,
            'memory_limit': '192MB',
            'max_temp_directory_size': '0B',
            'threads': 2,
        })

    def schema(self):
        with self.connect() as db:
            return '\n'.join(f"{view}({', '.join(f'{name} {kind}' for name,kind,*_ in db.execute(f'describe {view}').fetchall())})"
                             for view in SOURCES)

    def run(self, sql, *, trusted=False, timeout=TIMEOUT_SECONDS):
        if not trusted:
            sql = validate(sql)
        with self.connect() as db:
            statements = db.extract_statements(sql)
            if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                raise UnsafeQuery('DuckDB requires one SELECT statement.')
            started = monotonic()
            timer = Timer(timeout, db.interrupt)
            timer.start()
            try:
                result = db.execute(f'SELECT * FROM ({sql}) AS answer LIMIT {ROW_LIMIT}').df()
            except duckdb.InterruptException as exc:
                raise TimeoutError('The query exceeded its time limit.') from exc
            finally:
                timer.cancel()
                timer.join()
            if monotonic() - started > timeout:
                raise TimeoutError('The query exceeded its time limit.')
            return result
