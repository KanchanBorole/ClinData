# Likely judge questions

## Why not compare timestamps directly?

The challenge asks for calendar dates. The parser retains the date as written, so a later time on the first medication day does not qualify.

## How do you avoid double counting?

The query uses distinct person keys and the earliest medication start. Multiple qualifying lab rows do not add patients.

## What if a diagnosis occurs later?

Any diagnosis date is allowed. The date is not part of the eligibility filter.

## How are invalid lab units handled?

Unsupported HbA1c units are rejected with a row number and reason. Supported mmol/mol values are converted to percent.

## What does the quality score mean?

It is the percentage of rows with all required fields present. It does not measure clinical accuracy.

## Can the dashboard use real patient data?

No. It is designed for synthetic challenge data. The current privacy model has important limitations described in the privacy model document.

## Can you answer a different research question?

The API accepts a diagnosis code, normalized medication name, lab code and unit, threshold, age range and optional lab date bounds. Its age is measured at the first matching medication date. Questions outside that cohort shape need a new query.
