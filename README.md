# Zippto Night Owl: are late-night orders making or losing money?

Dataset v1.1 (data files identical to v1), as specified in the supplied brief. The official answers and assumptions are in [answers.md](answers.md).

Analysis of Zippto's midnight-4 AM delivery launch (4 cities) and its randomized free-delivery experiment, using about 300k orders over 16 weeks.

**Live dashboard:** https://zippto-night-owl-ubqeltouxyyfdxgtjnyqeu.streamlit.app/
(Free Streamlit apps sleep when idle. If you see a "get this app back up" button, click it and wait about a minute.)

**Report (PDF, includes the one-page CFO memo):** [report/findings.pdf](report/findings.pdf)

**CFO memo alone:** [report/cfo_memo.pdf](report/cfo_memo.pdf)

## Headline
- Night deliveries earned INR 45.87 per order before store shifts and lost INR 24.36 per order after them. No city covered its shifts; Bengaluru came closest at INR -4.69 per order.
- Free delivery added 0.0966 night orders per assigned user, but with shift capacity held fixed it reduced all-hours contribution by INR 7.75 per assigned user (95% CI -13.93 to -1.57). The effect on night conversion (+0.35 pp, 95% CI -0.43 to +1.14) is not distinguishable from zero, and the weekly lift narrowed over the trial.
- The network breaks even after shifts only at a goods margin of about 27.4% (the cost sheet gives 22%).
- Recommendation: end the blanket fee waiver, hold night expansion, and reassess each store's shift before renewal.

Sources: report/night.csv and report/experiment.csv.

## Run
With Python 3.14 in an active virtual environment, run `bash run_all.sh /path/to/zippto_night_owl_v1.zip` (omit the argument once data/raw is populated). On Windows, install requirements.txt and run `python src/build.py` from the repository root. Start the dashboard with `python -m streamlit run dashboard/app.py`. Its processed data are included, so it does not need the raw files.

## Repository
- `data/raw` and `data/clean`: original inputs and normalized Parquet tables. `fact.parquet` has one row per delivered order.
- `sql/`: cleaning, costs, experiment denominators, sensitivity and dashboard KPI queries.
- `src/`: rebuilds metrics, verifies independent totals and writes the PDFs.
- `report/`: findings report, CFO memo, data quality log, reconciliation, experiment tables and QA results.
- `docs/`: inferred data dictionary, margin definition, walkthrough notes, deployment instructions and AI log.
- `answers.md`: answers to the twelve business questions. The questions were not included in the data archive. See the file for the current status.
- `notebooks/`: reserved for optional exploration.

[Question bank](qbank.md) · [Metric definitions](docs/definitions.md) · [Deployment and publication](docs/deploy.md)

The source ZIP contains orders with recorded promo codes. It contains no items table, promo master, question file or README.
