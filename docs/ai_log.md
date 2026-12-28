# AI log

Codex was used to draft the pipeline, API, dashboard, tests and documentation. It also ran automated tests and the Streamlit test runner on generated fixtures.

Accepted decisions included calendar-day parsing, DuckDB deduplication and a shared cohort function. The implementation uses sequential surrogate keys, whose cross-dataset limitations are documented. A full terminology mapping and production disclosure controls were left out.

Automated verification covers the included synthetic fixtures. Codex also assisted with local processing of the official dataset, medication coverage checks, an independent aggregate count and date-shift verification. Official CSVs are not included in the demo. Public deployment has not been verified. The student should add their own manual checks, changes and any additional AI usage here before submission.
