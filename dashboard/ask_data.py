"""Streamlit interface for curated and generated analytics queries."""
import duckdb
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from ask_sql import QueryStore, ROW_LIMIT, TIMEOUT_SECONDS, UnsafeQuery, bank_sql

SESSION_LIMIT = 10


@st.cache_resource
def get_store(root):
    return QueryStore(root)


def get_questions(root):
    official = {}
    for line in (root/'answers.md').read_text(encoding='utf8').splitlines():
        fields = line.split('|')
        if len(fields) > 4 and fields[1].strip().isdigit():
            number = int(fields[1].strip())
            official[f'Q{number:02} · {fields[2].strip()}'] = root/f'sql/m3/q{number:02}.sql'
    bank = {
        f'Explore · {path.stem[3:].replace("_"," ").capitalize()}': path
        for path in sorted((root/'sql/qbank').glob('*.sql'))
    }
    return official | bank


def generate_sql(root, schema, question, key, model):
    from openai import OpenAI

    definitions = (root/'docs/definitions.md').read_text(encoding='utf8')
    instructions = f"""Generate one DuckDB SELECT or WITH query. Output plain SQL only.
Use the visible views and columns below. Group or aggregate the customer's data as needed.
Use the supplied metric definitions. For night use band='00-04'. For post-launch use week>0.
variable_margin includes refunds and excludes shifts. margin includes refunds and allocated shifts.
Never use system views, files, external data, table functions, writes or configuration commands.

Schema:
{schema}

Metric definitions:
{definitions}"""
    with OpenAI(api_key=key, timeout=15, max_retries=0) as client:
        response = client.responses.create(model=model, instructions=instructions,
                                           input=question, max_output_tokens=1500, store=False)
    return response.output_text.strip()


def run_and_record(root, slot, label, sql, trusted=False):
    st.session_state[slot] = {'label': label, 'sql': sql}
    try:
        st.session_state[slot]['result'] = get_store(root).run(sql, trusted=trusted)
    except (UnsafeQuery, TimeoutError) as exc:
        st.session_state[slot]['error'] = str(exc)
    except duckdb.Error:
        st.session_state[slot]['error'] = 'DuckDB could not run this query. Check the columns and SQL syntax.'


def show_result(slot):
    if slot in st.session_state:
        output = st.session_state[slot]
        st.text(output['label'])
        st.code(output['sql'], language='sql')
        if 'result' in output:
            st.dataframe(output['result'], width='stretch', hide_index=True)
        else:
            st.error(output['error'])


def show_ask_data(root):
    st.header('Ask the Data')
    st.caption(f'Results show up to {ROW_LIMIT} rows. Queries have a {TIMEOUT_SECONDS}-second time limit.')
    bank = get_questions(root)
    st.subheader('Question bank')
    selected = st.selectbox('Choose a question', list(bank))
    if st.button('Run question', key='run_bank'):
        run_and_record(root, 'bank_result', selected, bank_sql(bank[selected]), trusted=True)
    show_result('bank_result')

    st.subheader('Ask in your own words')
    try:
        key = st.secrets.get('OPENAI_API_KEY')
        model = st.secrets.get('OPENAI_MODEL', 'gpt-4.1-mini')
    except StreamlitSecretNotFoundError:
        key = None
    if not key:
        st.info('Free-text questions are disabled until an OpenAI key is configured.')
        return
    remaining = SESSION_LIMIT - st.session_state.get('generated_questions', 0)
    st.caption(f'{remaining} generated queries left this session. Your question is sent to OpenAI.')
    with st.form('ask_free_text'):
        question = st.text_input('Your question', max_chars=800)
        submitted = st.form_submit_button('Generate and run SQL', disabled=remaining<=0)
    if submitted and question.strip() and remaining>0:
        st.session_state.generated_questions = SESSION_LIMIT - remaining + 1
        st.session_state.pop('generated_result',None)
        from openai import OpenAIError
        try:
            sql = generate_sql(root, get_store(root).schema(), question.strip(), key, model)
        except OpenAIError:
            st.error('SQL generation failed. Check the configured key, model or service availability.')
        else:
            run_and_record(root, 'generated_result', question.strip(), sql)
    show_result('generated_result')
