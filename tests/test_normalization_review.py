import pytest
from app.normalization import lab_value, medication_name


@pytest.mark.parametrize("code", ["6809", "860975", "860978", "860981",
                                  "861004", "861007", "861010"])
def test_metformin_product_codes(code):
    assert medication_name("", code) == "metformin"


@pytest.mark.parametrize("label", ["Metformin hydrochloride 500 MG",
                                    "Sitagliptin / metformin"])
def test_metformin_name(label):
    assert medication_name(label, "") == "metformin"


@pytest.mark.parametrize("label", ["non-metformin", "metformin-free", "without metformin"])
def test_negated_name(label):
    assert medication_name(label, "") == label.lower()
    with pytest.raises(ValueError, match="medication_conflict"):
        medication_name(label, "6809")


def test_unknown_label_preserved():
    assert medication_name("  Unmapped  Product ", "999999") == "unmapped product"


@pytest.mark.parametrize("unit", ["MMOL/MOL", "mg/dL", "unknown"])
def test_unsupported_hba1c_units(unit):
    with pytest.raises(ValueError, match="unsupported_unit"):
        lab_value("4548-4", "48", unit)


def test_other_labs_keep_unit_case():
    assert lab_value("1234-5", "3.5", " mL ") == (3.5, "mL", False)
    assert lab_value("1234-5", "3.5", "ML") == (3.5, "ML", False)
