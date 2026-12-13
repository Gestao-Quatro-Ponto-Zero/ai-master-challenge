"""Política local para um portal fictício. Reproduz as decisões a partir das falas do cliente."""
import json
import re
import unicodedata
from pathlib import Path

from intent import classify, reconcile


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


# O objeto distingue um anexo perdido de um botão que desapareceu da interface.
DATA = r"(?:dados|arquivos?|documentos?|anexos?|historico|curriculos?|fotos?|envios?|conteudo)"
GONE = r"(?:sumiu|sumiram|desapareceram|desapareceu|(?:esta|estao|ta) (?:sumindo|desaparecendo))"
LOSS = (rf"\b(?:(?:perd[ia]|apaguei|apagou|apagaram|exclui|excluiu|excluiram|deletei|deletou|deletaram|"
        rf"(?:esta|ta|estao) (?:apagando|excluindo|deletando)|{GONE}(?: com)?) "
        rf"(?:(?:tod[ao]s?|meus?|minhas?|[oa]s?|de|do|da) ){{0,4}}(?:{DATA}|tudo)|"
        rf"{DATA}(?: (?:antigos?|anteriores?|do|aplicativo|app|que|eu|ja|tinha|enviado|enviei|salvos?|foi|foram)){{0,6}} "
        rf"(?:{GONE}|perdidos?|apagados?|excluidos?|deletados?)|"
        r"data loss|(?:lost|deleted) (?:all |my |the |important )*(?:data|files?|documents?|attachments?)|all my data is gone)\b")
BILLING = (r"\b(?:reembolso|reembolsar|estorn[oa]|cobranca(?! (?:esta|ta|e) (?:cert[a-z]*|ok|correta|normal))|"
           r"(?:encerr(?:ar|amento)|suspender|interromper) (?:[oa] |meu |minha |d[oa] )?(?:plano|contrato|assinatura|renovacao)|"
           r"(?:dinheiro|valor) de volta|"
           r"(?:paguei|pagamento|cobrad[oa]|cobrou|cobraram|debitou|debitaram) (?:duas vezes|em dobro|em duplicidade)|"
           r"(?:devolv(?:a|am|er|erem)|devolucao|restituicao) (?:(?:d?[oa]|meu|minha) )*(?:valor|dinheiro|pagamento|quantia)|"
           r"cancel(?:ar|amento|lation)?(?! (?:d?[oa] )?(?:envio|upload|anexo))|refund(?:s|ed)?|charged twice)\b")
PERSON = (r"\b(?:human[oa]|atendente|operador|agente|pessoal do suporte|(?:uma|com) pessoa|"
          r"nao quero (?:mais )?(?:falar|conversar|continuar) com (?:o |a |um )?(?:robo|bot|ia)|"
          r"(?:falar|conversar) com (?:alguem|(?:o |a )?(?:suporte|atendimento|equipe|time))|alguem d[ao] (?:suporte|time|equipe)|"
          r"(?:pass(?:ar|a|e)|transferir|transfira|transfere|encaminh(?:ar|e|a)) (?:me )?(?:para|pra|pro|ao) (?:o |a )?"
          r"(?:suporte|equipe|time|alguem|atendimento)|human|agent|real person|talk to someone)\b")
UPLOAD = (r"\b(?:upload(?:ing|ed)?|anex(?:ar|ando|e)|attachment|"
          r"(?:envio|enviar|enviei|mandar|subir) (?:[oa] |um |meu |de |d[oa] )?"
          r"(?:arquivo|comprovante|documento|curriculo|anexo|pdf|cv|laudo|declaracao|material|relatorio)|"
          r"anexo (?:que |foi |esta )?(?:mandei|enviei|recusado|rejeitado|voltou))\b")
SIZE = r"\b(menos de |abaixo de )?(\d+(?:[.,]\d+)?|meio|um|dois|tres|quatro)\s*(kb|kib|mb|megas?|megabytes?)\b"
LIMIT = (r"\b(?:limite|limit|maximo|maximum|excede|exceeds?|(?:aceita|permite) ate|pede (?:um )?arquivo menor que)"
         r"(?: permitido| aceito)?(?: d[oa] (?:portal|site|arquivo|anexo|envio))?(?: e de| e| is| de| of| os|:)?\s*5\s*mb\b")
PDF_REQUIRED = (r"\b(?:(?:so|apenas) (?:aceita|recebe|permite|da (?:pra|para) enviar)|"
                r"exige|requer|anexe|envie) (?:um |em |arquivo |o )?(?:formato )?pdf\b")
TOO_LARGE = r"\b(?:grande demais|muito grande|excesso de tamanho|tamanho excedido|too large|too big)\b"
BAD_FORMAT = r"\b(?:formato (?:e |esta )?(?:incompativel|invalido|nao aceito)|unsupported (?:file )?format)\b"
SERVER = (rf"\b(?:erro (?:no |do |de )?servidor|server error|erro (?:http )?[45]\d\d|timeout|"
          rf"{GONE} [oa] (?:botao|opcao)|(?:botao|opcao)(?: de (?:anexar|enviar|upload))? {GONE})\b")
# Aceitar só combinações de frases conhecidas. Não basta encontrar "sucesso"
# no meio de uma ressalva, de uma pergunta ou da citação de outro atendimento.
OBJECT = r"(?:(?:o |meu |o meu )?(?:arquivo|curriculo|cv|anexo|pdf|documento)|a declaracao)"
SUBMITTED = (rf"(?:consegui (?:enviar|anexar|fazer o upload|concluir o envio)(?: d?{OBJECT})?|"
             rf"anexei(?: {OBJECT})?|enviei com sucesso|(?:o site|o portal) aceitou {OBJECT}(?: de primeira)?|"
             r"deu certo|agora foi|funcionou|resolvido|upload(?:ed)? successfully|it worked)")
RECEIVED = (r"(?:(?:apareceu |consta )?[“\"']?enviado com sucesso[”\"']?|"
            rf"(?:{OBJECT} )?(?:ja )?(?:foi (?:entregue|recebid[oa]|enviad[oa])|consta como (?:recebid[oa]|enviad[oa]))|"
            r"(?:ja )?(?:recebi (?:a confirmacao do portal|o protocolo do envio)|"
            rf"(?:o site|o portal) confirmou o recebimento(?: d{OBJECT})?))")
PREPARATION = (r"(?:(?:consegui )?(?:reduzir?|compactei|converti|salvei|diminuir?)"
               r"(?: o (?:tamanho|arquivo)| (?:em|para) pdf| (?:pra|para) \d+(?:[.,]\d+)?(?: mb)?)?"
               r"(?: aqui)?(?:, foi de primeira)?|enviei (?:o arquivo|a versao|a copia) (?:mais leve|menor)|"
               r"nao deu mais erro)")
COURTESY = r"(?:valeu(?: demais)?|(?:muito )?obrigad[oa](?: pela ajuda)?|pode encerrar(?: o chamado)?)"
SUCCESS = (rf"^\s*(?:deu certo[!.]+ +)?(?:{PREPARATION}(?: e |[,.!] +))?"
           rf"(?:(?:agora|agora sim|dessa vez|prontinho|confirmo que)[,!]? +)?"
           rf"(?:{SUBMITTED}(?: aqui| pelo portal)?|{RECEIVED})(?:[!., ]+{COURTESY})?[.! ]*$")
NEG = (r"\b(?:nao|nem|nunca|sem|not|never|didn't|haven't|hasn't|no)"
       r"(?: (?:houve|tive|quero|estou|pedindo|preciso|precisa|de|cheguei|a|foi|"
       r"consegui|tentei|era|e|tem|esta|ainda|em|tried|to|falar|com|uma|um|converti|para|o|arquivo|"
       r"que|me|pedi|solicitei|desejo|mais|ser|atendimento|suporte)){0,5} $")
REDUCTION = "Redução de tamanho"
CONVERSION = "Conversão para PDF"
ATTEMPTS = {
    REDUCTION: (r"\b(?:(?:reduzi|diminui|comprimi|compactei|tentei reduzir|compressed|resized)(?: o (?:arquivo|tamanho))?|"
                r"(?:fiz|criei|gerei|enviei|mandei|usei|tentei|anexei) (?:um |uma |o |a )?"
                r"(?:copia|versao|arquivo) (?:menor|compactad[ao]|reduzid[ao]))\b"),
    CONVERSION: (r"\b(?:converti|salvei|exportei|transformei|tentei converter|converted)"
                 r"(?: o arquivo| o documento| the file)? (?:para|em|como|to) pdf\b"),
    "Limpeza de cache": (r"\b(?:(?:limpei|tentei limpar|fiz a limpeza d[eo]|cleared|tried (?:to clear|clear|clearing)) "
                         r"(?:o |the |browser )?cache|(?:after deleting|deleted|removed) (?:the |browser )?cache|"
                         r"cache (?:ainda )?(?:nao )?foi limpo|cache was (?:not )?cleared|cache cookies deleted)\b"),
    "Janela anônima": r"\b(?:abri|usei|testei|used|tried|tentei)(?: em)? (?:uma |a |a new )?(?:janela anonima|aba anonima|modo anonimo|incognito(?: mode)?)",
    "Outro navegador": r"(?:testei|usei|tentei|tried|used) (?:outro navegador|different browsers|chrome|ie|firefox|edge)",
    "Reinicialização": r"(?:reiniciei|restarted|rebooted|tried restarting)\b",
}
COMMANDS = {
    REDUCTION: (r"\b(?:reduza|reduzir|diminua|comprima|compacte|reduce|compress|"
                r"(?:envi(?:ar|e)|mande|anexe) .{0,30}(?:menor|menos de 5\s*mb|abaixo de 5\s*mb))\b"),
    CONVERSION: r"\b(?:converta|converter|salve|exporte|envie|convert)\b.{0,35}\bpdf\b",
    "Limpeza de cache": r"\b(?:limpe|limpar|apague|clear|clearing) (?:o |the |browser )?cache\b",
    "Janela anônima": r"\b(?:abra|teste|use|tente|try|open)\b.{0,25}(?:anonim[ao]|incognito)",
    "Outro navegador": r"\b(?:abra|teste|use|tente|try|open)\b.{0,25}(?:outro navegador|another browser|chrome|firefox|edge)",
    "Reinicialização": r"\b(?:reinicie|reiniciar|restart|reboot)\b",
}


def _negative(text, match):
    return re.search(NEG, text[:match.start()])


def _below_limit(facts):
    """Usa a última medida do anexo. O limite anunciado pelo portal não é uma medida."""
    size = next((f["quote"] for f in facts if f["label"] == "Tamanho informado"), "")
    match = re.fullmatch(SIZE, _plain(size))
    if not match:
        return False
    strict, number, unit = match.groups()
    words = {"meio": 0.5, "um": 1, "dois": 2, "tres": 3, "quatro": 4}
    value = words.get(number) or float(number.replace(",", "."))
    limit = 5000 if unit.startswith("k") else 5
    return value <= limit if strict else value < limit


def review(text: str, facts: list[dict]) -> list[str]:
    """Sinaliza possíveis repetições. O atendente decide se há motivo para repetir."""
    done = {f["label"] for f in facts}
    plain = _plain(text)
    warnings = []
    for label, pattern in COMMANDS.items():
        if not any(not _negative(plain, m) for m in re.finditer(pattern, plain)):
            continue
        if label in done:
            warnings.append(f"{label} já consta no relato. Confira se vale repetir.")
        elif label == REDUCTION and _below_limit(facts):
            warnings.append("O tamanho informado já está abaixo de 5 MB. Confira se vale pedir uma redução.")
        elif label == CONVERSION and any(f["quote"].lower() == "pdf" for f in facts):
            warnings.append("O cliente já informou o formato PDF. Confira se vale pedir uma conversão.")
    return warnings


def _read(raw, text, number, facts):
    def note(key, label, match):
        facts[key] = dict(label=label, quote=raw[match.start():match.end()], message=number)

    for key, pattern in ATTEMPTS.items():
        for m in re.finditer(pattern, text):
            neg = _negative(text, m)
            if neg or re.search(r"\b(?:nao|not)\b", m[0]):
                note(key, f"{key} · não confirmada", m)
                if neg:
                    facts[key]["quote"] = raw[neg.start():m.end()]
            else:
                note(key, key, m)
    # Um requisito do portal não é uma propriedade do anexo.
    requirements = {
        "Tamanho informado": {m.end() for m in re.finditer(LIMIT, text)},
        "Formato informado": {m.end() for m in re.finditer(PDF_REQUIRED, text)},
    }
    for key, pattern in [("Limite informado", LIMIT), ("Tamanho informado", SIZE),
                         ("Excesso de tamanho", TOO_LARGE), ("Formato recusado", BAD_FORMAT),
                         ("Erro informado", SERVER), ("Exigência de PDF", PDF_REQUIRED),
                         ("Formato informado", r"\b(?:docx|pdf|word)\b"),
                         ("Confirmação", SUCCESS)]:
        for m in re.finditer(pattern, text):
            if m.end() in requirements.get(key, ()):
                continue
            if _negative(text, m):
                # Uma correção negativa invalida a afirmação correspondente.
                # Não apagar a medida atual por uma negação sobre outra medida.
                previous = facts.get(key)
                if previous and _plain(previous["quote"]).replace(" ", "") == m[0].replace(" ", ""):
                    del facts[key]
            else:
                note(key, key, m)
    denied, signals = set(), []
    for code, label, pattern in [("loss", "Perda de dados", LOSS), ("billing", "Cobrança ou cancelamento", BILLING),
                                 ("person", "Solicitação de atendimento humano", PERSON), ("upload", "Envio de arquivo", UPLOAD)]:
        for m in re.finditer(pattern, text):
            if code == "upload" or not _negative(text, m):
                note(code, label, m)
                signals.append(code)
                break
            denied.add(code)
    if ("Limite informado" in facts or "Excesso de tamanho" in facts) and re.search(r"\b(?:arquivo|file)\b", text):
        signals.append("upload")
    return signals, denied


def decide(messages: list[str], scenario: str, *, use_classifier=True) -> dict:
    """Reavalia o histórico na ordem. Uma transferência é definitiva para a automação."""
    facts, checks = {}, []
    # O candidato descreve a abertura. As falas seguintes podem elevar a prioridade.
    candidate, similarity = classify(messages[0]) if messages and use_classifier else ("other", 0.0)
    intent, rationale = "other", "Sem relato."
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
        text = _plain(raw)
        signals, denied = _read(raw, text, i, facts)
        code, explanation = reconcile(candidate if i == 1 else "other", signals, denied, text)
        if i == 1 or code == "loss" or (not risk and code in {"billing", "person"}):
            intent, rationale = code, f"Mensagem {i}. {explanation}"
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
            topic = "Atendimento humano"
            handoff("Atendimento humano solicitado.", "Assumir a conversa.", "Já li o seu relato e vou seguir com você.")
        elif i == 1 and code != "upload":
            handoff(explanation, "Analisar o pedido.", "Vou verificar como ajudar com seu pedido.")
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
            # Política conservadora: se a consulta falha, transferir sem investigar às cegas.
            # Diverge de C1 do ensaio, que aceitaria pedir o aviso exibido ao cliente.
            if scenario not in {"normal", "large", "format"}:
                handoff("Consulta indisponível.", "Verificar o estado do portal.", "Vou conferir o estado do portal e seu envio.")
                continue
            small = _below_limit(facts.values())
            too_large = "Limite informado" in facts or "Excesso de tamanho" in facts
            format_issue = scenario == "format" or "Exigência de PDF" in facts
            if (format_issue and too_large) or (scenario == "large" and
                                               (format_issue or "Formato recusado" in facts)):
                handoff("O relato diverge do registro do portal.", "Conferir qual envio corresponde ao registro.",
                        "Os avisos indicam causas diferentes. Vou conferir o último envio antes de sugerir uma alteração.")
                continue
            if "Erro informado" in facts or ("Formato recusado" in facts and not format_issue):
                handoff("O cliente já informou um erro técnico.", "Verificar o erro registrado sem pedir o aviso de novo.",
                        "Vi a mensagem de erro que você informou. Vou investigar o que aconteceu no portal.")
                continue
            attempted = {f["label"] for f in facts.values()}
            size_issue = scenario == "large" or too_large
            pdf = facts.get("Formato informado", {}).get("quote", "").lower() == "pdf"
            if (size_issue and REDUCTION in attempted) or (format_issue and (CONVERSION in attempted or pdf)):
                handoff("A orientação repetiria uma tentativa ou formato já informado.",
                        "Verificar o último envio antes de sugerir outra alteração.",
                        "Vou verificar a última tentativa sem pedir que você repita o que já fez.")
                continue
            if not small and size_issue:
                article = "envio-tamanho"
            elif format_issue:
                article = "envio-formato"
            if article:
                action, reply = "guide", ARTICLES[article]["text"]
                explanation = "O relato indica exigência de PDF." if format_issue else "Cliente relata excesso de tamanho."
                reason = explanation if scenario == "normal" else checks[0]
                next_step, draft = "Aguardar confirmação do envio.", ""
            elif action == "ask" or small or scenario == "format":
                handoff("Sem orientação aplicável com segurança.", "Inspecionar a falha do envio e as tentativas relatadas.",
                        "Vou verificar a falha do portal com as informações que você já passou.")
            else:
                action, reply = "ask", "Que mensagem de erro aparece quando você tenta enviar o arquivo?"
                reason, next_step, draft = "Sem diagnóstico do portal.", "Aguardar a mensagem de erro.", ""
    if not use_classifier:
        rationale = "Modelo desativado. " + rationale
    return dict(intent=intent, candidate=candidate, similarity=similarity, rationale=rationale,
                action=action, reply=reply, reason=reason, next_step=next_step, topic=topic,
                risk=risk, facts=list(facts.values()), checks=checks, article=article, draft=draft)
