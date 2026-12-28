import pytest
import app.runtime as runtime


def test_local_mode_requires_prepared_database(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "MODE", "local")
    monkeypatch.setattr(runtime, "DB", tmp_path / "missing.duckdb")
    monkeypatch.setattr(runtime, "OUTPUT", tmp_path)
    with pytest.raises(FileNotFoundError, match="Run the pipeline first"):
        runtime.ensure_demo()


def test_demo_initializes_without_original_data(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "MODE", "demo")
    monkeypatch.setattr(runtime, "DB", tmp_path / "clinical.duckdb")
    monkeypatch.setattr(runtime, "OUTPUT", tmp_path)
    runtime.ensure_demo()
    assert runtime.DB.exists()
    assert runtime.report()["mode"] == "synthetic demo"
