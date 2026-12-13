"""Regressões com exemplos conhecidos. As entradas do sorteio exigem prepare.py."""
from unittest.mock import patch
from uuid import uuid4

import pytest

import engine
from lab import SNIPPETS
import study


# Dois documentos de TI têm referência indeterminada e ficam fora do placar.
KNOWN = [(source, ref, excerpt, expected)
         for source, cases in SNIPPETS.items()
         for ref, excerpt, expected in cases if expected is not None]


def cache_warning(text):
    facts = engine.decide([text], "normal")["facts"]
    return bool(engine.review("Limpe o cache.", facts))


@pytest.mark.parametrize("source,ref,excerpt,expected", KNOWN)
def test_masked_excerpts(source, ref, excerpt, expected):
    # Sem o vocabulário do corpus, os termos essenciais ainda precisam sobreviver.
    text = study.mask_text(excerpt, set())
    assert "cache" in text.lower()
    assert cache_warning(text) is expected


@pytest.mark.parametrize("denial", ["not", "never", "haven't", "hasn’t", "didn't"])
def test_denials(denial):
    text = study.mask_text(f"{denial} cleared the cache", set())
    assert text == denial.replace("’", "'") + " cleared the cache"
    assert not cache_warning(text)


def test_upload_and_privacy():
    original = ("cannot upload attachment AnaTeste upload@cache.example "
                "https://cache.example/secret cache-123 upload_id #file 555-1234")
    assert study.mask_text(original, set()) == "cannot upload attachment …"
    assert study.mask_text("Não limpei o cache", set()) == "Não limpei o cache"


@pytest.mark.skipif(not study.SAMPLES.is_file(), reason="Execute python prepare.py para gerar o sorteio")
@pytest.mark.parametrize("source,ref,excerpt,expected", KNOWN)
def test_draw_to_draft_review(source, ref, excerpt, expected):
    # Fixar só o ID sorteado. A política recebe o texto completo da demo,
    # sem usar o trecho literal nem a categoria como entrada.
    def pick(rows):
        return next(row for row in rows if row["id"] == ref)

    with patch.object(study.random, "choice", pick):
        row = study.sample(source)
    assert set(row) == {"id", "text", "label"}
    assert row["id"] == ref
    assert (row["label"] is None) == (source == "D1")
    assert "cache" in row["text"].lower()
    assert cache_warning(row["text"]) is expected


def test_break_even_volume():
    cases = study.scenarios()["scenarios"]
    assert [row["break_even_cases"] for row in cases] == [429, None, None]


@pytest.mark.skipif(not study.SAMPLES.is_file(), reason="Execute python prepare.py para gerar o sorteio")
def test_lab_to_ticket_to_private_review(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import app

    monkeypatch.setattr(app, "DB", tmp_path / "tickets.sqlite3")
    with TestClient(app.API) as client:
        rows = client.post("/api/evaluate").json()["handoff"]
        assert len(rows) == 16
        for row in rows:
            if row["expected"] is None:
                continue
            payload = dict(request_id=str(uuid4()), source=row["source"], ref=row["ref"], messages=[row["text"]])
            ticket = client.post("/api/tickets", json=payload).json()
            url = "/api/tickets/" + ticket["id"]
            take = dict(request_id=str(uuid4()), version=ticket["version"], kind="take")
            assert client.post(url + "/events", json=take).json()["state"] == "human"
            advice = client.post(url + "/draft", json={"text": "Limpe o cache."}).json()
            assert bool(advice["warnings"]) == row["filtered"] == row["expected"]
