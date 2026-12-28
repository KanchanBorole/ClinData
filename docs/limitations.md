# Limitations

The generated scale benchmark covered 1,480,409 observations, but smaller condition and medication tables. Peak memory was not measured. See engineering notes for timing and scope. Demo mode and local mode now use separate default directories.

- The official CSV dataset was processed locally during submission preparation. It is not part of the bundled demo.
- Surrogate IDs depend on the complete input ID set. The project does not implement keyed, cross-dataset pseudonyms.
- Medication normalization recognizes metformin and a small RxNorm list. A complete generic-drug terminology service is outside this build.
- The CSV reader handles expected ISO dates and numeric observations. Text-valued observations are rejected as invalid numeric values.
- Date shifting is a demonstration using 400-year cycles. It preserves calendar age but produces unrealistic dates.
- Count suppression does not protect against repeated overlapping queries. No real patient data should be used.
- Hosting has been configured and documented. No public deployment has been performed.
- The API is a separate local process. Community Cloud deployment covers the dashboard.
