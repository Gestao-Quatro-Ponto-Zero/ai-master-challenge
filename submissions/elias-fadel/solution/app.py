"""Continua • uma aplicação local de demonstração, com os dois papéis no mesmo navegador."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

import engine
import trial
import study

ROOT = Path(__file__).resolve().parent
DB = ROOT / "local" / "sessions.sqlite3"
API = FastAPI(title="Continua")
API.include_router(trial.router)
Scenario = Literal["normal", "large", "format", "outage", "offline"]
Mode = Literal["D1", "D2", "demo"]
ARTICLES = engine.ARTICLES


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Start(Input):
    request_id: UUID
    scenario: Scenario = "normal"
    messages: list[str] = Field(min_length=1, max_length=8)
    source: Mode = "demo"
    ref: int | None = None
    contact: bool = False


class Event(Input):
    request_id: UUID
    version: int = Field(ge=0)
    kind: Literal["customer", "take", "agent", "close", "request"]
    text: str = Field(default="", max_length=12000)


class Draft(Input):
    text: str = Field(max_length=12000)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def transaction():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB, timeout=6)
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, data TEXT)")
            con.execute("BEGIN IMMEDIATE")
            yield con
    finally:
        con.close()


def read(con, key):
    row = con.execute("SELECT data FROM tickets WHERE id=?", (key,)).fetchone()
    if row is None:
        raise HTTPException(404, "Atendimento não encontrado.")
    return json.loads(row[0])


def store(con, ticket):
    con.execute("INSERT OR REPLACE INTO tickets VALUES (?,?)",
                (ticket["id"], json.dumps(ticket, ensure_ascii=False)))


def append(ticket, who, text, **extra):
    ticket["version"] += 1
    ticket["events"].append(dict(who=who, text=text, at=now(), **extra))


def analyze(ticket):
    turns = [e["text"] for e in ticket["events"] if e["who"] == "customer"]
    decision = engine.decide(turns, ticket["scenario"])
    if ticket.get("requested") and not decision["risk"]:
        decision.update(intent="person", action="transfer", article=None,
                        rationale="Pedido direto pelo botão de atendimento humano.",
                        topic="Atendimento humano", reason="Transferência solicitada pelo cliente.",
                        next_step="Assumir a conversa e conferir o relato.",
                        reply="Encaminhei seu pedido à equipe. A conversa continua aqui.",
                        draft="Vou seguir com você por aqui.")
        decision["checks"] = ticket["decision"]["checks"] if "decision" in ticket else []
    decision["procedure"] = ARTICLES.get(decision["article"])
    return decision


def apply_decision(ticket, decision):
    if ticket["state"] == "human" and not decision["risk"]:
        # Não exibir como executado um passo da política que a pessoa interrompeu.
        prior = ticket["decision"]
        for field in ("facts", "intent", "similarity", "candidate", "rationale"):
            prior[field] = decision[field]
        prior["next_step"] = "Conferir a última mensagem e decidir como prosseguir."
        prior["draft"] = ""
        return
    ticket["decision"] = decision
    if ticket["state"] == "bot":
        ticket["state"] = {"transfer": "queue", "resolved": "resolved"}.get(decision["action"], "bot")
        append(ticket, "bot", decision["reply"], action=decision["action"],
               reason=decision["reason"], article=decision["article"], checks=decision["checks"])
        if ticket["state"] == "queue":
            ticket["queued_at"] = now()
    # A fila e a responsabilidade humana nunca retornam à automação.


@API.post("/api/tickets")
def create(payload: Start):
    key = str(payload.request_id)
    with transaction() as con:
        if con.execute("SELECT 1 FROM tickets WHERE id=?", (key,)).fetchone():
            return read(con, key)
    item = dict(id=key, state="bot", scenario=payload.scenario, source=payload.source,
                ref=payload.ref, version=0, requests=[], events=[], suggestions=[], requested=payload.contact)
    for text in payload.messages:
        if not text.strip() or len(text) > 12000 or item["state"] == "resolved":
            raise HTTPException(422, "Mensagem vazia, longa demais ou caso já resolvido.")
        append(item, "customer", text.strip())
        apply_decision(item, analyze(item))
    if payload.source == "D2":
        item["suggestions"] = study.predict(payload.messages[0])
    with transaction() as con:
        if con.execute("SELECT 1 FROM tickets WHERE id=?", (key,)).fetchone():
            return read(con, key)
        store(con, item)
    return item


@API.get("/api/tickets/{key}")
def get(key: UUID):
    with transaction() as con:
        return read(con, str(key))


@API.post("/api/tickets/{key}/draft")
def preview(key: UUID, draft: Draft):
    t = get(key)
    return {"warnings": engine.review(draft.text, t["decision"]["facts"])}


@API.post("/api/tickets/{key}/events")
def change(key: UUID, payload: Event):
    request = str(payload.request_id)
    with transaction() as con:
        t = read(con, str(key))
        if request in t["requests"]:
            return t
        if t["version"] != payload.version:
            raise HTTPException(409, "O histórico mudou. Confira a versão mais recente.")
        if t["state"] in ("closed", "resolved"):
            raise HTTPException(409, "Atendimento encerrado.")
        if payload.kind in ("customer", "agent") and not payload.text:
            raise HTTPException(422, "Mensagem vazia.")
        t["requests"].append(request)
        if payload.kind == "take" and t["state"] in ("queue", "bot"):
            if t["state"] == "bot":
                t["decision"]["next_step"] = "Conduzir o caso a partir do histórico."
                t["decision"]["reason"] = "Transferência iniciada pelo atendente."
            t["state"] = "human"
            append(t, "system", "Atendente assumiu a conversa.")
        elif payload.kind == "request" and t["state"] == "bot":
            t["requested"] = True
            if payload.text:
                append(t, "customer", payload.text)
            append(t, "customer", "Quero falar com uma pessoa.")
            apply_decision(t, analyze(t))
        elif payload.kind == "customer":
            append(t, "customer", payload.text)
        elif payload.kind == "agent" and t["state"] == "human":
            append(t, "agent", payload.text, warnings=engine.review(payload.text, t["decision"]["facts"]))
        elif payload.kind == "close" and t["state"] == "human":
            t["state"] = "closed"
            append(t, "system", "Encerrado pelo atendente. Resolução não verificada.")
        else:
            raise HTTPException(409, "Essa ação não está disponível neste estado.")
        store(con, t)

    if payload.kind == "customer":
        # O processamento pode demorar. A mensagem já existe e o humano pode assumir.
        decision = analyze(t)
        with transaction() as con:
            current = read(con, str(key))
            if current["version"] == t["version"]:
                apply_decision(current, decision)
                store(con, current)
            elif current["state"] == "human" and (
                    sum(e["who"] == "customer" for e in t["events"])
                    == sum(e["who"] == "customer" for e in current["events"])):
                # Mudou o responsável, mas a última mensagem ainda é a mesma.
                apply_decision(current, decision)
                store(con, current)
            return current
    return t


@API.get("/api/study")
def report():
    return json.loads((ROOT / "study.json").read_text("utf-8"))


@API.get("/api/sample/{source}")
def sample(source: Literal["D1", "D2"]):
    row = study.sample(source)
    if row is None:
        raise HTTPException(404, "Execute python prepare.py para atualizar os textos filtrados.")
    return row


@API.get("/api/library")
def library():
    return {"articles": ARTICLES, "prepared": study.SAMPLES.is_file()}


@API.post("/api/evaluate")
def evaluate():
    from lab import run
    return run()


@API.get("/api/compare")
def benchmark():
    import compare
    return compare.run()


@API.get("/api/tickets/{key}/contrast")
def contrast(key: UUID):
    opening = get(key)["events"][0]["text"]
    result = []
    for scenario in ("normal", "large", "outage"):
        d = engine.decide([opening], scenario)
        result.append({"scenario": scenario, "action": d["action"], "reason": d["reason"]})
    return result


API.mount("/", StaticFiles(directory=ROOT / "static", html=True), name="site")
