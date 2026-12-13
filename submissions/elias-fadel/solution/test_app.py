"""Regressões do fluxo HTTP, incluindo condições de corrida durante a transferência."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import app
import study


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DB", tmp_path / "tickets.sqlite3")
    monkeypatch.setattr(study, "LOCAL", tmp_path)
    monkeypatch.setattr(study, "MODEL", tmp_path / "model.npz")
    monkeypatch.setattr(study, "SAMPLES", tmp_path / "samples.jsonl")
    with TestClient(app.API) as session:
        yield session


def create(client, text="Não consigo enviar o arquivo.", scenario="normal"):
    data = {"request_id": str(uuid4()), "messages": [text], "scenario": scenario}
    ticket = client.post("/api/tickets", json=data)
    assert ticket.status_code == 200
    assert client.post("/api/tickets", json=data).json() == ticket.json()
    return ticket.json()


def message(ticket, kind, text=""):
    return {"request_id": str(uuid4()), "kind": kind, "version": ticket["version"], "text": text}


def test_queue_ownership_and_retries(client):
    t = create(client, "Não consigo anexar. Limpei o cache.", "outage")
    assert t["state"] == "queue"
    url = "/api/tickets/" + t["id"]
    send = message(t, "customer", "Tentei em janela anônima.")
    updated = client.post(url + "/events", json=send).json()
    assert updated["queued_at"] == t["queued_at"]
    assert updated == client.post(url + "/events", json=send).json()
    assert client.post(url + "/events", json=message(t, "take")).status_code == 409
    human = client.post(url + "/events", json=message(updated, "take")).json()
    draft = "Limpe o cache e abra uma janela anônima."
    assert len(client.post(url + "/draft", json={"text": draft}).json()["warnings"]) == 2
    final = client.post(url + "/events", json=message(human, "agent", "Vou verificar.")).json()
    assert sum(e["who"] == "bot" for e in final["events"]) == 1
    assert client.get(url).json() == final
    assert final["events"][-1]["who"] == "agent"
    assert client.post(url + "/events", json=message(final, "close")).json()["state"] == "closed"


def test_agent_can_preempt_a_slow_generation(client, monkeypatch):
    t = create(client)
    url = "/api/tickets/" + t["id"]
    gate, ready = Event(), Event()
    original = app.analyze

    def delayed(snapshot):
        ready.set()
        assert gate.wait(5)
        return original(snapshot)

    monkeypatch.setattr(app, "analyze", delayed)
    payload = message(t, "customer", "O limite é 5 MB.")
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, url + "/events", json=payload)
        try:
            assert ready.wait(5)
            snapshot = client.get(url).json()
            assert snapshot["events"][-1]["text"] == payload["text"]
            assert client.post(url + "/events", json=message(snapshot, "take")).status_code == 200
        finally:
            gate.set()
        final = pending.result().json()
    assert final["state"] == "human" and final["decision"]["article"] is None
    assert final["events"][-1]["who"] == "system"
    assert any(f["message"] == 2 for f in final["decision"]["facts"])


def test_human_still_sees_new_risk(client):
    t = create(client, "Quero um atendente.")
    url = "/api/tickets/" + t["id"] + "/events"
    t = client.post(url, json=message(t, "take")).json()
    t = client.post(url, json=message(t, "customer", "Perdi meus dados.")).json()
    assert t["state"] == "human" and t["decision"]["risk"]
    assert t["events"][-1]["who"] == "customer"


def test_resolution_requires_confirmation(client):
    t = create(client, scenario="format")
    url = "/api/tickets/" + t["id"] + "/events"
    assert t["state"] == "bot"
    t = client.post(url, json=message(t, "customer", "Consegui enviar")).json()
    assert t["state"] == "resolved"
    assert client.post(url, json=message(t, "take")).status_code == 409


def test_lab_is_inspectable_offline(client):
    assert client.get("/").status_code == 200
    assert client.get("/api/sample/D2").status_code == 404
    assert study.predict("upload") == []
    assert client.get("/api/study").json()["d2"]["test"] == 9572
    out = client.post("/api/evaluate").json()
    assert len(out["rows"]) == 14 and len(out["handoff"]) == 16
    assert all(r["actual"] != "resolved" for r in out["rows"] if r["expect"] != "resolved")
    assert len(client.get("/api/library").json()["articles"]) == 2
    for row in out["rows"]:
        payload = {"request_id": str(uuid4()), "messages": row["messages"], "scenario": row["scenario"]}
        t = client.post("/api/tickets", json=payload).json()
        assert t["decision"]["action"] == row["actual"]
