"""Streamlit presentation of computed aggregate results."""
import pandas as pd
import plotly.express as px
import streamlit as st
from app.adversarial import demonstrate
from app.normalization import lab_value
from app.research import counts, disclose, research
from app.runtime import DB, ensure_demo, report

st.set_page_config(page_title="ClinData", page_icon="✚", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1200px; padding-top: 2rem}
h1,h2,h3 {color: #17365d}
[data-testid="stMetric"] {background: #edf5ff; padding: 1rem; border-radius: 12px}
</style>
""", unsafe_allow_html=True)
ensure_demo()
quality = report()
st.sidebar.title("ClinData")
page = st.sidebar.radio("Workspace", ["Overview", "Research Insights", "Data Quality Observatory",
                                      "Privacy & Security", "Pipeline & Audit", "Adversarial Testing",
                                      "Documentation"])
st.sidebar.caption("Privacy-First Clinical Data Intelligence")
st.title(page)
st.caption("ClinData · Privacy-First Clinical Data Intelligence")
st.info("Dataset: " + quality.get("mode", "local dataset"))

def number(item):
    return "Suppressed" if item["suppressed"] else f'{item["count"]:,}'

if page == "Overview":
    st.subheader("Clinical research workspace")
    st.write("Explore a reproducible clinical cohort analysis and the quality of its source records.")
    cols = st.columns(3)
    cols[0].metric("Rows read", f'{sum(x.get("read", 0) for x in quality["files"].values()):,}')
    cols[1].metric("Valid rows", f'{sum(x.get("valid", 0) for x in quality["files"].values()):,}')
    cols[2].metric("Rejected rows", f'{sum(x.get("rejected", 0) for x in quality["files"].values()):,}')
    st.success("Pipeline completed")
elif page == "Research Insights":
    st.write("How many patients aged 18 or over when they started metformin, with type 2 diabetes, had at least one HbA1c above 5.7% after their first metformin date?")
    result = research(DB)
    st.metric("Qualifying patients", number(result["qualifying"]))
    st.caption("Counts below 10 are suppressed.")
    for key, label in [("diagnosis", "Type 2 diabetes"), ("medication", "Metformin, any diagnosis"),
                       ("both", "Both diagnosis and medication"), ("age_eligible", "Age 18+ with both")]:
        st.write(f"{label} · {number(result[key])}")
    with st.expander("Business rules"):
        st.write("SNOMED 44054006 with description Diabetes, any diagnosis date. Earliest metformin start determines age. LOINC 4548-4 must exceed 5.7% on a strictly later calendar day.")
    st.divider()
    st.subheader("Custom Research Query")
    st.caption("Explore a different cohort. Age is measured at the first matching medication start.")
    with st.form("custom_research"):
        medication = st.text_input("Medication (normalized name)", value="metformin")
        left, right = st.columns(2)
        min_age = left.number_input("Minimum age", min_value=0, max_value=9999, value=18, step=1)
        max_age = right.number_input("Maximum age", min_value=0, max_value=9999, value=120, step=1)
        left, right = st.columns(2)
        threshold = left.number_input("HbA1c threshold", min_value=0.0, max_value=1000.0, value=5.7, step=0.1)
        unit = right.selectbox("HbA1c threshold unit", ["%", "mmol/mol"])
        submitted = st.form_submit_button("Run Research Query", type="primary")
    if submitted:
        st.session_state.pop("custom_result", None)
        if not medication.strip() or min_age > max_age:
            st.warning("Enter a medication and an age range with minimum no greater than maximum.")
        else:
            try:
                percent, _, _ = lab_value("4548-4", str(threshold), unit)
            except ValueError:
                st.warning("Enter a valid HbA1c threshold for the selected unit.")
            else:
                result = counts(DB, medication=medication, min_age=min_age, max_age=max_age,
                                threshold=percent, lab_unit="%")
                st.session_state["custom_result"] = disclose(result["qualifying"])
    if "custom_result" in st.session_state:
        st.metric("Custom qualifying patients", number(st.session_state["custom_result"]))
        st.caption("Result from the last submitted query. Counts below 10 are suppressed.")
elif page == "Data Quality Observatory":
    frame = pd.DataFrame([{"file": key, "valid": val.get("valid", 0),
                           "rejected": val.get("rejected", 0)}
                          for key, val in quality["files"].items()])
    st.plotly_chart(px.bar(frame, x="file", y=["valid", "rejected"], barmode="stack",
                           color_discrete_sequence=["#2878bd", "#a0b6ce"]), width="stretch")
    total = sum(x.get("read", 0) for x in quality["files"].values())
    valid = sum(x.get("valid", 0) for x in quality["files"].values())
    missing = sum(x.get("missing_rows", 0) for x in quality["files"].values())
    st.metric("Required-field completeness", f"{100 * (total - missing) / total if total else 0:.1f}%")
    st.caption("Rows with all required fields present divided by rows read. This measures field completeness, not clinical quality.")
    st.dataframe(pd.DataFrame(quality["files"]).fillna(0).astype(int))
    st.write("Normalization actions", quality["normalization"])
elif page == "Privacy & Security":
    st.write("Analytical tables use internal sequential person keys and omit names, addresses and personal ID fields. The keys are stable for the same input set and can change when the set changes.")
    st.write("The interface returns aggregate results. Counts under 10 are suppressed. Repeated overlapping queries can still reveal information, so this demo is not suitable for real patient data.")
    st.write("Example suppressed response", {"suppressed": True, "count": None})
elif page == "Pipeline & Audit":
    st.metric("Processing time", f'{quality["seconds"]} s')
    st.json(quality)
    from app.runtime import OUTPUT
    if (OUTPUT / "history.jsonl").exists():
        st.write("Processing history")
        st.code((OUTPUT / "history.jsonl").read_text(encoding="utf-8"))
    st.caption("The local rejection log contains source filename, logical CSV row number and reason.")
elif page == "Adversarial Testing":
    st.write("Run three malformed-data examples against an isolated copy of the generated demo.")
    if st.button("Run data validation examples"):
        with st.spinner("Running synthetic validation examples…"):
            st.session_state["validation_results"] = demonstrate()
    if "validation_results" in st.session_state:
        st.subheader("Validation results")
        for case in st.session_state["validation_results"]:
            (st.success if case["passed"] else st.error)(f'{case["case"]} · {case["reason"]} · {"Passed" if case["passed"] else "Failed"}')
elif page == "Documentation":
    st.write("CSV files → validation and normalization → DuckDB → aggregate queries → dashboard and API.")
    st.write("Dates retain their written calendar day. Blank stop dates are allowed. HbA1c is converted from mmol/mol when present. Unmapped drug names retain their normalized source label.")
    st.write("See README.md and docs/ for setup, limitations and the demo script.")
