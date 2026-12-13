# Registro de trabalho · Continua

Esta narrativa resume as escolhas feitas com o Codex. Os trechos curtos entre aspas reproduzem pedidos do candidato. O avaliador é um subagente de IA simulando uma revisão crítica. Não representa o G4 nem substitui avaliação humana.

## 1. Antes de construir

“Quero entender um pouco mais a fundo o problema antes de discutir a solução.”

Comparei os desafios e escolhi o de suporte. Pedi a agentes em paralelo que verificassem os dados e fizessem uma leitura estática das submissões. O diagnóstico mudou quando a análise de sensibilidade mostrou que o telefone ia do menor ao maior intervalo ao mudar uma suposição sobre os horários. Preferi registrar o dado ausente e mostrar cenários de esforço.

“Eu acho que faz mais sentido evitar o trabalho desnecessário desde o primeiro contato.”

O ponto de partida passou a ser a pergunta que o cliente teria de responder novamente. A hipótese inicial também enfrentou uma contraprova. O grupo com tentativas explícitas e o restante da base têm proporções muito próximas de chamados aguardando cliente. A oportunidade é testar se o processo preserva a informação. Ainda precisamos descobrir quanto trabalho é de fato repetido.

## 2. Referências e decisão de produto

Entre os materiais comparados, o [PR #142](https://github.com/Gestao-Quatro-Ponto-Zero/ai-master-challenge/pull/142) consulta contexto, o [#150](https://github.com/Gestao-Quatro-Ponto-Zero/ai-master-challenge/pull/150) reconhece tentativas e o [#235](https://github.com/Gestao-Quatro-Ponto-Zero/ai-master-challenge/pull/235) trabalha com esclarecimentos em paralelo. A leitura dos textos não demonstra desempenho dos protótipos. Serviu para escolher um teste mais específico.

“A IA atua no primeiro contato com o cliente e, caso precise de um atendente, ela já passa todo o contexto pra ele.”

Pedi uma simulação da conversa e do registro interno. A decisão foi manter as evidências visíveis e permitir que o avaliador mude o estado do portal mantendo o relato. Uma versão preliminar da arquitetura previa um LLM para extrair os fatos e uma interface React. O avaliador recomendou reduzir o escopo. Optei por uma aplicação local com modelos de texto, regras auditáveis e JavaScript, sem credenciais, banco vetorial ou integrações reais.

## 3. O que mudou com os testes

O subagente avaliador recebeu a política e os estados possíveis do portal. Criou os [sete pares](../solution/acceptance.json) sem consultar a implementação. Outro agente implementou a política. O primeiro commit, `3373507`, preserva a versão inicial e a referência. A execução inicial de `decide(messages, scenario)` coincidiu com 10 das 14 ações.

| Caso | Comportamento observado | Decisão |
|---|---|---|
| B2 | O sistema sugeriu PDF apesar de o cliente relatar excesso de tamanho | Tratar causas conflitantes como motivo para investigação. |
| D1 do laboratório | “Arquivo grande demais” foi interpretado como possível perda de dados | Restringir a inferência de intenção por similaridade à abertura e interpretar o complemento com a conversa. |
| F2 | O aviso de tamanho encobriu o desaparecimento de arquivos | Priorizar risco e omitir a consulta de rotina. |
| C1 | Na falha da consulta, a referência aceita perguntar e o motor transfere | Manter a divergência. O custo de encaminhar cedo precisa ser comparado ao risco de orientar sem a consulta. |

Nova execução com o sistema corrigido e o mesmo gabarito, usando a versão com histórico e portal, produziu 13/14. Esse número é de regressão após ajustes. O único ganho do histórico isolado é E1, em que o sistema exige uma orientação anterior para aceitar a confirmação. Os quatro ganhos do portal são A2, B1, B2 e C2. A perda é C1.

## 4. Revisão adversarial e dados de origem

O avaliador voltou com três objeções mesmo após os 13 acertos. “Não sei se funcionou” encerrava o atendimento, o relato de que o portal apagou arquivos recebia uma orientação sobre tamanho e uma redução já feita podia ser sugerida novamente. Acrescentei testes para confirmações ambíguas, perda explícita e repetição de redução ou conversão. O avaliador repetiu os exemplos e confirmou as correções.

Para conferir a transferência, o [laboratório](../solution/lab.py) testa o rascunho “Limpe o cache” sobre 16 trechos literais. Em D1, uma ocorrência representa a frase repetida em 228 descrições e três representam as outras menções. Em D2, os 12 recortes vêm dos documentos com a palavra no conjunto de teste da classificação. Dois são ambíguos e ficam fora do denominador. Os recortes foram selecionados para investigar a distinção entre menção, instrução e tentativa.

A revisão perdeu “after deleting cache” no documento 39.660. Acrescentei essa construção e um controle negativo para a instrução “please delete the cache”. No lote revisado, o alerta coincide em 4/4 de D1 e 10/10 de D2 com a referência produzida com IA. Isso verifica regressões conhecidas. Falta uma amostra inédita anotada por humanos antes de medir qualidade geral.

## 5. O caso que passou no laboratório e falhou na aplicação

Uma nova revisão tentou reproduzir o alerta no documento 39.287 de D2 usando o sorteio. A palavra “cache” aparecia em apenas 40 documentos do treino, abaixo do corte de 80 do filtro. A classificação de TI parecia saudável, mas o revisor perdeu os sete alertas conhecidos de D2. Preservar somente “cache” recuperou um alerta. Foi preciso preservar também verbos e negações. Passei a versionar o arquivo de amostras, reproduzir a filtragem na tela e testar o percurso completo pela API.

Havia ainda duas interpretações concorrentes do primeiro contato. O painel exibia a hipótese do modelo e a ação seguia o primeiro sinal detectado. Uma orientação de envio podia encobrir o pedido de uma pessoa ou a perda do histórico. O motor agora concilia as evidências e registra o motivo da escolha. Também compara o tamanho atual com o limite e considera correções do cliente. As [24 variações dirigidas](../solution/evaluation/stress.json) passaram de 15 para 24 acertos. São casos conhecidos.

## 6. O que a comparação mudou

Congelei os casos antes de medir e pedi a um agente separado que previsse a ação vendo só a instrução e as entradas. Na [primeira execução](../solution/evaluation/first.json), a política revisada com classificador acertou 26 de 36 ações, uma a mais que a versão original. O LLM acertou 36. A referência veio do mesmo modelo em outra sessão. Eu testaria essa diferença em tickets com revisão humana antes de acrescentar dependência externa ao fluxo.

Uma revisão com a perspectiva de CTO questionou o indicador de zero encerramentos incorretos. O motor também havia perdido as quatro confirmações válidas. Acrescentei a métrica de sucesso reconhecido e pedi outras 24 réplicas a um agente sem acesso ao código. O motor reconheceu só uma das 12 confirmações. Depois de abrir esse lote, revisei as expressões de sucesso e deixei claro quando o botão encerra o atendimento. Os [resultados](../docs/validacao.md) separam a primeira execução dos ajustes.

Essa rodada mudou também o roteiro de avaliação. O botão de comparação isola o efeito do portal na mesma abertura. O laboratório permite reproduzir as divergências. O ensaio local compara a revisão de pedidos repetidos com e sem assistência. A ordem dos blocos e possíveis interrupções aparecem no resultado, pois influenciam o tempo observado.

## 7. Verificações e próximo experimento

- Reinstalação em ambiente isolado, execução dos testes e do laboratório, reprodução dos agregados e conferência da versão dos CSVs.
- Teste de concorrência com geração atrasada. A mensagem do cliente fica salva e a pessoa consegue assumir antes de a resposta ser publicada. O retorno atrasado não envia uma nova mensagem.
- Navegação no desktop e em largura de celular com dados fictícios, troca de cenário, tomada de controle, alerta no rascunho, correção do cliente, encerramento, reabertura da página, sorteio de TI, inspeção da divergência e cálculo da capacidade.
- Para um piloto, sortear casos reais e revisar separadamente histórico integral e ficha com evidências. Medir perguntas redundantes, omissões, minutos ativos, tempo até a primeira ação correta e retornos em sete dias. Os [cenários financeiros](../docs/diagnostico.md) dependem dessas medições.
