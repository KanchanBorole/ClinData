# ClinData

Privacy-First Clinical Data Intelligence

ClinData is a local-first synthetic clinical CSV analytics dashboard and aggregate query API. It normalizes dates and HbA1c units, records rejected rows, and calculates the metformin cohort using DuckDB. The bundled demo is generated fiction.

## Run locally

Use Python 3.12. From the repository root in PowerShell

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
~~~

Open the URL printed by Streamlit, usually http://localhost:8501. Default demo mode builds the bundled synthetic data under `runtime/demo/` without original CSVs.

Start the API in another terminal

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.api:app --reload
~~~

Open http://127.0.0.1:8000/docs for Swagger or /health for readiness. POST an empty JSON object to `/api/query` for the default cohort. Query fields include diagnosis, medication, lab, lab_unit, threshold, age bounds, after and optional inclusive lab_from and lab_to dates. Age is measured at the first matching medication start.

## Process the official dataset

Unzip the official download locally. Place the four CSVs in `data/coherent-clinical-data-csv/`. Stop running apps, then run

~~~powershell
.\.venv\Scripts\python.exe -m app.pipeline --data-dir "data/coherent-clinical-data-csv" --output-dir runtime/full
~~~

This prints ingestion statistics and aggregate research results. To open the processed data, set these variables in each terminal before starting the dashboard or API

~~~powershell
$env:CLINDATA_MODE = "local"
$env:CLINDATA_OUTPUT = "runtime/full"
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
~~~

Use the API command above in the second terminal. Local mode requires an existing database and never substitutes demo data. To return to demo mode, set `CLINDATA_MODE` to `demo` and remove the output override or point it to `runtime/demo`.

Expected columns are Id and BIRTHDATE in patients, PATIENT, CODE, DESCRIPTION and START in conditions and medications, and PATIENT, CODE, DATE, VALUE and UNITS in observations. STOP is optional. Medication code or description may be blank when the other identifies the drug. Headers are case insensitive. Dates must be ISO dates or timestamps.

## Tests and benchmark

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.benchmark --work-dir work
~~~

The benchmark generates disposable synthetic files and defaults to 1,480,409 observations. See [engineering notes](docs/engineering_notes.md) for measured results and limitations.

## Configuration

An optional `.env` can be copied from `.env.example`. `CLINDATA_MODE` selects demo or local. `CLINDATA_OUTPUT` overrides the selected output directory. The CLI uses `--output-dir` independently. Outputs include a DuckDB database, rejection CSV, JSON report and processing history.

## Deploy the demo

1. Push the source and bundled `demo_data/` to a GitHub repository. Keep `data/`, `runtime/`, `work/` and `.env` out of Git.
2. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/), select Create app, and connect the repository and branch.
3. Set the entrypoint to `streamlit_app.py` and Python to 3.12. Leave mode and output variables unset.
4. Deploy and confirm the synthetic demo banner. The API can be hosted separately on Render as described in [deployment notes](docs/deployment.md).

For a new Git repository, from the project root

~~~powershell
git init
git add -- README.md requirements.txt LICENSE run.py streamlit_app.py app/*.py docs/*.md tests/*.py scripts/*.py demo_data/*.csv .streamlit/config.toml
git status
git commit -m "Build ClinData clinical analytics demo"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
~~~

Community Cloud can hibernate apps and has shared resource limits. No public deployment has been performed.

## Documentation

- [Architecture](docs/architecture.md)
- [Design decisions](docs/design_decisions.md)
- [Privacy model](docs/privacy_model.md)
- [Limitations](docs/limitations.md)
- [Engineering notes](docs/engineering_notes.md)
- [AI log](docs/ai_log.md)
- [Design summary](docs/design_summary.md)
- [Demo script](docs/demo_script.md)
- [Judge questions](docs/judge_questions.md)

The challenge identifies the Coherent Data Set by MITRE as CC BY 4.0. The included demo rows are generated separately. Project source is MIT licensed.


