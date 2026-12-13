# Onde o suporte pode estar repetindo trabalho?

**Eu investigaria primeiro se a equipe pede informações e repete tentativas já registradas.** Em 1.449 dos 8.469 tickets de clientes (17,1%), a descrição contém um de dois padrões explícitos de tentativa sem sucesso. O arquivo permite localizar esses casos. Para medir repetição e custo, faltam o diálogo seguinte e os minutos ativos de quem atendeu.

Esta análise separa [D1, atendimento ao consumidor](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset), de [D2, solicitações internas de TI](https://www.kaggle.com/datasets/adisongoh/it-service-ticket-classification-dataset). Os 30 mil chamados por ano vêm do [cenário do desafio](../../../challenges/process-002-support/README.md). D1 não informa o período de entrada. A alta dos prazos e a queda de satisfação relatadas pelo diretor continuam sem uma série histórica comparável para verificação.

## Primeiro contato e espera

| Estado em D1 | Tickets | Com primeira resposta registrada | Com nota | Críticos |
|---|---:|---:|---:|---:|
| Aberto | 2.819 | 0 | 0 | 692 |
| Aguardando cliente | 2.881 | 2.881 | 0 | 711 |
| Fechado | 2.769 | 2.769 | 2.769 | 726 |

Verificaria a idade e o responsável dos **692 críticos sem resposta registrada** e a dependência dos **711 críticos aguardando o cliente**. Um chamado pode ter acabado de entrar. A contagem não demonstra atraso nem informa quanto tempo a equipe trabalhou. A ausência de primeira resposta coincide exatamente com o estado aberto.

Os dois padrões procuram a construção em inglês “tentei […] mas o problema persiste” e um relato de restauração de fábrica sem sucesso. Entre os marcados, 496/1.449 estão aguardando cliente (34,2%). Entre os demais, 2.385/7.020 (34,0%). Uma tentativa anterior merece ser preservada, mas sua presença pouco distingue os dois grupos quanto à espera. Em 228 das 231 menções a *cache* reaparece a mesma frase. A repetição de modelos de texto limita a generalização.

**Exemplo verificável.** No ticket 4.886, a descrição relata perda de dados e uma limpeza de cache e dados sem sucesso. O tipo registrado é técnico e o assunto é reembolso. Repetir a limpeza exporia o cliente a risco. A próxima pessoa precisa ver a tentativa e a divergência antes de orientar qualquer ação. Em toda a base, prioridade crítica ou tipo de cancelamento/reembolso sinalizam 4.709 tickets. Considerar também o assunto acrescenta 430. Esses alertas servem para revisão, sem classificar todos como erros.

## Por que o ranking de canais se inverte

A data da compra não indica a abertura. Os dois campos de tempo são datas com hora. Entre os fechados, 1.365 resoluções antecedem a primeira resposta, duas coincidem e 1.402 são posteriores. Os segundos dos dois horários coincidem em todos os fechados. Calculei a diferença entre os registros sob duas hipóteses de limpeza, ambas sem comprovação.

| Canal | Média só dos intervalos positivos | Média se somar 24 h aos negativos | Nota média entre fechados |
|---|---:|---:|---:|
| Chat | 7,50 h | 11,55 h | 3,08 |
| E-mail | 7,66 h | 11,55 h | 2,96 |
| Telefone | **7,26 h** | **12,09 h** | 2,95 |
| Redes sociais | 7,91 h | 11,91 h | 2,97 |

Assim, o telefone passa do menor para o maior intervalo. Mesmo no recorte positivo, a combinação mais lenta aparente é **chat, reembolso e prioridade alta** (11,37 h em 22 tickets), frente a telefone, cancelamento e prioridade alta (4,27 h em 12). A maior média por tipo é reembolso (8,14 h) e por prioridade é alta (8,07 h). Esses intervalos podem incluir espera do cliente e excluem o período até a primeira resposta. Não sustentam uma estimativa de tempo total, descumprimento de SLA ou horas recuperáveis.

## O que explica a satisfação?

A nota média é **2,99/5** e 39,26% das notas são 4 ou 5. Só os 2.769 fechados têm nota (32,7% de D1). Entre tipos, as médias variam de 2,93 a 3,03 e, entre prioridades, de 2,96 a 3,05. Não há como testar tempo até a primeira resposta sem a abertura.

Cruzei quatro canais, cinco tipos e quatro prioridades. O extremo inferior de satisfação é telefone, reembolso e prioridade alta (2,29 em 31 avaliações). O superior é e-mail, dúvida sobre produto e prioridade alta (3,57 em 35). Como escolhi os extremos entre **80 combinações**, em cada um de 9.999 embaralhamentos refiz a seleção, preservando o tamanho dos grupos. A pergunta é com que frequência apareceria uma distância pelo menos tão grande se os resultados fossem intercambiáveis entre as linhas elegíveis.

| Indicador | Menor a maior valor | Embaralhamentos com distância igual ou maior |
|---|---:|---:|
| Nota média | 2,29 a 3,57 | 27,5% |
| Fração de notas 4 ou 5 | 19,4% a 62,9% | 31,6% |
| Fração no estado fechado | 19,4% a 43,4% | 26,8% |
| Fração aguardando cliente | 21,6% a 46,3% | 21,6% |
| Média do intervalo positivo | 4,27 h a 11,37 h | 36,6% |

As notas por grupo variam de 20 a 49 observações. Para os 80 grupos, o teste de Kruskal-Wallis das notas deu p = 0,503 e o qui-quadrado dos estados, p = 0,223. Separadamente, canal, tipo e prioridade também não mostraram associação clara com as notas (p = 0,278, 0,699 e 0,629). São análises exploratórias por ticket, sujeitas a dependência entre registros. A evidência é insuficiente para escolher uma fila culpada ou afirmar equivalência.

## Que decisões o texto sustenta?

Em D1, todas as descrições contêm `{product_purchased}`. Em 42 dos 47 textos repetidos aparecem tipos distintos. Testei TF-IDF com SVM linear em cinco partições agrupadas por descrição idêntica. Em cada rodada, vocabulário, modelo e referência majoritária usaram só o treino.

| Rótulo de D1 a recuperar pela descrição | Modelo | Rótulo mais frequente do treino |
|---|---:|---:|
| Tipo | 19,61% | 19,66% |
| Prioridade | 24,95% | 25,88% |
| Assunto | 6,06% | 6,39% |

Esse modelo não superou a referência. O cadastro pode refletir informações posteriores. A demonstração preserva o relato e a incerteza sobre o que o cliente quer. Tipo, assunto, prioridade, estado, resolução e nota ficam fora do classificador.

**Em TI interna, há sinal para sugerir filas.** D2 contém 47.837 documentos em oito classes. Agrupei pelos oito primeiros termos antes da divisão para reduzir repetições entre conjuntos. Ainda podem existir textos semelhantes em grupos distintos. Foram 28.572 documentos de treino, 9.693 de calibração e 9.572 de teste.

| Teste em D2 | Primeira opção correta | Rótulo presente entre as duas opções |
|---|---:|---:|
| Categorias mais frequentes do treino | 28,34% | 50,74% |
| TF-IDF e SVM linear, texto original | 85,17% | 95,28% |
| Mesmo modelo, texto filtrado da demonstração (9.571 exemplos) | 84,80% | 95,35% |

No teste original, o modelo acertou 8.152 primeiras sugestões (F1 macro 0,858). A segunda recuperou mais 968, deixando 452 sem a opção correta. Para permissões administrativas, só 73,2% das primeiras sugestões acertaram. O atendente deve poder rejeitar ambas.

A mediana da diferença dos dois maiores escores na calibração definiu um corte exploratório. Das 4.621 previsões acima ou no corte, 68 erraram. Se a operação encaminhasse esses casos automaticamente, retendo previsões de acesso e permissões, **12 solicitações reais dessas classes escapariam da revisão**. A margem não mede probabilidade nem autoriza ação sensível.

Apliquei o corte de TI às descrições de D1 apenas para testar mudança de domínio. Passariam 10,4%, contra 48,3% em D2. D1 não contém o gabarito de TI. Não há chave de junção, equivalência comprovada entre as categorias nem validação de atendimento em português.

### O que se perdia no sorteio

Nos [trechos já examinados](../solution/lab.py), a revisão do rascunho “Limpe o cache” alertava nos sete relatos de tentativa de D2. Ao usar o texto completo dos mesmos IDs pelo sorteio, o filtro de frequência ocultava a palavra *cache* e nenhuma das sete tentativas gerava alerta. A correção preserva um conjunto explícito de termos de atendimento e negações, inclusive *cleared*, *deleting*, *upload*, *attachment* e *haven't*, mantendo o bloqueio de contatos e identificadores.

| Rascunho sobre cache nos mesmos casos de D2 | Alertas nas tentativas | Alertas indevidos nos controles |
|---|---:|---:|
| Trecho literal | 7/7 | 0/3 |
| Sorteio antes da correção | 0/7 | 0/3 |
| Sorteio depois da correção | 7/7 | 0/3 |

Em D1, o sorteio manteve 1/1 alerta e 0/3 alertas indevidos. Dois textos ambíguos de D2 ficaram sem classificação. Os [testes de regressão](../solution/test_study.py) fixam apenas o ID sorteado e passam à política o mesmo texto filtrado que a demonstração recebe. A escolha dos termos usou esses exemplos conhecidos. O resultado verifica o conserto e não estima desempenho em novos casos.

Nas 9.571 amostras filtradas de TI, os acertos de primeira opção passaram de 8.111 (84,75%) para 8.116 (84,80%). O total com a categoria entre as duas sugestões permaneceu em 9.126 (95,35%). A falha de continuidade passou despercebida pela métrica de classificação de fila.

## Quanto valeria evitar uma repetição?

**Cenários ilustrativos.** Dos 2.500 tickets mensais do enunciado, suponha 40% elegíveis, um minuto ativo poupado por elegível após revisão e dez minutos por correção adicional. A capacidade mensal em horas é `1.000 × (1 − 10 × taxa de correção) / 60`. Atribuí R$ 60 à hora e R$ 300 ao custo mensal da assistência, sem implantação ou incidentes.

| Elegíveis que exigem correção | Horas líquidas por mês | Valor da capacidade menos custo mensal |
|---|---:|---:|
| 3% | +11,7 | +R$ 400 |
| 10% | 0 | −R$ 300 |
| 15% | −8,3 | −R$ 800 |

Com 3% de correções, cada elegível libera em média 0,7 minuto, equivalente a R$ 0,70. Para cobrir R$ 300 seriam necessários **429 elegíveis por mês** (300 ÷ 0,70, arredondado para cima). Com mil elegíveis, o equilíbrio em valor ocorre com 7% de correções. A partir de 10%, o ganho médio de tempo é nulo ou negativo. A capacidade recuperada só reduz caixa gasto se mudar o custo efetivo. A base não mede esses parâmetros. A taxa de erro de TI não foi usada para projetar retrabalho no atendimento ao consumidor.

**Teste proposto.** Sortear casos elegíveis no primeiro contato entre fluxo atual e assistência com transferência de contexto. Comparar minutos ativos por caso sorteado, somando todas as equipes, correções e recontatos em sete dias. Registrar abertura, primeira ação útil, esperas por responsável, transferências e reaberturas. Revisores devem confrontar perguntas com o histórico disponível e o procedimento vigente para distinguir repetição de verificação obrigatória. Acompanhar abandono, resolução confirmada, erros sensíveis e satisfação com cobertura. Esse piloto separa tempo da equipe de espera do cliente e permite substituir as premissas financeiras.

## Reprodução

Na pasta `solution`, execute `python prepare.py` ou `python study.py PASTA_CSV` com os dois CSVs descompactados do Kaggle, nos nomes originais ou com os prefixos `d1-` e `d2-`. O [script](../solution/study.py) confere os hashes, reproduz [os agregados](../solution/study.json) e cria o modelo e as amostras em `local/`. Execute `python -m pytest -q test_study.py` após a preparação para incluir a revisão dos IDs sorteados. Testado com Python 3.13, NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1 e scikit-learn 1.10.0. As sementes estão fixadas no código.

O sorteio usa o ID de D1 e a posição de D2 a partir de 1, sem o cabeçalho. Em D2, só entram documentos do teste. A demonstração omite cadastro, links, contatos, números e termos raros fora do vocabulário permitido. Reticências marcam omissões. Um documento de TI ficou sem termo elegível. O filtro reduz exposição de dados, mas não substitui revisão de privacidade para novas fontes. Os textos e pesos ficam locais.
