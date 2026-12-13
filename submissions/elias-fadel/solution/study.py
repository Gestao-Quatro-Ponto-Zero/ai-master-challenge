"""Estudo local do desafio 002. Uso: python study.py PASTA_CSV.

Importar este módulo não abre CSVs nem exige bibliotecas científicas.
"""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from math import ceil
from pathlib import Path
import random
import re

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / "local"
MODEL = LOCAL / "model.npz"
# Uma instalação anterior pode ter eliminado termos essenciais como "cache".
SAMPLES = LOCAL / "samples-v2.jsonl"

# As posições de D2 e o vocabulário revisado da demonstração dependem desta versão.
FILES = {
    "d1": ("customer_support_tickets.csv",
           "b06a9cde84da65db388bd964d75f88ee1eed96607cf75d0c35f09c3f11bf8bea"),
    "d2": ("all_tickets_processed_improved_v3.csv",
           "044fdace33fa564e1e60453f2941dafc95539c99878b0d32746950394b9dd4d4"),
}
CHANNEL, KIND, PRIORITY = "Ticket Channel", "Ticket Type", "Ticket Priority"
STATUS, DESC, RATING = "Ticket Status", "Ticket Description", "Customer Satisfaction Rating"
TARGETS = {"type": KIND, "priority": PRIORITY, "subject": "Ticket Subject"}
TOKEN = re.compile(r"(?u)\b\w\w+\b")


@lru_cache(maxsize=1)
def _model(version):
    import numpy as np
    with np.load(MODEL, allow_pickle=False) as data:
        vocab = {word: i for i, word in enumerate(data["terms"].tolist())}
        return vocab, data["idf"], data["weights"], data["bias"], data["classes"]


def predict(text: str) -> list[str]:
    """Duas sugestões de TI. Abstenção se faltar modelo ou termo conhecido."""
    if not MODEL.is_file():
        return []
    try:
        import numpy as np
        vocab, idf, weights, bias, classes = _model(MODEL.stat().st_mtime_ns)
    except (ImportError, OSError, ValueError, KeyError):
        return []
    counts = Counter(vocab[t] for t in TOKEN.findall(text.lower()) if t in vocab)
    if not counts:
        return []
    # Mesmo TF sublinear e normalização L2 do treino. Só os pesos são carregados.
    idx = list(counts)
    x = (1 + np.log(list(counts.values()))) * idf[idx]
    scores = weights[:, idx] @ (x / np.linalg.norm(x)) + bias
    return classes[np.argsort(-scores, kind="stable")[:2]].tolist()


@lru_cache(maxsize=1)
def _samples(version):
    rows = {"D1": [], "D2": []}
    with SAMPLES.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            rows["D1" if row["label"] is None else "D2"].append(row)
    return rows


def sample(source: str, ref: int | None = None) -> dict | None:
    """O laboratório pode fixar o ID para reproduzir o mesmo sorteio."""
    if not SAMPLES.is_file():
        return None
    rows = _samples(SAMPLES.stat().st_mtime_ns).get(source)
    if ref is not None:
        return next((r.copy() for r in rows if r["id"] == ref), None)
    return random.choice(rows).copy() if rows else None


def read(folder, source):
    import pandas as pd
    name, digest = FILES[source]
    path = next((p for p in (folder / name, folder / f"{source}-{name}") if p.is_file()), None)
    if not path:
        raise SystemExit(f"Arquivo ausente em {folder}: {name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"{path.name} difere da versão estudada. Confira a versão e a ordem das linhas.")
    return pd.read_csv(path)


def extremes(values, groups):
    """Refaz a busca dos dois extremos em cada sorteio, preservando os tamanhos."""
    import numpy as np
    import pandas as pd
    idx, keys = pd.factorize(pd.MultiIndex.from_frame(groups.loc[values.index]), sort=True)
    n = np.bincount(idx)
    y = values.to_numpy(dtype=float)
    means = np.bincount(idx, weights=y) / n
    rng = np.random.default_rng(2026)
    count = 0
    gap = np.ptp(means)
    for _ in range(9_999):
        shuffled = np.bincount(idx, weights=rng.permutation(y)) / n
        count += int(np.ptp(shuffled) >= gap - 1e-12)

    def point(i):
        return {"group": list(keys[i]), "n": int(n[i]), "value": round(means[i], 6)}

    return {"min": point(means.argmin()), "max": point(means.argmax()),
            "n_range": [int(n.min()), int(n.max())], "as_extreme": count, "draws": 9999}


def operations(d):
    import pandas as pd
    from scipy.stats import chi2_contingency, kruskal
    status, rating = d[STATUS], d[RATING]
    critical = d[PRIORITY] == "Critical"
    sensitive = ["Cancellation request", "Refund request"]
    flagged = critical | d[KIND].isin(sensitive)
    extra = d["Ticket Subject"].isin(sensitive) & ~flagged
    closed = status.eq("Closed")
    assert closed.equals(rating.notna())
    start = pd.to_datetime(d["First Response Time"])
    end = pd.to_datetime(d["Time to Resolution"])
    delta = (end - start).dt.total_seconds() / 3600
    positive = delta[delta > 0]
    adjusted = delta.mask(delta < 0, delta + 24)
    groups = d[[CHANNEL, KIND, PRIORITY]]
    tests, levels = {}, {}
    for key, cols in [("channel", [CHANNEL]), ("type", [KIND]), ("priority", [PRIORITY]),
                      ("combined", list(groups))]:
        g = d.groupby(cols).ngroup()
        table = pd.crosstab(g, status)
        scores = rating[closed].groupby(g[closed])
        tests[key] = {"status_p": round(chi2_contingency(table).pvalue, 5),
                      "csat_p": round(kruskal(*(x for _, x in scores)).pvalue, 5)}
        if len(cols) == 1:
            by = d[cols[0]]
            summary = pd.crosstab(by, status)
            summary["csat"] = rating.groupby(by).mean().round(4)
            summary["positive_h"] = positive.groupby(by).mean().round(4)
            summary["plus24_h"] = adjusted.groupby(by).mean().round(4)
            levels[key] = summary.to_dict("index")
    return {
        "total": len(d), "open": status.eq("Open").sum(),
        "pending": status.eq("Pending Customer Response").sum(), "closed": closed.sum(),
        "critical_open": (critical & status.eq("Open")).sum(),
        "critical_pending": (critical & status.eq("Pending Customer Response")).sum(),
        "first_response": start.notna().groupby(status).sum().to_dict(),
        "negative": (delta < 0).sum(), "zero": (delta == 0).sum(), "positive": len(positive),
        "same_seconds": (start.dt.second == end.dt.second).sum(),
        "csat": rating.mean(), "top2box": rating[closed].ge(4).mean(),
        "flags": flagged.sum(), "extra_flags": extra.sum(), "extra_by_status": status[extra].value_counts().to_dict(),
        "levels": levels, "tests": tests, "combinations": d.groupby(list(groups)).ngroups,
        "extremes": {key: extremes(y, groups) for key, y in {
            "csat": rating[closed], "top2box": rating[closed].ge(4), "closed": closed,
            "pending": status.eq("Pending Customer Response"), "positive_h": positive}.items()},
    }


def customer_text(d):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.model_selection import GroupKFold
    from sklearn.svm import LinearSVC
    text = d[DESC]
    multi = d.groupby(DESC)[KIND].nunique()
    cache = "I've tried clearing the cache and data for the {product_purchased} app, but the issue persists."
    failed = text.str.contains(r"i've tried\b.{0,100}?but the issue persists", case=False)
    reset = text.str.contains("I've performed a factory reset on my {product_purchased}, "
                              "hoping it would resolve the problem, but it didn't help",
                              case=False, regex=False)
    pending = d[STATUS].eq("Pending Customer Response")
    result = {"placeholder": text.str.contains("{product_purchased}", regex=False).sum(),
              "repeated": text[text.duplicated()].nunique(), "multiple_types": multi.gt(1).sum(),
              "attempt": (failed | reset).sum(), "pending_attempt": (pending & (failed | reset)).sum(),
              "cache": text.str.contains(r"\bcache\b", case=False).sum(),
              "same_cache_phrase": text.str.contains(cache, regex=False).sum()}
    # Cada descrição idêntica pertence a uma única dobra. O vocabulário é local à dobra.
    folds = GroupKFold(5, shuffle=True, random_state=42)
    correct, baseline = Counter(), Counter()
    for train, test in folds.split(text, groups=text):
        vec = TfidfVectorizer(min_df=3, sublinear_tf=True)
        x = vec.fit_transform(text.iloc[train])
        z = vec.transform(text.iloc[test])
        for key, col in TARGETS.items():
            labels = d[col].iloc[train]
            truth = d[col].iloc[test].to_numpy()
            model = LinearSVC(random_state=42).fit(x, labels)
            correct[key] += (model.predict(z) == truth).sum()
            baseline[key] += (labels.mode().iat[0] == truth).sum()
    for key in TARGETS:
        result[key] = {"accuracy": correct[key] / len(d), "baseline": baseline[key] / len(d)}
    return result


# Uma palavra rara pode inverter o sentido de uma tentativa. Só termos completos,
# sem liberar identificadores por prefixo ou resgatar trechos do texto original.
OPERATIONAL = frozenset("""
    no not never neither nor without cannot can't didn't don't hasn't haven't hadn't
    doesn't wasn't weren't couldn't won't wouldn't shouldn't unable failed failure
    tried try please advise after the to have was did used still error persists
    cache cookies clear cleared clearing delete deleted deleting remove removed
    browser browsers chrome firefox incognito mode restart restarting restarted rebooted
    upload uploading uploaded attachment attachments attach attached file resume
    pdf docx converted compressed resized unsupported format timeout server
    lost data loss refund cancellation cancel charged twice human agent
    não nao nunca sem nem tentei limpei limpar limpeza de do o a já arquivo anexo
    anexar envio enviar reduzi converti para reiniciei usei janela anônima
""".split())
# Capturar o contato ou identificador inteiro evita revelar pedaços como "cache".
MASK_TOKEN = re.compile(r"\S*[@=/#\\\d]\S*|(?:\w+[.-])+\w+|\w+n't\b|\w+|[.,!?'-]", re.I)


def mask_text(text, known):
    """Filtra palavras e mantém negações intactas, inclusive em contrações."""
    parts = []
    for word in MASK_TOKEN.findall(text.replace("’", "'")):
        key = word.lower()
        safe = key in OPERATIONAL or key in known or word in ".,!?'-"
        if safe or not parts or parts[-1] != "…":
            parts.append(word if safe else "…")
    line = re.sub(r" ([.,!?])| (') ", r"\1\2", " ".join(parts))
    return line.replace("product_purchased", "{product_purchased}")


def masked(texts, known):
    return texts.map(lambda text: mask_text(text, known))


def demos(d, documents, labels, train):
    # Só texto filtrado, identificador do registro e, em TI, categoria de referência.
    def common(series, minimum):
        freq = Counter(w for s in series for w in set(re.findall("[a-z]+", s.lower())))
        return {w for w, count in freq.items() if count >= minimum}

    customers = masked(d[DESC], common(d[DESC], 50) | {"product_purchased"})
    examples = masked(documents, common(train, 80))
    with SAMPLES.open("w", encoding="utf-8") as out:
        for i, text in customers.items():
            row = {"id": int(d.at[i, "Ticket ID"]), "text": text, "label": None}
            print(json.dumps(row, ensure_ascii=False), file=out)
        for i, text in examples.items():
            if TOKEN.search(text):
                row = {"id": i + 1, "text": text, "label": labels[i]}
                print(json.dumps(row, ensure_ascii=False), file=out)
    return examples[examples.str.contains(TOKEN)]


def internal_it(t, d):
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics import f1_score
    from sklearn.model_selection import train_test_split
    from sklearn.svm import LinearSVC
    text, labels = t["Document"], t["Topic_group"]
    prefix = text.str.split().str[:8].str.join(" ")
    a, rest = train_test_split(prefix.unique(), test_size=.4, random_state=42)
    b, c = train_test_split(rest, test_size=.5, random_state=43)
    train, cal, test = (prefix.isin(keys) for keys in (a, b, c))
    vec = TfidfVectorizer(min_df=3, sublinear_tf=True)
    x = vec.fit_transform(text[train])
    model = LinearSVC(random_state=42).fit(x, labels[train])
    np.savez_compressed(MODEL, terms=vec.get_feature_names_out().astype(str), idf=vec.idf_,
                        weights=model.coef_, bias=model.intercept_, classes=model.classes_.astype(str))

    def rank(series):
        scores = model.decision_function(vec.transform(series))
        idx = np.argsort(-scores, axis=1, kind="stable")[:, :2]
        pair = np.take_along_axis(scores, idx, axis=1)
        return model.classes_[idx], pair[:, 0] - pair[:, 1]

    cut = np.median(rank(text[cal])[1])
    options, gap = rank(text[test])
    actual = labels[test].to_numpy()
    first = options[:, 0]
    match = first == actual
    either = (options == actual[:, None]).any(axis=1)
    base = labels[train].value_counts().index[:2]
    high = gap >= cut
    sensitive = ["Access", "Administrative rights"]
    unsafe = high & ~np.isin(first, sensitive) & np.isin(actual, sensitive)
    examples = demos(d, text[test], labels, text[train])
    visible = rank(examples)[0]
    ref = labels[examples.index].to_numpy()
    return {
        "total": len(t), "classes": labels.nunique(), "train": train.sum(), "calibration": cal.sum(),
        "test": test.sum(), "top1": match.mean(), "top2": either.mean(), "missed": (~either).sum(),
        "correct": match.sum(), "f1_macro": f1_score(actual, first, average="macro"),
        "by_class": {label: {"n": (actual == label).sum(), "top1": match[actual == label].mean(),
                             "top2": either[actual == label].mean()} for label in model.classes_},
        "baseline_top1": (actual == base[0]).mean(), "baseline_top2": np.isin(actual, base).mean(),
        "margin": cut, "above": high.sum(), "errors_above": (high & ~match).sum(),
        "unsafe": unsafe.sum(), "transfer": (rank(d[DESC])[1] >= cut).mean(),
        "cache": text.str.contains(r"\bcache\b", case=False).sum(),
        "demo": {"total": len(ref), "top1": (visible[:, 0] == ref).mean(),
                 "top2": (visible == ref[:, None]).any(axis=1).mean()},
    }


def scenarios():
    monthly, eligible, minutes, correction = 30000 / 12, .40, 1, 10
    cost_hour, monthly_cost = 60, 300
    rows = []
    for rate in [.03, .10, .15]:
        saved = minutes - rate * correction
        hours = monthly * eligible * saved / 60
        rows.append({"rework": rate, "hours": round(hours, 2),
                     "break_even_cases": ceil(monthly_cost * 60 / (saved * cost_hour)) if saved > 0 else None,
                     "net_equivalent_brl": round(hours * cost_hour - monthly_cost, 2)})
    return {"cases_month": int(monthly), "eligible": eligible, "minutes": minutes,
            "correction_min": correction, "cost_hour_brl": cost_hour,
            "monthly_cost_brl": monthly_cost, "scenarios": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta_csv", type=Path)
    folder = parser.parse_args().pasta_csv
    d, t = read(folder, "d1"), read(folder, "d2")
    LOCAL.mkdir(exist_ok=True)
    print("D1 | estados, horários, satisfação, permutações e texto", flush=True)
    report = {"d1": operations(d), "roi": scenarios(), "sha256": {k: v[1] for k, v in FILES.items()}}
    report["d1"]["text"] = customer_text(d)
    print("D2 | treino, teste e amostras locais", flush=True)
    report["d2"] = internal_it(t, d)
    data = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False, default=lambda x: x.item())
    (ROOT / "study.json").write_text(data + "\n", encoding="utf-8")
    print("Concluído. Agregados em study.json. Modelo e amostras em local/.")


if __name__ == "__main__":
    main()
