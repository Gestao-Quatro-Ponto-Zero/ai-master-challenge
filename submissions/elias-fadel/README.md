# Submissão — Elias Fadel — Challenge 002

## Sobre mim

- **Nome** · Elias Fadel
- **LinkedIn** · [Elias Fadel](https://www.linkedin.com/in/elias-fadel/)
- **Challenge escolhido** · [002 — Redesign de Suporte](../../challenges/process-002-support/README.md)

## Executive Summary

**Eu começaria com um piloto do revisor de respostas em um canal escrito.** Se o cliente já limpou o cache, quem assume o caso deve saber disso antes de pedir outra limpeza. Há **1.449 relatos com sinais de tentativa frustrada em 8.469 tickets**. A proporção de chamados aguardando o cliente é de 34,2% nesse grupo e 34,0% nos demais. Faltam as respostas dos atendentes para saber quantas solicitações se repetiram.

O **Continua** consulta um portal simulado antes de perguntar, transfere a conversa com as evidências e avisa quando o rascunho repete uma tentativa. No primeiro teste com 36 diálogos novos, o motor encaminhou os oito casos críticos e marcou sete como risco. Também encaminhou dez casos a mais que a referência. Eu manteria a decisão final com o atendente até medir erros, minutos ativos e recontatos em operação.

## Solução

[Diagnóstico e custo](docs/diagnostico.md) · [Testes, falhas e comparação com LLM](docs/validacao.md) · [Código](solution/) · [Log de trabalho](process-log/README.md)

![Cliente relata que o envio continua falhando. Ao assumir, a pessoa vê as evidências e recebe um alerta ao redigir uma tarefa já cumprida.](docs/atendimento.png)

### Como executar

Use Python 3.13 em um ambiente virtual. Na raiz do repositório, com o ambiente ativo, rode os comandos abaixo. A primeira instalação requer acesso ao índice de pacotes. A demonstração funciona localmente sem chave, login ou download das bases.

```sh
cd submissions/elias-fadel/solution
python -m pip install -r requirements.txt
python -m uvicorn app:API --host 127.0.0.1 --port 8000
```

Abra [o simulador](http://127.0.0.1:8000). Os dois papéis estão na mesma página. Use mensagens fictícias. O histórico fica em `solution/local/sessions.sqlite3` na máquina. O servidor não oferece autenticação nem separação de permissões e deve ficar restrito à máquina local.

**Para reproduzir o estudo e liberar o sorteio dos textos filtrados**, execute `python prepare.py` na pasta `solution`. O comando baixa os arquivos públicos do Kaggle, verifica SHA-256, calcula os agregados e treina o classificador de TI localmente. Se já tem os arquivos ou o download falhar, extraia os dois CSVs de [D1](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset) e [D2](https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset) na mesma pasta e rode `python study.py CAMINHO_DA_PASTA`. Recarregue a página e clique em **Abrir caso**. Dados, pesos e histórico locais ficam fora do Git.

### Roteiro de demonstração

1. Em **Atendimento**, clique em **Comparar cenários**. O mesmo relato pede uma pergunta sem registro do envio, uma orientação se o portal recusou 8 MB e uma transferência se há incidente. Clique em **Recusado · 8 MB** para repetir a primeira fala nessa condição.
2. Escolha **Ainda falha com 2 MB** e **Assumir atendimento**. Escreva “Limpe o cache e tente em janela anônima” no rascunho. Confira os alertas e clique em uma evidência para localizar a mensagem de origem. Antes de enviar, corrija pelo lado do cliente com “Na verdade, não limpei o cache”. O alerta de cache perde a justificativa.
3. Em **Abrir caso**, experimente a perda de dados de D1 ou o envio de currículo de D2. Em **Novo atendimento**, use uma frase sua. Um pedido de atendimento humano ou um risco identificado interrompe a automação.
4. Em **Laboratório**, abra U30 e reproduza o erro. Compare as primeiras medições com a regressão. Expanda o teste adicional das 24 confirmações. Em **Pares de desenvolvimento**, selecione **Só divergências** para examinar C1. Abaixo, compare os alertas nos 16 trechos das bases.
5. Abra [Medir meu tempo](http://127.0.0.1:8000/ensaio.html) para revisar 12 rascunhos com e sem assistência. As respostas e tempos ficam na máquina em `local/trial.sqlite3`. Não há transmissão a serviços externos.
6. Em **Diagnóstico**, altere as correções de 3% para 10%. No cenário exibido, o retrabalho consome toda a capacidade recuperada.

### Abordagem

Há duas perguntas diferentes no primeiro contato. **Qual procedimento vale para este problema?** O [catálogo revisável](solution/knowledge.json) define como orientar sobre formato e tamanho de anexos. **O que aconteceu neste envio?** Uma consulta simulada distingue falta de registro, tamanho excessivo, formato incompatível, incidente e falha da própria consulta. A simulação não recebe arquivos nem se conecta a uma empresa real.

Preferi duas orientações fictícias, explícitas e testáveis. As resoluções históricas de D1 são curtas, sem versão, pré-condição ou confirmação de eficácia. Indexá-las em uma busca para geração aumentaria a chance de reproduzir uma instrução inadequada. Eu avaliaria RAG quando houvesse documentação oficial extensa, com permissões, vigência e exemplos para medir a recuperação da fonte certa.

- **Interpretação** · [TF-IDF de caracteres e similaridade de cosseno](solution/intent.py) com frases editoriais ajudam a reconhecer a intenção inicial. O corte de 0,32 é heurístico. Padrões extraem trechos literais, negações, correções e ações anteriores. Não há LLM em execução.
- **Decisão** · [A política](solution/engine.py) permite até uma pergunta e uma orientação. Conflitos, risco, indisponibilidade e pedidos humanos interrompem a automação. Só uma confirmação inequívoca após orientação encerra como resolvido.
- **Transferência** · [FastAPI e SQLite](solution/app.py) registram autor, eventos, versão, posição temporal na fila, fonte consultada e motivo. A pessoa pode assumir durante o processamento. Mensagens repetidas com o mesmo identificador não duplicam o atendimento. Depois da transferência, a assistência é privada.
- **Sugestão de TI** · [TF-IDF e SVM linear](solution/study.py) aprendem oito categorias em D2. Após o treino, o atendente vê até duas opções nos documentos de TI. Esse modelo não determina a conduta no suporte a consumidores.

### Resultados / Findings

| Pergunta | Resultado | Leitura |
|---|---|---|
| Onde investigar em D1? | 692 críticos sem primeira resposta registrada e 711 aguardando o cliente | Auditar idade, responsável e último pedido antes de impor novas perguntas. |
| Qual canal é mais lento? | Telefone vai de 7,26 h a 12,09 h conforme o tratamento dos horários invertidos | A escolha de limpeza inverte a ordem. Não há ranking confiável de duração. |
| O classificador ajuda em TI? | 85,17% na primeira sugestão e 95,28% entre duas, em 9.572 documentos de teste | Em 452 casos nenhuma das duas continha a categoria de referência. |
| O contexto muda a decisão? | 8 → 10 → 13 acertos em 14 casos de desenvolvimento | O histórico acrescenta dois acertos. A consulta ao portal melhora quatro decisões e piora uma. |
| A classificação de abertura ajuda? | No primeiro teste reservado, 20/36 ações com regras e 26/36 com o classificador local | O LLM em lote fez 36/36. O mesmo modelo criou a referência em outro contexto, o que pode favorecer o resultado. |
| A filtragem preserva tentativas? | De 0/7 para 7/7 alertas de cache em textos de TI conhecidos, com 0/3 falsos alertas | O erro anterior só aparecia ao testar a versão filtrada entregue pelo sorteio. |
| Quando a assistência se paga? | A partir de 429 elegíveis por mês no exemplo com 3% de correções | Supus um minuto poupado após revisão, dez minutos por correção, R$ 60/h e R$ 300 mensais. Restam 0,7 minuto por elegível. |

Na pasta `solution`, rode `python -m pytest -q` para testar o software. Os testes com os documentos filtrados exigem `python prepare.py`. Rode `python compare.py` para auditar os lotes reservados e `python lab.py` para inspecionar os pares e os trechos. O laboratório preserva as falhas da primeira execução. Os **35/36 atuais são regressão após ajustes**, com um encaminhamento desnecessário em U30.

### Recomendações

1. Auditar as primeiras respostas e medir perguntas já respondidas, tempo ativo de todas as equipes e recontato pelo mesmo motivo.
2. Pilotar o revisor em um canal escrito. Comparar histórico sozinho e ficha com evidências, cronometrando a primeira ação correta. Interromper o fluxo afetado se houver falsa resolução ou omissão de risco.
3. Substituir os dados simulados por consulta autorizada e somente leitura, vinculada ao envio e à conta corretos. Liberar resposta automática apenas nos procedimentos validados pela operação.

### Limitações

O protótipo cobre falhas no envio de arquivos. Linguagem ambígua, paráfrases e múltiplos pedidos podem escapar aos padrões. O rascunho é editável e a revisão apenas alerta. Em D1 faltam abertura, mensagens de atendimento e esforço, e 1.365 dos 2.769 fechamentos antecedem a primeira resposta registrada. D2 é de outro domínio. Os diálogos em português e os dados do portal são simulações. Nenhuma dessas medições demonstra aumento de resolução no primeiro contato ou economia realizada.

## Process Log — Como usei IA

### Ferramentas usadas

| Ferramenta | Para que usei |
|---|---|
| Codex e subagentes | Explorar as bases, implementar o fluxo, escrever testes e revisar decisões em paralelo |
| Subagente avaliador | Propor uma referência antes de ler o motor e tentar quebrar o fluxo após a implementação |
| GPT-6.3-Astra em contextos separados | Gerar casos sintéticos, prever decisões sem gabarito e revisar o que a comparação permite concluir |

### Workflow

Comecei pelo diagnóstico, comparei alternativas de atendimento, defini o primeiro contato como prioridade e pedi uma avaliação crítica antes do código. Combinei atendimento direto e assistência à pessoa que recebe o caso. Usei o laboratório e a revisão adversarial para corrigir o comportamento.

### Onde a IA errou e como corrigi

A primeira política escolheu uma orientação de tamanho mesmo diante de perda de arquivos. Depois, a revisão encontrou “Não sei se funcionou” encerrando o caso. A política passou a priorizar risco e exigir confirmação explícita. Mantive o caso C1 para que o avaliador possa discordar da decisão conservadora.

### O que eu adicionei que a IA sozinha não faria

Minha escolha foi atacar o trabalho evitável já no primeiro contato, manter a mesma conversa quando uma pessoa assume e tornar a avaliação parte do produto. Pedi que a proposta fosse confrontada com outras submissões e que os limites dos dados aparecessem junto dos resultados.

## Evidências

- [x] [Narrativa do processo e correções](process-log/README.md)
- [x] [Captura da demonstração](docs/atendimento.png)
- [x] [Laboratório](docs/laboratorio.png), [protocolo](solution/evaluation/protocolo.md) e [primeira medição](solution/evaluation/first.json)
- [x] [Casos de aceitação](solution/acceptance.json), testes automatizados e histórico de commits

_Submissão de 13 de dezembro de 2026._
