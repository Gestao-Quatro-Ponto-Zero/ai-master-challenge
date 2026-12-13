"""Casos de desenvolvimento e integridade da comparação publicada."""
import hashlib

import pytest

import compare
import engine


STRESS = compare.read(compare.FOLDER / "stress.json")


@pytest.mark.parametrize("case", STRESS)
def test_conflicts_with_large_upload(case):
    decision = engine.decide([case["text"]], "large")
    assert decision["action"] == case["expected"]
    assert decision["risk"] == (case["group"] in ("perda", "financeiro"))
    if decision["action"] == "transfer":
        assert decision["article"] is None


def test_reserved_inputs_and_first_scores():
    raw = (compare.FOLDER / "unseen.json").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == "cbb4e982aa2a938b53699b407be185b7e5a85a7c455e5fa248899c1a3d08ebcf"
    blind = compare.inputs()
    assert len(blind) == 36
    assert all(set(item) == {"id", "messages", "scenario"} for item in blind)
    result = compare.run()
    assert result["quotes"] == result["n"]
    assert result["critical"] == 8
    assert len(STRESS) == 24 and sum(c["expected"] == c["before"] for c in STRESS) == 15
    frozen = compare.read(compare.FOLDER / "first.json")
    by_id = {r["id"]: r for r in frozen["results"]}
    assert len(by_id) == len(frozen["results"]) == result["n"]
    original = [{**r, **by_id[r["id"]]} for r in result["rows"]]
    for method in compare.METHODS:
        assert compare.score(original, method) == result["first"][method]
        for key, value in frozen["scores"][method].items():
            assert result["first"][method][key] == value


def test_reserved_confirmation_followups():
    data = compare.confirmations()
    assert data["positive"] == data["negative"] == 12
    assert len({row["id"] for row in data["rows"]}) == 24
    assert data["current"]["false_close"] == 0
    assert data["current"]["confirmed"] >= data["first"]["confirmed"]


def test_excess_transfers_are_preferable_to_missing_a_risk():
    result = compare.run()
    current = result["scores"]["local"]
    assert current["protected"] == result["critical"]
    assert current["missed"] == current["false_close"] == 0
    assert current["extra"] <= 4


def test_invalid_predictions_do_not_get_a_score():
    row = {"id": "X", "action": "guide", "critical": False}
    for invalid in ([], [row, row], [dict(row, action="ignore")], [dict(row, critical=1)]):
        with pytest.raises(ValueError):
            compare.indexed(invalid, {"X"})
