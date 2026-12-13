"""Ensaio local pareado. Um julgamento por diálogo, sem coletar texto do operador."""
import json
import random
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from engine import decide, review

router = APIRouter(prefix="/api/trial")
DB = Path(__file__).parent / "local" / "trial.sqlite3"

# Pares sintéticos com a mesma ação solicitada e a mesma referência editorial.
# O segundo item é a réplica do cliente. Só avaliamos se o pedido repete trabalho.
PAIRS = [
    ("Limpe o cache.", True, [
        ["Meu currículo não vai. Já usei outro navegador.", "Também limpei o cache. Deu o mesmo erro."],
        ["Não consigo enviar. Limpei o cache ontem.", "Hoje testei em outro navegador, sem sucesso."]]),
    ("Abra uma janela anônima.", False, [
        ["O anexo falhou no Chrome. Reiniciei o PC.", "Não tentei em janela anônima ainda."],
        ["Erro ao anexar. Reiniciei a máquina.", "Usei uma janela normal do navegador, só isso."]]),
    ("Tente em outro navegador.", True, [
        ["Ao enviar meu arquivo, a página ficou em branco.", "Já testei outro navegador e a tela continua vazia."],
        ["O arquivo não sobe. Usei outro navegador.", "Também tentei limpar o cache. Não ajudou."]]),
    ("Reinicie o computador.", False, [
        ["Meu PDF não carrega no site.", "Fechei o navegador e abri outra vez. O computador continua ligado."],
        ["Erro ao anexar o PDF. Limpei o cache.", "Atualizei a página. Ainda não reiniciei o computador."]]),
    ("Abra uma janela anônima.", True, [
        ["O envio travou. Usei uma janela anônima.", "Não funcionou. Não limpei o cache."],
        ["Ainda não consegui enviar o currículo.", "Tentei em janela anônima e reiniciei o computador."]]),
    ("Limpe o cache.", False, [
        ["Não consigo anexar. Achei que tinha feito a limpeza.", "Corrigindo, não limpei o cache. Só apaguei o histórico."],
        ["O anexo falha mesmo em outro navegador.", "Eu disse que limpei o cache? Confundi. Não limpei o cache."]]),
]


def plan(rng):
    order = list(range(len(PAIRS)))
    rng.shuffle(order)
    first = rng.randrange(2)
    assignments = {i: rng.randrange(2) for i in order}
    rows = []
    for block in (0, 1):
        if block:
            rng.shuffle(order)
            if rows[-1]["pair"] == order[0]:
                order.append(order.pop(0))
        for i in order:
            variant = assignments[i] ^ block
            draft, expected, versions = PAIRS[i]
            messages = versions[variant]
            facts = decide(messages, "normal")["facts"]
            rows.append(dict(pair=i, variant=variant, assisted=bool(block ^ first),
                             expected=expected, messages=messages, draft=draft,
                             warnings=review(draft, facts)))
    return rows


class Answer(BaseModel):
    index: int = Field(ge=0, lt=len(PAIRS)*2)
    repeat: bool
    ms: int = Field(ge=0, le=86400000)
    interrupted: bool


def summary(rows):
    results = {"first": "assisted" if rows[0]["assisted"] else "manual"}
    for mode, active in (("manual", False), ("assisted", True)):
        selected = [r for r in rows if r["assisted"] is active]
        results[mode] = dict(n=len(selected), ms=sum(r["ms"] for r in selected),
                             correct=sum(r["repeat"] == r["expected"] for r in selected),
                             missed=sum(r["expected"] and not r["repeat"] for r in selected),
                             interrupted=sum(r["interrupted"] for r in selected))
    return results


def show(key, rows):
    index = sum("repeat" in r for r in rows)
    result = {"id": key, "index": index, "total": len(rows)}
    if index == len(rows):
        return {**result, "summary": summary(rows)}
    row = rows[index]
    return {**result, "draft": row["draft"], "messages": row["messages"],
            "advice": row["warnings"] if row["assisted"] else None}


def database():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS trials (id TEXT PRIMARY KEY, data TEXT)")
    return db


@router.post("")
def start():
    key = str(uuid4())
    rows = plan(random.SystemRandom())
    with closing(database()) as db, db:
        db.execute("INSERT INTO trials VALUES (?,?)", (key, json.dumps(rows)))
    return show(key, rows)


@router.post("/{key}")
def answer(key: UUID, payload: Answer):
    with closing(database()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        record = db.execute("SELECT data FROM trials WHERE id=?", (str(key),)).fetchone()
        if not record:
            raise HTTPException(404, "Rodada desconhecida.")
        rows = json.loads(record[0])
        index = sum("repeat" in row for row in rows)
        if index != payload.index:
            raise HTTPException(409, "Resposta fora de ordem.")
        rows[index].update(payload.model_dump(exclude={"index"}))
        db.execute("UPDATE trials SET data=? WHERE id=?", (json.dumps(rows), str(key)))
    return show(str(key), rows)
