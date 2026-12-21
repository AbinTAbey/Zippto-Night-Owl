# Zippto Night Owl
Night deliveries lost INR 24.36 per order after store shifts and earned INR 45.87 before them. Free delivery reduced all-hours contribution by INR 7.75 per assigned user with capacity held fixed. End the blanket waiver and reassess shifts before renewal. Sources: report/night.csv and report/experiment.csv.

## Run
With Python 3.14 in an active virtual environment, run `bash run_all.sh /path/to/zippto_night_owl_v1.zip` (omit the argument once data/raw is populated). On Windows, install requirements.txt and run `python src/build.py` from this repository. Start the dashboard with `python -m streamlit run dashboard/app.py`. Its processed data are included.

## Repository
- data/raw and data/clean hold original inputs locally and normalized Parquet tables. fact.parquet is one row per delivered order.
- sql contains cleaning, costs, experiment denominators and dashboard KPI queries. src rebuilds metrics, verifies independent totals and writes the PDFs.
- report contains the CFO memo, findings, data quality log, reconciliation, experiment tables and QA results.
- docs contains the inferred dictionary, assumptions, walkthrough, deployment and publication instructions, and AI journal.
- answers.md reserves the twelve original questions. Their text was absent from the archive. notebooks is reserved for optional exploration.

See [deployment and publication](docs/deploy.md) for the exact Git commands and Cloud steps.

[Live dashboard](https://zippto-night-owl-ubqeltouxyyfdxgtjnyqeu.streamlit.app/) · [Combined report](report/findings.pdf) · [CFO memo](report/cfo_memo.pdf) · [Question bank](qbank.md)

The source ZIP contains orders with recorded promo codes. It contains no items table, promo master, question file or README.
