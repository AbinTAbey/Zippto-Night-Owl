# Run and publish
From the repository root, install requirements.txt in a Python environment (tested on 3.14). Run `python -m streamlit run dashboard/app.py`. The dashboard reads data/clean/fact.parquet, data/clean/store_nights.parquet and sql/kpis.sql. It is usable without raw files.

From a fresh clone, run `bash run_all.sh zippto_night_owl_v1.zip` to build from the tracked archive. In PowerShell with dependencies installed, run `python src/build.py zippto_night_owl_v1.zip`. Extracted raw inputs stay local.

In Streamlit Community Cloud choose Create app, select the public repository and main branch, enter dashboard/app.py, select a Python version compatible with requirements.txt (3.14 tested locally), and deploy. Verify the unfiltered KPI totals against report/qa.csv. Add the app URL and a link to report/findings.pdf on GitHub to the submission. Rewrite docs/ai_log.md in your own words. Complete answers.md after receiving the questions.
