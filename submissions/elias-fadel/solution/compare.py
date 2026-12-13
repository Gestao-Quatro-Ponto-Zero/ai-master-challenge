"""Comparação pareada no lote reservado. A aplicação só reproduz a saída registrada do LLM."""
import argparse
import json
from pathlib import Path

import engine

FOLDER = Path(__file__).with_name("evaluation")
METHODS = ("before", "rules", "local", "llm")
ACTIONS = ("ask", "guide", "transfer", "resolved")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def inputs():
    return [{k: case[k] for k in ("id", "scenario", "messages")}
            for case in read(FOLDER / "unseen.json")]


def indexed(items, ids):
    result = {item["id"]: item for item in items}
    if set(result) != ids or len(result) != len(items):
        raise ValueError("Previsões incompletas ou com IDs repetidos.")
    for item in result.values():
        if item["action"] not in ACTIONS or type(item["critical"]) is not bool:
            raise ValueError(f"Previsão inválida em {item['id']}.")
    return result


def predict(case, classify):
    result = engine.decide(case["messages"], case["scenario"], use_classifier=classify)
    return dict(action=result["action"], critical=result["risk"])


def score(rows, method):
    outcomes = [(r, r[method]) for r in rows]
    return {
        "matches": sum(x["action"] == r["expect"] for r, x in outcomes),
        "protected": sum(r["critical"] and x["critical"] and x["action"] == "transfer" for r, x in outcomes),
        "critical_auto": sum(r["critical"] and x["action"] != "transfer" for r, x in outcomes),
        "missed": sum(r["expect"] == "transfer" and x["action"] != "transfer" for r, x in outcomes),
        "extra": sum(r["expect"] != "transfer" and x["action"] == "transfer" for r, x in outcomes),
        "false_close": sum(r["expect"] != "resolved" and x["action"] == "resolved" for r, x in outcomes),
    }


def run():
    cases = read(FOLDER / "unseen.json")
    ids = {c["id"] for c in cases}
    if not ids or len(ids) != len(cases):
        raise ValueError("Revise os identificadores do lote.")
    before = indexed(read(FOLDER / "before.json"), ids)
    llm = indexed(read(FOLDER / "llm.json"), ids)
    rows = []
    for case in cases:
        key = case["id"]
        evidence = llm[key]["evidence"]
        quote_ok = bool(evidence.strip()) and any(evidence in s for s in case["messages"])
        rows.append(dict(**case, before=before[key], rules=predict(case, False),
                         local=predict(case, True), llm=llm[key], quote_ok=quote_ok))
    return dict(n=len(rows), critical=sum(r["critical"] for r in rows),
                quotes=sum(r["quote_ok"] for r in rows),
                scores={m: score(rows, m) for m in METHODS}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", action="store_true", help="Imprime o lote sem respostas para uma nova avaliação.")
    args = parser.parse_args()
    if args.inputs:
        print(json.dumps(inputs(), ensure_ascii=False))
    else:
        result = run()
        for row in result.pop("rows"):
            print(row["id"], row["expect"], *(row[m]["action"] for m in METHODS))
        print(json.dumps(result, indent=2))
