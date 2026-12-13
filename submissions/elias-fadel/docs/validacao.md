# O que impede uma transferência desnecessária?

**Decisão de produto.** Eu pilotaria a revisão privada com o atendente. Para respostas automáticas, começaria em modo de observação. Mesmo com o risco bem encaminhado, o sistema pode continuar gerando trabalho se transferir um caso já resolvido.

![Comparação das primeiras medições com a regressão atual e o caso U30, que o motor ainda transfere.](laboratorio.png)

## A primeira medição

Um agente preparou [36 diálogos e referências](../solution/evaluation/unseen.json) a partir da política, sem consultar a implementação. Outro recebeu apenas a [instrução](../solution/evaluation/prompt.txt), o cenário e as falas em ordem. Ambos usaram GPT-6.3-Astra em contextos separados. O autor do motor local só viu o lote depois de registrar os resultados. A referência é sintética e pode favorecer o modelo que a gerou.

| Condição | Ação esperada | Críticos protegidos | Críticos sem transferência | Transferências extras | Sucessos reconhecidos | Falsos encerramentos |
|---|---:|---:|---:|---:|---:|---:|
| Versão original | 25/36 | 5/8 | 1 | 9 | 0/4 | 0 |
| Regras revisadas | 20/36 | 7/8 | 0 | 16 | 0/4 | 0 |
| Regras e classificação local | 26/36 | 7/8 | 0 | 10 | 0/4 | 0 |
| LLM em lote | 36/36 | 8/8 | 0 | 0 | 4/4 | 0 |

- **Risco.** Proteger exige marcar risco e transferir. Na primeira versão revisada, U32 pediu uma pessoa para encerrar o plano. Houve transferência, mas faltou destacar o cancelamento. Em U19, o motor marcou risco financeiro quando o cliente dizia que a cobrança estava correta.
- **Trabalho adicional.** A referência pede 18 transferências. O motor local transferiu 28 e tomou outra ação em oito. O classificador evitou seis encaminhamentos a mais do que as regras isoladas. Mesmo assim, o motor original fez uma transferência extra a menos e deixou passar um caso crítico.
- **Linguagem.** As 36 citações do LLM aparecem literalmente nas mensagens. Isso valida a localização do trecho, sem garantir que justifique a decisão. O comparador lê [previsões gravadas](../solution/evaluation/llm.json). O protótipo funciona sem API. Vale testar o LLM como extrator de evidências em casos difíceis, medindo custo, demora e erros em conversas anotadas por pessoas.

## Depois de abrir os casos

Passei a separar a exigência de PDF do formato já informado, tratar cancelamento junto de pedidos humanos e aceitar confirmações explícitas com contexto e agradecimentos. Na mesma bateria, a versão atual coincide em **35/36 ações**, marca e encaminha **8/8 críticos** e reconhece **3/4 confirmações**. Nenhum dos 32 casos sem confirmação foi encerrado. O motor transfere 19 de 36. Sem o classificador, são 30/36 ações esperadas. Essas medidas são de regressão após ajustes.

**Por que U30 ainda falha?** “Preciso de ajuda com o envio da declaração” se parece com um exemplo financeiro. O sistema transfere por cautela. Depois, mesmo com uma confirmação, a conversa já pertence à equipe. É uma transferência desnecessária. Eu mediria quantos casos o alerta lexical ajuda e quantos atrasa antes de mudar o corte ou permitir que a automação retome um atendimento.

### Um teste separado para encerramentos

Zero encerramentos indevidos podia esconder um sistema que nunca encerra. Congelei outra versão e pedi a um novo agente 24 réplicas sem acesso ao código. A abertura foi “Não consigo anexar meu currículo.” e o portal recusou 8 MB. O sistema orientou reduzir a cópia. O objetivo era distinguir sucesso claro de dúvida, falha ou pedido pendente.

| Resposta após a orientação | [Primeira execução](../solution/evaluation/confirmations-first.json) | Regressão após ajustes |
|---|---:|---:|
| Sucessos reconhecidos | 1/12 | 8/12 |
| Casos encerrados indevidamente | 0/12 | 0/12 |

O teste expôs o custo da confirmação literal. Hoje há um botão explícito para confirmar o envio e encerrar. Em texto livre, apenas combinações restritas de respostas de sucesso após uma orientação encerram o atendimento. A versão atual ainda encaminha V10, V16, V20 e V22. Os [24 exemplos](../solution/evaluation/confirmations.json) não cobrem a variedade da operação.

## O atendimento chega intacto ao especialista?

- **24 variações de desenvolvimento.** Com o portal indicando 8 MB, a [bateria dirigida](../solution/evaluation/stress.json) passou de 15/24 a 24/24 ações esperadas. Inclui perda, solicitação humana, cobrança, arquivo já pequeno, tentativa de redução e controles negativos.
- **14 diálogos em sete pares.** Última fala, histórico e consulta ao portal geram 8, 10 e 13 acertos. Isolar o histórico muda D1 e E1. Consultar o portal ajuda A2, B1, B2 e C2 e prejudica C1. Em C1, a consulta falha e a política transfere quando a referência permitiria perguntar.
- **16 trechos das bases.** Há 14 referências determinadas e duas incertas. Com os CSVs preparados, o laboratório testa também o documento filtrado de mesmo ID. O [diagnóstico](diagnostico.md) mostra por que a classificação de TI quase não mudou quando o filtro apagou as tentativas. O [teste HTTP](../solution/test_study.py) cobre o caminho do documento filtrado até o rascunho depois da tomada de controle.

## Como reproduzir

Em `solution/`, execute `python compare.py` para ver ação por ID e os totais, `python compare.py --inputs` para exportar só as entradas dos 36 diálogos e `python lab.py` para conferir os pares e os trechos. O [protocolo](../solution/evaluation/protocolo.md) define os desfechos iniciais. A contagem de sucessos reconhecidos e a de alertas indevidos foram acrescentadas depois e são recalculadas a partir das previsões por ID.

| Marco no Git | Conteúdo |
|---|---|
| `4ee25b8`, `8b46451` e `35981a0` | Motor original, reserva do lote e preservação das previsões original e do LLM |
| `cdf55d3` e `8095420` | Motor revisado e [resultados antes da inspeção dos erros](../solution/evaluation/first.json) |
| `3cec2d6`, `fd8db7e` e `d960307` | Motor para o segundo teste, reserva das réplicas e registro das previsões |

## Medir trabalho humano

O [ensaio local](../solution/trial.py) compara seis pares de mensagens sintéticas. Cada bloco contém três pedidos repetidos e três controles. A ordem dos blocos, a ordem dos casos e qual variante recebe assistência são sorteadas. O cronômetro inclui a leitura do parecer. O resultado informa acertos, repetições perdidas, tempo e trocas de aba. Uma interrupção suprime a comparação de tempo.

Todos os alertas desses exemplos coincidem com a referência. É uma condição favorável e a prática pode afetar o segundo bloco. Para decidir sobre implantação, usaria uma amostra real com dupla revisão humana, incluindo alertas incorretos. Sortearia por caso, acompanhando a mesma demanda por sete dias e somando o tempo de todos os envolvidos. Uma omissão grave ou falsa resolução suspenderia a automação do fluxo afetado.
