# Engineering verification

## Findings

- Negative IFCC values could be converted into positive percentages. They are now rejected.
- An unverified RxNorm code was included in the metformin list. It was removed.
- Medication rows without a code were rejected even when the name identified metformin. They can now be processed.
- Broken CSV quoting could consume later records. Unrecoverable quoting errors now stop processing with a logical row number.
- Demo initialization could use an existing local database. Explicit demo and local modes now select separate output directories.

## Scale

The generated benchmark processed 1,480,409 observations and 3,539 patients in 38.12 seconds on the development Windows environment, including the final aggregate query. Generation time was excluded. The conditions and medications tables each contained 3,539 rows, so this was not a complete simulation of the official dataset. Peak memory was not measured.

Rows are streamed from CSV, with the patient map retained in memory. Temporary CSV writes, Python parsing and DuckDB window sorting are likely bottlenecks. Available disk and memory affect results. The benchmark checks the expected cohort count.

## Verification scope

Automated tests exercise calendar boundaries, first medication dates, diagnosis timing, strict thresholds, normalization, malformed records, runtime modes and date-shift consistency. The official dataset was processed locally during submission preparation and the distinct count was independently checked. No public deployment has been performed.

Keyed pseudonymization and additional query-disclosure controls remain unimplemented. This work does not establish suitability for real clinical records.
