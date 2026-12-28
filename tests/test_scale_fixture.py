from scripts.benchmark import generate
from app.pipeline import run
from app.research import counts


def test_streamed_scale_fixture(tmp_path):
    generate(tmp_path / "input", observations=20000, patients=100)
    report = run(tmp_path / "input", tmp_path / "output")
    assert report["files"]["observations"]["valid"] == 20000
    assert counts(tmp_path / "output" / "clinical.duckdb")["qualifying"] == 100
