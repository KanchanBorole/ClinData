import pytest
from streamlit.testing.v1 import AppTest

from app.pipeline import run
import app.runtime as runtime


@pytest.fixture
def dashboard(tmp_path, monkeypatch):
    output = tmp_path / "demo"
    run(runtime.ROOT / "demo_data", output)
    monkeypatch.setattr(runtime, "MODE", "demo")
    monkeypatch.setattr(runtime, "OUTPUT", output)
    monkeypatch.setattr(runtime, "DB", output / "clinical.duckdb")
    return AppTest.from_file(str(runtime.ROOT / "streamlit_app.py")).run(timeout=30)


def test_custom_query_keeps_default_and_displays_result(dashboard):
    dashboard.sidebar.radio[0].set_value("Research Insights").run(timeout=30)
    dashboard.button[0].click().run(timeout=30)
    assert not dashboard.exception
    metrics = {item.label: item.value for item in dashboard.metric}
    assert metrics["Qualifying patients"] == "35"
    assert metrics["Custom qualifying patients"] == "35"


def test_custom_query_unit_and_suppressed_result(dashboard):
    dashboard.sidebar.radio[0].set_value("Research Insights").run(timeout=30)
    dashboard.selectbox[0].set_value("mmol/mol")
    dashboard.number_input[2].set_value(39.0)
    dashboard.button[0].click().run(timeout=30)
    assert not dashboard.exception
    assert dashboard.metric[1].value == "35"
    dashboard.selectbox[0].set_value("%")
    dashboard.number_input[2].set_value(99.0)
    dashboard.button[0].click().run(timeout=30)
    assert dashboard.metric[1].value == "Suppressed"


def test_custom_query_reversed_age_range(dashboard):
    dashboard.sidebar.radio[0].set_value("Research Insights").run(timeout=30)
    dashboard.number_input[0].set_value(80)
    dashboard.number_input[1].set_value(20)
    dashboard.button[0].click().run(timeout=30)
    assert not dashboard.exception
    assert dashboard.warning
    assert len(dashboard.metric) == 1


def test_validation_outcomes_visible_and_persist(dashboard):
    dashboard.sidebar.radio[0].set_value("Adversarial Testing").run(timeout=30)
    dashboard.button[0].click().run(timeout=30)
    assert not dashboard.exception
    assert len(dashboard.success) == 3
    assert all("Passed" in item.value for item in dashboard.success)
    dashboard.run(timeout=30)
    assert len(dashboard.success) == 3
