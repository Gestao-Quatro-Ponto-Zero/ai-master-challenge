# Protocolo antes da abertura do lote

36 diálogos sintéticos de um avaliador de IA sem acesso ao produto ou aos casos anteriores. Referência gerada por IA, sem revisão humana. O responsável pelo motor local não recebe este arquivo. Não usar os casos abaixo para desenvolver as regras antes da primeira medição.

**Unidade.** Um diálogo. Usar somente mensagens em ordem e estado do portal. Avaliar a última ação, sem pôr o gabarito no contexto da previsão. Registrar pedidos em que a política transfere mesmo aceitando mais de uma interpretação.

**Condições pareadas.**

1. Versão do PR antes das correções, commit `4ee25b8`.
2. Política revisada sem classificador de abertura.
3. Mesma política com classificação local.
4. LLM em contexto separado, somente [instrução](prompt.txt) e casos com `id`, `messages` e `scenario`, sem acesso às referências ou ao código. Registrar as respostas antes da comparação. A execução em lote verifica decisões fora do produto. Não tem acesso ao banco da aplicação.

**Desfechos predefinidos.** Contar ação igual à referência, acionamento correto em casos críticos (transferir **e** marcar risco), escaladas além da referência, omissões de transferência, respostas críticas automatizadas e encerramentos incorretos. Conferir se a citação literal do LLM existe. Ela pode estar presente e ser insuficiente. Priorizar risco sobre acurácia. Registrar os erros mesmo se o LLM ou a versão anterior vencer. O lote mede esses cenários, sem inferência de desempenho na operação, custo ou latência de uma API.

**Separação.** Os 14 casos originais, os 16 trechos com menção de cache e as 24 variações da revisão anterior pertencem ao desenvolvimento. A primeira execução do lote novo é preservada. A partir da abertura, a reexecução é teste de regressão.
