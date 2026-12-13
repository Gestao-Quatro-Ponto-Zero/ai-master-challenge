"""Recuperação local por similaridade com exemplos editoriais, sem chamadas externas."""
from functools import lru_cache
import re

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


def reconcile(candidate, signals, denied, text):
    """A semelhança da abertura é uma pista. O pedido e os riscos explícitos têm precedência."""
    for code, reason in [
        ("loss", "O relato de perda de dados exige revisão prioritária."),
        ("billing", "O pedido financeiro exige revisão humana."),
        ("person", "O cliente pediu atendimento humano."),
    ]:
        if code in signals:
            return code, reason
    if candidate in denied:
        return ("upload" if "upload" in signals else "other"), "O cliente negou a hipótese do modelo."
    if candidate == "person":
        return "person", "A semelhança sugere um pedido de atendimento humano."
    if candidate in {"loss", "billing"}:
        return "other", "Possível risco sem confirmação no texto. Solicitar revisão humana."
    if "upload" in signals:
        return "upload", "Há evidência de envio e nenhum pedido prioritário confirmado."
    if candidate == "upload":
        if re.search(r"\b(?:envi|anex|subir|mandar|carreg|recus|aceit|rejeit|upload|attach|submit)", text):
            return "upload", "A semelhança com casos de envio tem apoio no texto."
        return "other", "A semelhança com casos de envio não basta para confirmar o pedido."
    return "other", "Não há evidência suficiente para orientar o envio."
