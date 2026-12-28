# Privacy model

Keyed HMAC pseudonymization and additional query-disclosure controls remain unimplemented. The sequential keys are unsuitable for stable linkage across independently processed datasets. This application is for synthetic data only.

ClinData is intended for the synthetic hackathon data. The pipeline omits names, addresses and personal identification columns from its analytical tables. Source patient IDs are used in memory to join files. Sequential surrogate keys are consistent across the four tables and reproducible for an identical set of IDs. Adding or removing IDs can change the keys. This is a limitation of the current pseudonymization approach.

The API and dashboard return aggregate cohort results. Cohort counts below 10 are suppressed. The rejection log contains only a source filename, row number and reason. Clinical labels are retained from input, so unexpected identifying text in a label could still be present. Local temporary files and the database should be treated as sensitive working material.

Suppression alone cannot prevent inference from overlapping results. For example, subtracting two nearly identical group counts can reveal whether a person belongs to a group. A fuller disclosure review would consider overlapping cohorts, complementary suppression and limits on repeated queries. These controls are not implemented. Use only the synthetic dataset for the public demo.
