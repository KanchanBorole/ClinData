# ClinData design summary

## Goal

Answer the challenge's metformin and HbA1c question reproducibly using four synthetic clinical CSVs. Provide a reusable pipeline and explain its decisions to judges.

## Approach

Stream CSV rows through validation, preserve written calendar dates, normalize HbA1c units and join records using internal person keys. DuckDB deduplicates normalized records and computes distinct-patient cohorts. FastAPI and Streamlit share the same calculations.

## Original feature

The Data Quality Observatory summarizes missing required fields, rejected rows, duplicates and normalization actions. Its completeness score is the share of rows with required fields present. The idea comes from the challenge's emphasis on blanks and repeated records.

## Limits

The demo uses generated synthetic data. Official files were processed locally during submission preparation. Sequential keys depend on the full input set. Small-count suppression alone does not prevent inference across repeated queries. This is a hackathon demonstration and should not be used with real patient records.

## Verification

Automated tests exercise controlled fixtures, date boundaries, duplicate handling, malformed inputs and API responses. Full-scale processing was verified locally. Public deployment remains to be verified.
