# Architecture

~~~mermaid
flowchart LR
    A[Four CSV files] --> B[Streaming validation]
    B --> C[Date and unit normalization]
    B --> D[Rejection log]
    C --> E[DuckDB deduplication]
    E --> F[Analytical database]
    E --> G[Quality report]
    F --> H[Aggregate cohort query]
    H --> I[FastAPI]
    H --> J[Streamlit]
    G --> I
    G --> J
~~~

The pipeline keeps the patient join map in memory and writes surrogate person keys to analytical tables. CSV candidates are written to a temporary working directory and loaded in bulk. DuckDB removes duplicate normalized records. The dashboard and API use the same query functions.
