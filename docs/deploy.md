# Run and publish
From the repository root, install requirements.txt in a Python environment (tested on 3.14). Run `python -m streamlit run dashboard/app.py`. The dashboard reads data/clean/fact.parquet, data/clean/store_nights.parquet and sql/kpis.sql. It is usable without raw files.

From a fresh clone, run `bash run_all.sh zippto_night_owl_v1.zip` to build from the tracked archive. In PowerShell with dependencies installed, run `python src/build.py zippto_night_owl_v1.zip`. Extracted raw inputs stay local.

In Streamlit Community Cloud choose Create app, select the public repository and main branch, enter dashboard/app.py, select a Python version compatible with requirements.txt (3.14 tested locally), and deploy. Verify the unfiltered KPI totals against report/qa.csv. Add the app URL and a link to report/findings.pdf on GitHub to the submission. Rewrite docs/ai_log.md in your own words. Complete answers.md after receiving the questions.

## Ask the Data

The question bank works without a key and runs the repository's official and exploratory queries against a read-only snapshot of the cleaned data.

To enable free text, add these settings in Streamlit Community Cloud under the app's **Settings → Secrets**, or in the gitignored `.streamlit/secrets.toml` for local development. `OPENAI_MODEL` is optional.

```toml
OPENAI_API_KEY = "your-key"
OPENAI_MODEL = "gpt-4.1-mini"
```

Free text sends the question, cleaned-table schema and metric definitions to OpenAI. The generated SQL and its results appear in the app. The app permits ten generation attempts per session. Both modes cap results at 200 rows and interrupt queries after five seconds. Generated queries must use the available views, and DuckDB disables external access and extension loading.

Run `python dashboard/check_ask_data.py` and `python dashboard/smoke_test.py` from the repository root to verify the app. The tests simulate the provider response and require no key.
