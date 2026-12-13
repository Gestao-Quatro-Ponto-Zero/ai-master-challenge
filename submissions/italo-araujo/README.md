# Revenue Intelligence AI — Challenge 003 (Lead Scorer / RevOps)

**Autor:** Ítalo Araújo · **GitHub:** solucoesnegociosentregas · **LinkedIn:** [linkedin.com/in/italoruanns](https://www.linkedin.com/in/italoruanns) · **Site:** [italorsaraujo.com.br](https://italorsaraujo.com.br/)
**Aplicação online:** https://negociosentregues.app/

> Solução criada por Ítalo Araújo, protegida por direitos autorais. Compartilhamento ou qualquer uso deste material somente com aprovação conjunta de Ítalo Araújo e do G4.

---

## Sobre mim

- **Nome:** Ítalo Araújo
- **LinkedIn:** https://www.linkedin.com/in/italoruanns
- **Site e blog:** https://italorsaraujo.com.br/, onde escrevo sobre negócios, TI e IA
- **Challenge escolhido:** 003, Lead Scorer / RevOps

São quase 20 anos unindo estratégia de negócios, tecnologia e dados. No LinkedIn e no site, compartilho conteúdos sobre como transformar áreas de negócio com IA, que é o mesmo raciocínio desta solução.

## 1. Resumo

O time comercial tem 35 vendedores, 85 contas, 7 produtos e cerca de 8.800 oportunidades, e hoje prioriza "no feeling". A Head de RevOps pediu uma ferramenta que o vendedor abra, veja o pipeline e saiba onde focar.

A resposta é uma **aplicação web em produção**, não um notebook. Ela lê os dados reais do CRM, calcula um **score por oportunidade com explicação por fator**, estima chance de ganho e receita esperada, e mostra ao vendedor onde agir e ao gestor a saúde do pipeline.

## 2. Como esta entrega foi construída (solução 100% online)

Como a solução foi criada com ferramentas online, a evidência do passo a passo está em dois documentos desta pasta:

| Documento | O que mostra |
|---|---|
| `docs/Evidência dos trabalhos - 13122026.pdf` | Diário do processo: contas criadas, decisões, uso de IA, checklist e cronograma |
| `docs/Ítalo Araújo - Revenue Intelligence AI Apresentação da solução e evidências - 20261213.pdf` | Apresentação com telas reais da aplicação e links |

Sequência resumida do que foi feito:

1. **Leitura do desafio** e escolha do 003. O foco foi entender o problema de negócio antes de abrir qualquer ferramenta.
2. **Contas dedicadas ao teste**: e-mail exclusivo, GitHub, Claude, Lovable e ChatGPT, para não misturar com ambientes particulares.
3. **Mapa mental** dos resultados de negócio, feito manualmente. Depois o ChatGPT validou a tese **sem ter acesso ao mapa**, e o resultado foi coerente.
4. **Auditoria dos dados** com o Claude: os dados eram completos e funcionais, então foram usados os dados reais, sem protótipo sintético.
5. **Construção da aplicação** no Lovable e importação dos dados reais.
6. **Publicação em domínio próprio** (negociosentregues.app) e padronização da arquitetura.
7. **Roteiro de testes e evidências**, com 20 itens de verificação funcional (EV-001 a EV-020).
8. **Iterações** de visual, pipeline, gestão, ferramentas e integração com Slack.

## 3. Setup (como acessar e testar)

Não há instalação local. A aplicação roda online.

1. Acesse https://negociosentregues.app/
2. Entre com o usuário de teste do G4: **G4aimaster**. A senha não está neste repositório. Para recebê-la, faça contato por WhatsApp: +55 61 98140-0289.
3. O acesso é por conta e requer aprovação de administrador. O usuário de teste já está aprovado.

Páginas principais:

| Página | Para quem | O que faz |
|---|---|---|
| Início / Meu foco | Vendedor | Prioridades do dia |
| Pipeline de oportunidades | Vendedor | Kanban e lista, filtros, KPIs, score e explicação |
| Consulta em linguagem natural (AI Copilot) | Vendedor e gestor | Perguntas sobre o pipeline, com os fatores do score de cada negócio citado |
| Simulador de cenários (Revenue Simulator) | Gestor | Ajuste de alavancas e impacto na receita esperada do pipeline aberto |
| Relatórios e Gestão | Gestor | Visão por vendedor, gerente, escritório, produto e conta; saúde do pipeline |
| Ferramentas | Time de RevOps | Exportações, linha de comando e **API de score + explicação** |
| Slack | Time | Envia as prioridades do dia a um canal |
| Administração | Admin | Aprovação de acessos |
| Arquitetura, Metodologia, Estratégia comercial, Documentação | Avaliação | Contexto e racional |

**Dependências:** apenas um navegador. Para quem quiser reproduzir os números fora da aplicação, os dados de origem são o dataset público de CRM do desafio: `sales_pipeline.csv`, `accounts.csv`, `products.csv`, `sales_teams.csv`.
## 4. Lógica de priorização

O score **não** ordena só por valor. Cada oportunidade recebe pontos por fatores, e a resposta da API traz cada fator com rótulo, pontos e detalhe.

Exemplo real de resposta da API (painel Ferramentas): score 100, probabilidade 0,63, receita esperada 16.879, faixa "Atacar agora". Um dos fatores é "Valor do negócio", com 35 pontos, ancorado no preço de tabela do produto.

Fatores considerados: valor do negócio, histórico do vendedor no produto, estágio, tempo no pipeline, conta e produto.
Ideias centrais:

- **Receita esperada = chance de ganho × valor.** Um negócio grande com baixa chance pode valer menos que um médio com chance alta.
- **Faixas de prioridade** (por exemplo "Atacar agora") para o vendedor decidir sem analisar milhares de linhas.
- **Negócios "esfriando":** a data de referência histórica é **31/12/2017**, o fim do dataset. O maior ciclo de um negócio fechado é de **138 dias**. Negócios abertos acima disso são marcados **"para requalificar"** em vez de aparecerem como prioridade.

## 5. O que os dados mostram

Números verificados sobre os CSVs:

- 8.800 oportunidades: 4.238 ganhas, 2.473 perdidas, 1.589 em negociação e 500 em prospecção. Abertas: 2.089.
- Taxa de ganho entre as fechadas: cerca de **63%**.
- **1.291 dos 1.589** negócios em negociação (81%) têm mais de 138 dias, o que indica pipeline parado.
- A conversão por produto varia pouco, de 60,0% a 64,8% (cerca de 5 pontos percentuais).
- **1.425 negócios abertos (68%) não têm conta informada.**

## 6. Limitações

Estas limitações são conhecidas e declaradas:

1. **Como o score foi validado.** O critério adotado nesta entrega foi **utilidade e explicabilidade para o vendedor**, e não precisão estatística. A validação feita foi:
   - **Funcional:** checklist de 20 itens (EV-001 a EV-020), executado na aplicação com os dados reais.
   - **Conferência dos dados:** contagens e taxas (8.800 oportunidades, 63% de ganho, 138 dias de ciclo máximo) verificadas sobre os CSVs.

   **Não foi feito** um backtest do score contra resultados históricos. O critério definido para fazê-lo é: "o top 20% do score captura X% da receita ganha", comparado ao que uma ordenação só por valor capturaria. Até lá, o score é uma **priorização por regras explicáveis**, e não um modelo preditivo comprovado. A "chance de ganho" é uma estimativa e não deve ser lida como probabilidade calibrada.
2. **Sinal fraco nos dados.** A conversão varia pouco entre produtos, então o poder de separação do score é limitado.
3. **Conta ausente em 68% dos negócios abertos**, o que reduz o uso do fator "conta" justamente onde mais importa.
4. **Armadilhas de dados tratadas:** o produto aparece como "GTXPro" no pipeline e "GTX Pro" no cadastro de produtos; `close_value` e `close_date` só existem para negócios fechados e não podem entrar no score de negócios abertos (vazamento).
5. **Os 20 itens EV-001 a EV-020** são um checklist **funcional interno** (a aplicação faz o que o item descreve). Eles não comprovam acerto do score.
6. **Funcionalidades antes previstas como backlog já entregues:** o AI Copilot (consulta ao pipeline em linguagem natural) e o Revenue Simulator (simulação de cenários comerciais) já estão disponíveis na aplicação. As telas estão em `solution/EVIDENCIAS.md`.
7. **Slack:** a página Slack da aplicação demonstra a funcionalidade de enviar as prioridades do dia a um canal. O envio é acionado por botão, e o texto enviado ainda mostra `**negrito**` literal, porque o Slack usa um asterisco só. Mais detalhes estão nos documentos em `docs/`.

**Para evoluir e escalar:** executar o backtest e calibrar a probabilidade, tratar a conta ausente na origem, ligar o CRM em tempo real, agendar o envio no Slack, adicionar controle de acesso por perfil e medir o efeito sobre a conversão do time.

## 7. Registro do uso de IA (resumo; detalhes em `process-log/`)

| Ferramenta | Papel | Decisão humana |
|---|---|---|
| Claude | Auditoria dos dados, nomes, ideias, apresentação | Escolha do desafio e do escopo; conferência dos números |
| Lovable | Geração da aplicação online | Definição das funcionalidades, revisão das telas e do fluxo |
| ChatGPT | Validação independente da tese, dicas de visual, roteiro de testes | Comparação com o mapa mental feito à mão |

Linha do tempo (13/12/2026):

| Horário | Atividade |
|---|---|
| 14h22 | Criação de contas dedicadas e início da análise |
| 14h59 | Leitura do desafio, dos protótipos v1 a v4 e das análises anteriores |
| 15h22 | Brainstorm de ideias e diagnóstico |
| 15h58 | Chegada dos CSVs reais |
| 17h06 | Início da construção |
| 18h00 em diante | Integração com Slack, API de score, apresentação e submissão |

Ajustes e correções feitos ao longo do processo, com apoio de evidências (prints): troca de visual, correção da data de referência e da lógica de negócios parados ("zumbis"), tratamento de conta ausente, melhoria dos testes e padronização da arquitetura.

## 8. Estrutura desta submissão

```
submissions/italo-araujo/
├── README.md
├── solution/     link e/ou código da aplicação, script de cálculo e dados usados
├── process-log/  evidências do uso de IA e decisões (prints, diário)
└── docs/         apresentação e documento de evidências, ambos em PDF
```
