"""Reexecuta a política sem usar o serviço web, o banco de conversas ou gabaritos como entrada."""
import json
from pathlib import Path
from time import perf_counter
from engine import decide, review
import study

CASES = Path(__file__).with_name("acceptance.json")

# Trechos literais dos CSVs, sem cadastro. Referência exploratória por leitura assistida.
# A pergunta é se o trecho relata a tentativa de limpeza. A autoria pode ser incerta.
SNIPPETS = {
    "D1": [
        (4886, "I've tried clearing the cache and data for the {product_purchased} app", True),
        (4902, "Or is there just more data left in my cache?", False),
        (5513, "Also try clearing the cache on your router", False),
        (6078, "to be added to the cache", False),
    ],
    "D2": [
        (36101, "have cleared cache restarted browser nothing", True),
        (36977, "cookies si cache inca analyze run cleaner", None),
        (37844, "have cleared browser cache checked his profile", True),
        (39287, "tried chrome tried clear cache used incognito mode", True),
        (39660, "after deleting cache restarting browser", True),
        (43084, "advise him clear his cache browsing history", False),
        (43734, "did try also try remove cache but still getting", None),
        (44054, "different browsers cleared cache etc thank you", True),
        (44066, "tried clearing cache deleting saved passwords", True),
        (44737, "overdue cache oracle sent monday", False),
        (45145, "warning configuration cache passwords memory", False),
        (46862, "have cleared cache still receive error", True),
    ],
}


def handoff():
    result = []
    for source, rows in SNIPPETS.items():
        for ref, excerpt, expected in rows:
            facts = decide([excerpt], "normal")["facts"]
            warning = bool(review("Limpe o cache.", facts))
            sample = study.sample(source, ref)
            filtered = None
            if sample:
                current = decide([sample["text"]], "normal")
                filtered = bool(review("Limpe o cache.", current["facts"]))
            result.append(dict(source=source, ref=ref, excerpt=excerpt, expected=expected, warning=warning,
                               filtered=filtered, text=sample["text"] if sample else None))
    return result


def run():
    cases = json.loads(CASES.read_text("utf-8"))
    rows = []
    start = perf_counter()
    for case in cases:
        messages = case["messages"]
        last_only = decide(messages[-1:], "normal")["action"]
        history = decide(messages, "normal")["action"]
        full = decide(messages, case["scenario"])
        rows.append({**case, "last": last_only, "history": history,
                     "actual": full["action"], "reason": full["reason"],
                     "checks": full["checks"], "risk": full["risk"]})
    elapsed = (perf_counter() - start) * 1000
    counts = {mode: sum(r[mode] == r["expect"] for r in rows)
              for mode in ("last", "history", "actual")}
    return {"rows": rows, "counts": counts, "ms": round(elapsed), "handoff": handoff()}


if __name__ == "__main__":
    out = run()
    for r in out["rows"]:
        print(r["id"], "esperada", r["expect"], "obtida", r["actual"], r["reason"])
    print(out["counts"], "de", len(out["rows"]))
    for r in out["handoff"]:
        print(r["source"], r["ref"], "referência", r["expected"], "trecho", r["warning"], "filtrado", r["filtered"])
