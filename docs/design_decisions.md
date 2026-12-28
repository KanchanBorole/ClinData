# Design decisions

## Medication and lab normalization review

The metformin list contains RxNorm 6809, 860975, 860978, 860981, 861004, 861007 and 861010. These were checked against published terminology descriptions. References include [NLM LOINC](https://loinc.org/LP33332-5), [CMS formulary examples](https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/CMS/2020_benchmark-drug-formulary.pdf), [860975](https://docs.medintell.co/coding-standards/rxnorm/), [860978](https://ndclist.com/rxnorm/rxcui/860978), [861004](https://bioportal.bioontology.org/ontologies/RXNORM?conceptid=861004&p=classes), [861007](https://bioportal.bioontology.org/ontologies/RXNORM?conceptid=861007&p=classes) and [861010](https://bioportal.bioontology.org/ontologies/RXNORM?conceptid=861010&p=classes).

Explicit negations such as non-metformin and metformin-free are not classified as metformin. A recognized code paired with such a negation is rejected as a conflict. Unknown labels remain whitespace- and case-normalized. This is a limited mapping, not a complete RxNorm terminology service.

HbA1c accepts percent, percentage, percent labels and the exact units mmol/mol or mmol / mol. Other HbA1c units are rejected. Other numeric observations retain their written unit, including case, and are not converted. Query those observations using the matching unit. No analyte-specific unit validation is available for other labs.

Medication code or description can be blank when the other identifies the drug. Unrecoverable CSV quoting errors stop the run because record boundaries cannot be determined reliably. Timestamp normalization counts date fields encountered, not necessarily distinct rows.

## Processing scale

CSV rows are streamed with the patient join map kept in memory. Temporary normalized files and DuckDB window sorting require disk and memory. Python parsing, disk writes and sorting are expected bottlenecks. See the engineering notes for measured results.

## Dates

Read ISO dates and timestamps as written. Parse the full timestamp to reject impossible dates and times, then retain its calendar date without converting timezone. Birth dates and medication starts are required. Condition starts and stop dates may be blank. A stop before a known start is rejected. Age is completed years on the first medication date. A February 29 birthday advances on March 1 in a non-leap year under this convention.

## Clinical matching

Type 2 diabetes requires code 44054006 and the case-insensitive description Diabetes. Diagnosis date does not restrict eligibility. Metformin matches its name or a small documented RxNorm set in `app/normalization.py`. Other drug names are lowercased and whitespace-normalized, without guessing their ingredients. Combination labels containing metformin are included. The first start is taken across all matching rows.

Only LOINC 4548-4 is used for the default lab. Percent labels are standardized and mmol/mol values use the NGSP conversion 0.09148 × IFCC + 2.152. Unsupported HbA1c units and non-finite or out-of-range HbA1c values are rejected. Other numeric labs retain their written unit and case and must be queried in that unit. Values must be strictly greater than the threshold and, by default, occur on a later day.

## Records

Missing required fields, invalid dates, unknown patient references and malformed rows are rejected with a reason and logical CSV row number. Blank optional dates are retained as null. The first patient row for a repeated source ID wins. Other duplicates are identified after normalization using all stored columns for that table. Thus two identical values on the same day collapse even when their source times differ. Rejected duplicates are logged too.

The quality score is the percentage of input rows with all required fields present. It measures completeness of fields, not correctness or medical quality. Normalization counts are actions observed during input processing and can include rows later rejected or deduplicated.

## Date shifting

The optional demonstration in `app/date_shifting.py` shifts every clinical date for a person by one or two Gregorian 400-year cycles in a separate database copy. This preserves day differences, birthdays and age at first medication. The unusually large shifts make it a mathematical demonstration, unsuitable as a practical anonymization method. Dates near database limits require separate handling.

