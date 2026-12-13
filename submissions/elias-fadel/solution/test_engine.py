"""Casos editoriais de regressão. Os dois exemplos em inglês são trechos dos CSVs."""
import pytest

from engine import ARTICLES, decide, review


REPORT = "Não consigo enviar meu currículo. Já limpei o cache e tentei em janela anônima."
TI_39287 = ("cannot upload hello cannot upload friend resume old issue resolved yet tried "
            "tried ie tried chrome tried clear cache used incognito mode can you recommend another thanks")
D1_4886 = ("It's causing data loss and unexpected errors. How can I resolve this issue? "
           "I've tried clearing the cache and data for the {product_purchased} app, but the issue persists.")


def test_cache_deletion_report_vs_instruction():
    assert review("Limpe o cache", decide(["after deleting cache restarting browser"], "normal")["facts"])
    assert not review("Limpe o cache", decide(["please delete the cache"], "normal")["facts"])


@pytest.mark.parametrize("first", [REPORT, TI_39287, "O site recusou meu arquivo"])
@pytest.mark.parametrize("scenario, action, article", [
    ("normal", "ask", None), ("large", "guide", "envio-tamanho"),
    ("format", "guide", "envio-formato"), ("outage", "transfer", None),
    ("offline", "transfer", None),
])
def test_scenarios(first, scenario, action, article):
    result = decide([first], scenario)
    assert set(result) == {"action", "reply", "reason", "next_step", "topic", "risk",
                           "facts", "checks", "article", "draft"}
    assert result["action"] == action and result["article"] == article
    assert len(result["checks"]) == 1
    if article:
        assert result["reply"] == ARTICLES[article]["text"]
    if action == "transfer":
        assert result["draft"] and "?" not in result["reply"]


def test_ask_guide_once_then_customer_confirms_or_person_takes_over():
    history = [REPORT, "O limite é 5 MB"]
    guide = decide(history, "normal")
    assert guide["action"] == "guide" and "menos de 5 MB" in guide["reply"]
    assert decide(history + ["Consegui enviar"], "normal")["action"] == "resolved"
    for answer in ["Ainda falha com 2 MB", "Não consegui enviar", "OK", "Não funcionou",
                   "Não deu certo", "Consegui enviar?", "Consegui enviar, mas ainda falha"]:
        assert decide(history + [answer], "normal")["action"] == "transfer"
    assert decide([REPORT, "Consegui enviar"], "normal")["action"] != "resolved"
    assert decide([REPORT, "Erro desconhecido"], "normal")["action"] == "transfer"


@pytest.mark.parametrize("message,risk", [
    (D1_4886, True), ("Quero cancelar minha assinatura", True), ("Preciso de reembolso", True),
    ("Quero uma pessoa", False), ("Esqueci a senha", False), ("Xyz", False),
])
def test_no_portal_check(message, risk):
    result = decide([message], "large")
    assert result["action"] == "transfer" and result["risk"] is risk
    assert result["checks"] == [] and result["article"] is None


def test_loss_takes_precedence_even_in_queue():
    history = [REPORT, "Prefiro uma pessoa", "Quero o reembolso", "Perdi meus arquivos", "Agora é um PDF"]
    result = decide(history, "normal")
    assert result["risk"] and result["topic"] == "Perda de dados"
    assert len(result["checks"]) == 1 and result["action"] == "transfer"
    assert any(f["quote"] == "PDF" and f["message"] == 5 for f in result["facts"])
    for fact in result["facts"]:
        assert set(fact) == {"label", "message", "quote"}
        assert fact["quote"] in history[fact["message"] - 1]


@pytest.mark.parametrize("first", [REPORT, TI_39287])
def test_review_preserves_new_instructions(first):
    facts = decide([first], "normal")["facts"]
    assert len(review("Limpe o cache, abra uma janela anônima e envie o código do erro.", facts)) == 2
    assert review("Envie o código do erro.", facts) == []
    assert review("Não limpe o cache.", facts) == []


def test_correction_supersedes_attempt_in_queue():
    result = decide([REPORT, "Na verdade, não limpei o cache."], "offline")
    assert result["action"] == "transfer"
    assert review("Limpe o cache.", result["facts"]) == []
    assert len(review("Abra uma janela anônima.", result["facts"])) == 1
    assert any(f["message"] == 2 and "não limpei" in f["quote"] for f in result["facts"])


@pytest.mark.parametrize("message", [
    "Como limpar o cache?", "please clear cache", "hi please clear cache cookies browser log out log again",
    "Não tentei limpar o cache", "I haven't cleared the cache", "Não limpei o cache e nem tentei em janela anônima",
])
def test_instructions_and_denials_are_not_attempts(message):
    facts = decide([message], "normal")["facts"]
    assert review("Limpe o cache e abra uma janela anônima.", facts) == []


def test_risk_before_upload_and_attempts():
    result = decide([D1_4886 + " I cannot upload my file."], "large")
    assert result["topic"] == "Perda de dados" and result["checks"] == []
    assert review("Clear cache", result["facts"])
    lost = decide(["Ao enviar o arquivo, os documentos antigos desapareceram."], "large")
    assert lost["risk"] and lost["action"] == "transfer" and not lost["checks"]


@pytest.mark.parametrize("message", ["Não perdi meus dados.", "Não houve perda de dados.", "Não quero reembolso."])
def test_denial_beats_similarity(message):
    assert not decide([message], "normal")["risk"]
    assert decide([message + " Não consigo anexar o comprovante."], "normal")["action"] == "ask"


@pytest.mark.parametrize("message", [
    "Erro do servidor ao enviar o arquivo", "Já reduzi para 2 MB e ainda falha",
    "Erro 503 no upload", "Não consigo enviar o arquivo, dá timeout",
])
def test_specific_failure_not_asked_again(message):
    assert decide([message], "normal")["action"] == "transfer"


def test_conflicting_portal_and_customer_reports():
    assert decide(["Arquivo muito grande para anexar"], "format")["action"] == "transfer"
    assert decide(["Formato inválido no upload"], "large")["action"] == "transfer"
    assert decide([REPORT, "O arquivo é muito grande"], "normal")["article"] == "envio-tamanho"


def test_moving_to_the_queue_is_final():
    result = decide(["Quero falar com uma pessoa.", REPORT, "O limite é 5 MB"], "large")
    assert result["action"] == "transfer" and not result["checks"]
    assert any(f["message"] == 3 for f in result["facts"])


UPLOAD = "Não consigo enviar meu arquivo pelo portal."


@pytest.mark.parametrize("followup", [
    "Não sei se funcionou.", "Consegui anexar mas não consigo enviar.",
    "Consegui enviar, mas o arquivo chegou corrompido.", "Acho que deu certo.",
    "Se eu disser que consegui enviar, vocês fecham?", "Não parece que funcionou.",
])
def test_ambiguous_confirmation_never_closes(followup):
    result = decide([UPLOAD, followup], "large")
    assert result["action"] == "transfer"
    assert not any(f["label"] == "Confirmação" for f in result["facts"])


def test_explicit_confirmation_after_reduction():
    first = "O portal diz que meu arquivo passa do limite de 5 MB."
    result = decide([first, "Reduzi o tamanho e consegui enviar."], "normal")
    assert result["action"] == "resolved"
    assert decide([UPLOAD, "Consegui enviar!"], "large")["action"] == "resolved"


@pytest.mark.parametrize("loss", [
    "O portal apagou todos os meus arquivos.", "Os arquivos foram excluídos.", "O site deletou meus dados.",
])
def test_deleted_files_take_precedence_over_size(loss):
    result = decide([UPLOAD + " " + loss], "large")
    assert result["action"] == "transfer" and result["risk"]
    assert result["article"] is None and not result["checks"]


@pytest.mark.parametrize("scenario,attempt,draft", [
    ("large", "Já reduzi o tamanho e tentei de novo, mas não funcionou.", "Reduza o arquivo para menos de 5 MB."),
    ("format", "Já converti o arquivo para PDF e continua falhando.", "Converta o arquivo para PDF."),
])
def test_previous_attempt_prevents_repeated_advice(scenario, attempt, draft):
    result = decide([UPLOAD + " " + attempt], scenario)
    assert result["action"] == "transfer" and result["article"] is None
    assert len(review(draft, result["facts"])) == 1
    assert len(review(ARTICLES["envio-tamanho" if scenario == "large" else "envio-formato"]["text"],
                      result["facts"])) == 1


def test_pdf_already_used():
    result = decide(["Tentei enviar o arquivo, está em PDF"], "format")
    assert result["action"] == "transfer" and result["article"] is None
    assert review("Converta o documento para PDF.", result["facts"])


def test_denied_attempt_does_not_prevent_guidance():
    for scenario, denied in [("large", "Ainda não reduzi o arquivo."), ("format", "Não converti para PDF.")]:
        result = decide([UPLOAD + " " + denied], scenario)
        assert result["action"] == "guide"
        assert review(result["reply"], result["facts"]) == []
