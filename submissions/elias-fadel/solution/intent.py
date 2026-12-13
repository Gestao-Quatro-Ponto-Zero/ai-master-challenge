"""Recuperação local por similaridade com exemplos editoriais, sem chamadas externas."""
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer

# Frases curtas criadas para o domínio da demonstração. Sem rótulos de TI.
EXAMPLES = {
    "upload": [
        "não consigo anexar meu currículo", "erro no envio de um anexo",
        "não consigo enviar o arquivo pelo portal", "falha no upload de um documento",
        "o pdf não carrega", "problemas para subir meu CV", "meu anexo não vai",
        "meu currículo não está sendo aceito", "o site recusou meu arquivo",
        "não consigo mandar um documento", "cannot upload resume", "file attachment failed",
    ],
    "loss": [
        "os dados do aplicativo sumiram", "meus arquivos desapareceram",
        "perdi tudo no app", "perda de dados", "sumiu o meu histórico",
        "data loss and unexpected errors", "all my data is gone",
    ],
    "billing": [
        "preciso cancelar a assinatura", "reembolso da compra", "quero o dinheiro de volta",
        "cancelar renovação", "estorno da cobrança", "fui cobrado duas vezes",
        "request a refund", "cancel my subscription",
    ],
    "person": [
        "prefiro falar com uma pessoa", "chame um atendente", "quero suporte humano",
        "pode me transferir para alguém", "falar com o pessoal do suporte",
        "talk to someone", "human agent",
    ],
    "other": [
        "não consigo entrar na minha conta", "não consigo acessar o curso", "qual é o prazo",
        "estou com problema no aplicativo", "meu computador não liga", "esqueci a senha",
        "não consigo pagar", "não consigo baixar meu certificado", "não consigo enviar mensagem",
    ],
}


@lru_cache(maxsize=1)
def _index():
    pairs = [(key, sample) for key, rows in EXAMPLES.items() for sample in rows]
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                 strip_accents="unicode", sublinear_tf=True)
    vectors = vectorizer.fit_transform(sample for _, sample in pairs)
    return vectorizer, vectors, [key for key, _ in pairs]


def classify(text: str) -> tuple[str, float]:
    vectorizer, vectors, labels = _index()
    scores = (vectors @ vectorizer.transform([text]).T).toarray().ravel()
    i = int(scores.argmax())
    similarity = round(float(scores[i]), 4)
    return (labels[i] if similarity >= 0.32 else "other", similarity)
