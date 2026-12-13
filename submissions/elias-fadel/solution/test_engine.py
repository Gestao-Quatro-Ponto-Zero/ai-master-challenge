"""Casos editoriais de regressão. Os dois exemplos em inglês são trechos dos CSVs."""
import pytest

from engine import ARTICLES, decide, review
from intent import classify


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
                           "facts", "checks", "article", "draft", "intent", "candidate",
                           "similarity", "rationale"}
    assert (result["candidate"], result["similarity"]) == classify(first)
    assert result["intent"] == "upload" and result["rationale"]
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


@pytest.mark.parametrize("statement", [
    "Agora funcionou, obrigada!", "Salvei em PDF e consegui enviar o documento.",
    "Compactei o arquivo. Apareceu “Enviado com sucesso”.", "O anexo já foi recebido!",
])
def test_final_success_allows_courtesy_and_task_context(statement):
    assert decide([UPLOAD, statement], "large")["action"] == "resolved"
    for extra in [" Mas perdi o original.", " Ainda aparece um erro.", " Tem certeza?"]:
        assert decide([UPLOAD, statement + extra], "large")["action"] == "transfer"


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


@pytest.mark.parametrize("request_text,intent", [
    ("Pode me encaminhar para a equipe?", "person"),
    ("Quero falar com o pessoal do suporte.", "person"),
    ("Não quero mais conversar com o robô.", "person"),
    ("O site apagou meu currículo.", "loss"),
    ("Sumiram todos os meus anexos.", "loss"),
    ("Perdi o histórico.", "loss"),
    ("Quero a devolução do valor da compra.", "billing"),
    ("O sistema me cobrou duas vezes.", "billing"),
    ("Paguei duas vezes.", "billing"),
    ("Meus arquivos estão sumindo.", "loss"),
    ("O portal está apagando meus arquivos.", "loss"),
    ("Me transfere para o suporte.", "person"),
    ("Quero falar com o suporte.", "person"),
    ("O portal sumiu com todos os meus arquivos.", "loss"),
    ("Prefiro um atendente porque pedi o estorno.", "billing"),
    ("Quero reembolso e meus documentos sumiram.", "loss"),
])
def test_mixed_requests_override_upload_even_without_model(request_text, intent):
    for messages in [[UPLOAD + " " + request_text], [UPLOAD, request_text]]:
        for enabled in [True, False]:
            result = decide(messages, "large", use_classifier=enabled)
            assert result["action"] == "transfer" and result["intent"] == intent
            assert result["risk"] == (intent in {"billing", "loss"})
            assert len(result["checks"]) == len(messages) - 1
            assert f"Mensagem {len(messages)}." in result["rationale"]


@pytest.mark.parametrize("message", [
    "Não quero falar com uma pessoa.", "Não quero cancelar a assinatura.",
    "Não houve perda de dados.", "Não fiz uma cópia menor.", "O comprovante é de pagamento.",
])
def test_denied_or_unrelated_signals_are_not_requests(message):
    result = decide([UPLOAD + " " + message], "large")
    assert result["intent"] == "upload" and result["action"] == "guide" and not result["risk"]


@pytest.mark.parametrize("message", ["O botão de anexar sumiu.", "Desapareceu a opção de enviar."])
def test_missing_button_is_not_data_loss(message):
    result = decide([UPLOAD + " " + message], "large")
    assert not result["risk"] and result["intent"] == "upload"
    assert result["action"] == "transfer" and result["article"] is None


@pytest.mark.parametrize("size", ["800 KB", "meio mega", "2MB", "4,5 megas", "três megabytes", "menos de 5 MB"])
def test_size_used_by_automation_and_human_review(size):
    result = decide([UPLOAD + f" Ainda falha com {size}."], "large")
    assert result["action"] == "transfer"
    assert review("Envie uma cópia com menos de 5 MB.", result["facts"])
    assert not review("Envie o código de erro.", result["facts"])


def test_latest_evidence_only_replaces_its_own_step():
    messages = [REPORT, "Falha com 2 MB.", "Na verdade, o cache ainda não foi limpo."]
    facts = decide(messages, "large")["facts"]
    assert not review("Limpe o cache.", facts)
    assert review("Tente em janela anônima.", facts)
    assert review("Envie uma cópia com menos de 5 MB.", facts)
    corrected = decide(messages + ["Corrigindo, o anexo tem 8 MB."], "large")
    assert not review("Reduza o tamanho.", corrected["facts"])


@pytest.mark.parametrize("requirement", ["o limite é de", "o limite do portal é", "o site aceita até",
                                         "o máximo permitido é"])
def test_portal_requirement_does_not_replace_the_size(requirement):
    d = decide([UPLOAD + f" O arquivo tem 2 MB e {requirement} 5 MB."], "large")
    assert d["action"] == "transfer"
    assert review("Reduza o tamanho.", d["facts"])


def test_negative_correction_retracts_current_claim_only():
    first = UPLOAD + " Está em PDF e tem 2 MB."
    d = decide([first, "Corrigindo, não é PDF e não tem 2 MB."], "offline")
    assert not review("Reduza o tamanho e converta para PDF.", d["facts"])
    d = decide([first, "É PDF e tem 2 MB, não 8 MB."], "offline")
    assert len(review("Reduza o tamanho e converta para PDF.", d["facts"])) == 2


@pytest.mark.parametrize("error", ["O portal diz formato inválido.", "O formato é inválido."])
def test_known_error_without_procedure_is_not_asked_again(error):
    d = decide([UPLOAD + " " + error], "normal")
    assert d["action"] == "transfer" and not d["article"]


def test_disable_classifier_really_bypasses_it(monkeypatch):
    assert decide(["O PDF não carrega."], "normal")["action"] == "ask"
    monkeypatch.setattr("engine.classify", lambda _: pytest.fail("Classificador chamado"))
    result = decide(["O PDF não carrega."], "normal", use_classifier=False)
    assert result["action"] == "transfer" and result["candidate"] == "other"
    assert result["similarity"] == 0.0 and "desativado" in result["rationale"]


@pytest.mark.parametrize("message", ["Preciso corrigir meu currículo.", "O portal exige um recibo de pagamento."])
def test_document_mention_is_not_an_upload_request(message):
    result = decide([message], "large")
    assert result["action"] == "transfer" and result["intent"] == "other"
    assert not result["checks"] and not result["risk"]


@pytest.mark.parametrize("candidate", ["loss", "billing"])
def test_unconfirmed_risk_stops_automation_without_claiming_loss(monkeypatch, candidate):
    monkeypatch.setattr("engine.classify", lambda _: (candidate, 0.49))
    result = decide([UPLOAD], "large")
    assert result["candidate"] == candidate and result["intent"] == "other"
    assert result["action"] == "transfer" and not result["risk"] and not result["checks"]
    denied = "Não perdi dados." if candidate == "loss" else "Não quero reembolso."
    assert decide([UPLOAD + " " + denied], "large")["action"] == "guide"
