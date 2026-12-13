"""Política local para um portal fictício. Reproduz as decisões a partir das falas do cliente."""
import json
import re
import unicodedata
from pathlib import Path

from intent import classify


ARTICLES = json.loads(Path(__file__).with_name("knowledge.json").read_text(encoding="utf-8"))
CHECKS = {
    "normal": "Portal simulado · sem telemetria do envio.",
    "large": "Portal simulado · último envio recusado por tamanho (8 MB).",
    "format": "Portal simulado · último envio recusado por formato (DOCX).",
    "outage": "Portal simulado · incidente ativo no envio de arquivos.",
    "offline": "Portal simulado · consulta indisponível.",
}


def _plain(text):
    # Um caractere de saída por caractere original preserva os índices das citações.
    return "".join(unicodedata.normalize("NFD", c.lower())[0] for c in text)


LOSS = r"\b(?:perd[ia] (?:todos? |meus? |os |de )*(?:dados|arquivos?|documentos?)|(?:dados|arquivos?) (?:sumiram|perdidos|apagados)|data loss|lost (?:all |my |the )*(?:data|files?)|deleted important data)\b"
BILLING = r"\b(?:reembols\w*|estorno|cobranca|cancel(?:ar|amento|lation)?|refund\w*|charged twice)\b"
PERSON = r"\b(?:humano|pessoa|atendente|operador|alguem do suporte|human|agent|real person)\b"
UPLOAD = r"\b(?:upload\w*|anex(?:ar|o|os|ando)|attachment|curriculo|envio de arquivo|enviar (?:o |um |meu )?arquivo)\b"
SIZE = r"\b(\d{1,3}(?:[.,]\d+)?)\s*mb\b"
LIMIT = r"\b(?:limite|limit|maximo|maximum|excede|exceeds?)\b.{0,22}?\b5\s*mb\b"
SUCCESS = r"\b(?:consegui (?:enviar|anexar)|deu certo|funcionou|resolvido|enviei com sucesso|upload(?:ed)? successfully|it worked)\b"
NEG = r"\b(?:nao|nem|nunca|not|never|didn't|haven't|hasn't)\b(?: \w+){0,2} $"
ATTEMPTS = {
    "Limpeza de cache": r"(?:limpei|limpar|limpeza d[eo]|clear(?:ed|ing)?) (?:(?:o|the|browser) )?cache",
    "Janela anônima": r"(?:(?:abri|usei|testei|used|tried|tentei)(?: em)? )?(?:janela anonima|aba anonima|modo anonimo|incognito(?: mode)?)",
    "Outro navegador": r"(?:testei|usei|tentei|tried|used) (?:outro navegador|different browsers|chrome|ie|firefox|edge)",
    "Reinicialização": r"(?:reiniciei|restarted|rebooted|tried restarting)\b",
}
COMMANDS = {
    "Limpeza de cache": r"\b(?:limpe|limpar|apague|clear|clearing) (?:o |the |browser )?cache\b",
    "Janela anônima": r"\b(?:abra|teste|use|tente|try|open)\b.{0,25}(?:anonim[ao]|incognito)",
    "Outro navegador": r"\b(?:abra|teste|use|tente|try|open)\b.{0,25}(?:outro navegador|another browser|chrome|firefox|edge)",
    "Reinicialização": r"\b(?:reinicie|reiniciar|restart|reboot)\b",
}


def _negative(text, match):
    return re.search(NEG, text[:match.start()])


def review(text: str, facts: list[dict]) -> list[str]:
    """Sinaliza possíveis repetições. O atendente decide se há motivo para repetir."""
    done = {f["label"] for f in facts}
    plain = _plain(text)
    return [f"{label} já consta no relato. Confira se vale repetir."
            for label, pattern in COMMANDS.items() if label in done
            and any(not _negative(plain, m) for m in re.finditer(pattern, plain))]


def _read(raw, number, facts):
    text = _plain(raw)

    def note(key, label, match):
        facts[key] = dict(label=label, quote=raw[match.start():match.end()], message=number)

    for key, pattern in ATTEMPTS.items():
        for m in re.finditer(pattern, text):
            neg = _negative(text, m)
            if neg:
                note(key, f"{key} · não confirmada", m)
                facts[key]["quote"] = raw[neg.start():m.end()]
            else:
                note(key, key, m)
    for key, pattern in [("Limite informado", LIMIT), ("Tamanho informado", SIZE),
                         ("Formato informado", r"\b(?:docx|pdf)\b"), ("Confirmação", SUCCESS)]:
        for m in re.finditer(pattern, text):
            if key == "Tamanho informado" and re.search(LIMIT, text[:m.end()]):
                continue
            if not _negative(text, m):
                note(key, key, m)
    for code, label, pattern in [("loss", "Perda de dados", LOSS), ("billing", "Cobrança ou cancelamento", BILLING),
                                 ("person", "Solicitação de atendimento humano", PERSON), ("upload", "Envio de arquivo", UPLOAD)]:
        for m in re.finditer(pattern, text):
            if code == "upload" or not _negative(text, m):
                note(code, label, m)
                return code
    return classify(raw)[0]


def decide(messages: list[str], scenario: str) -> dict:
    """Reavalia o histórico na ordem. Uma transferência é definitiva para a automação."""
    facts, checks = {}, []
    article = None
    topic, risk = "Outros assuntos", False
    action, reply, reason, next_step, draft = "", "", "", "", ""

    def handoff(why, step, suggestion):
        nonlocal action, reply, reason, next_step, draft
        action, reason, next_step, draft = "transfer", why, step, suggestion
        reply = "Vou passar seu relato e o que já tentou para uma pessoa da equipe."

    if not messages:
        handoff("Sem relato.", "Receber o relato.", "Como posso ajudar?")
    for i, raw in enumerate(messages, 1):
        code = _read(raw, i, facts)
        text = _plain(raw)
        if code == "loss":
            topic, risk = "Perda de dados", True
            handoff("Possível perda de dados.", "Priorizar preservação e recuperação. Evitar ações destrutivas.",
                    "Vi seu relato de perda de dados. Vou verificar opções de recuperação antes de qualquer alteração.")
            reply = "Vou priorizar seu caso com uma pessoa da equipe. Até lá, evite apagar dados ou reinstalar o aplicativo."
        elif risk:
            continue
        elif code == "billing":
            topic, risk = "Cobrança ou cancelamento", True
            handoff("Decisão financeira exige revisão.", "Conferir o pedido e a política aplicável.",
                    "Vou conferir seu pedido antes de confirmar qualquer alteração.")
        elif action in ("transfer", "resolved"):
            continue
        elif code == "person":
            handoff("Atendimento humano solicitado.", "Assumir a conversa.", "Já li o seu relato e vou seguir com você.")
        elif i == 1 and code != "upload":
            handoff("Tema fora do fluxo de envio.", "Analisar o pedido.", "Vou verificar como ajudar com seu pedido.")
        else:
            topic = "Envio de arquivo"
            if not checks:
                checks.append(CHECKS.get(scenario, CHECKS["offline"]))
            if action == "guide" and facts.get("Confirmação", {}).get("message") == i:
                action, reply = "resolved", "Obrigado por confirmar que conseguiu enviar."
                reason, next_step, draft = "Confirmação após orientação.", "", ""
                continue
            if action == "guide":
                handoff("Orientação já oferecida, sem confirmação de sucesso.", "Investigar o último envio sem repetir a orientação.",
                        "Vi que o envio ainda precisa de atenção. Vou verificar a tentativa mais recente.")
                continue
            if scenario == "outage":
                handoff("Incidente de envio ativo.", "Vincular o relato ao incidente e acompanhar a recuperação.",
                        "Vou acompanhar o incidente do portal e atualizar você por aqui.")
                reply = "O portal está com uma falha nos envios. Uma pessoa da equipe vai acompanhar seu caso."
                continue
            if scenario not in {"normal", "large", "format"}:
                handoff("Consulta indisponível.", "Verificar o estado do portal.", "Vou conferir o estado do portal e seu envio.")
                continue
            size = re.search(SIZE, text)
            small = size and float(size[1].replace(",", ".")) < 5
            if not small and (scenario == "large" or "Limite informado" in facts):
                article = "envio-tamanho"
            elif scenario == "format" and not re.search(r"\bpdf\b", text):
                article = "envio-formato"
            if article:
                action, reply = "guide", ARTICLES[article]["text"]
                reason = "Limite informado pelo cliente." if scenario == "normal" else checks[0]
                next_step, draft = "Aguardar confirmação do envio.", ""
            elif action == "ask" or small or scenario == "format":
                handoff("Sem orientação aplicável com segurança.", "Inspecionar a falha do envio e as tentativas relatadas.",
                        "Vou verificar a falha do portal com as informações que você já passou.")
            else:
                action, reply = "ask", "Que mensagem de erro aparece quando você tenta enviar o arquivo?"
                reason, next_step, draft = "Sem diagnóstico do portal.", "Aguardar a mensagem de erro.", ""
    return dict(action=action, reply=reply, reason=reason, next_step=next_step, topic=topic,
                risk=risk, facts=list(facts.values()), checks=checks, article=article, draft=draft)
