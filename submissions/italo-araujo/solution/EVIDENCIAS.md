# Evidências da solução em funcionamento

Telas reais da aplicação em produção (https://negociosentregues.app/), com os dados reais do CRM do desafio.

## 1. Consulta ao pipeline em linguagem natural

![Consulta ao pipeline em linguagem natural](./screenshots/01-consulta-linguagem-natural.png)

**Página:** Comercial → Consulta (`negociosentregues.app/consulta`) · **Data:** 13/12/2026

O vendedor ou gestor faz uma pergunta como faria a um analista. No exemplo, a pergunta foi: *"Qual venda deve ser atacada hoje?"*. A base usada foi "Dados reais do CRM".

**O que a resposta mostra:**

- A oportunidade prioritária: **1LY8CAXD**, da vendedora Rosalina Dieter, conta Betasoloin, produto GTK 500.
- A classificação **"Atacar agora"**, com score **100**, chance de **80%** e receita esperada de **$21.418**.
- O motivo do score, fator por fator, a partir de uma base de 40 pontos:
  - Valor do negócio: **+35** (preço de tabela do GTK 500: $26.768)
  - Histórico da vendedora neste produto: **+13** (converte 72% em GTK 500, contra a média geral de 63%)
  - Histórico da conta: **+0** (Betasoloin fechou 63% dos negócios anteriores)
  - Estágio em negociação: **+10** (já houve engajamento com o cliente)
  - Tempo no pipeline: **+11**
- Um aviso honesto: os dados vão até o fim de 2017 e não permitem confirmar se a prioridade continua válida hoje. A resposta informa que analisou 60 negócios e pede que o usuário confira os fatores antes de decidir.

**Por que é relevante:** a IA não responde "de cabeça". Cada negócio citado traz os fatores do score, para o vendedor entender e conferir a recomendação. Isso atende ao requisito de explicabilidade do desafio.

Outras perguntas sugeridas na tela: "Quais 5 negócios devo atacar esta semana?", "Qual região tem mais receita esperada?", "Quais negócios do GTK 500 estão parados?" e "Por que o vendedor Darcel Schlecht tem tantos negócios prioritários?".

> Esta funcionalidade aparecia como backlog ("AI Copilot") no planejamento inicial e já está disponível na aplicação.

## 2. Simulação de cenários comerciais (Revenue Simulator)

![Simulação de cenários comerciais](./screenshots/02-simulador-cenarios-comerciais.png)

**Página:** Comercial → Simulador (`negociosentregues.app/simulador`) · **Data:** 13/12/2026

O gestor ajusta alavancas comerciais e vê na hora como muda a receita esperada do pipeline aberto. A receita esperada é a soma de chance de ganho × valor de cada negócio. A base usada foi "Dados reais do CRM".

**Alavancas disponíveis:** variação na chance de ganho, variação no valor dos negócios, negócios parados recuperados e score mínimo para trabalhar um negócio. Há também cenários prontos: Atual, Conservador, Foco nos prioritários e Otimista.

**Cenário da tela:** chance de ganho +15%, valor dos negócios 0%, parados recuperados 0% e score mínimo 50.

| Indicador | Valor |
|---|---|
| Receita esperada atual | **$1.160.556** |
| Receita no cenário | **$1.223.057** |
| Diferença | **+$62.501** |
| Negócios trabalhados | **596** |

**Como a simulação é calculada:** a chance de cada negócio é multiplicada pela variação escolhida, com limite de 95%. O valor é ajustado pela variação de ticket. Negócios abaixo do score mínimo deixam de contar, e os parados recuperados entram com $0. A própria tela avisa que é uma simulação, não uma previsão garantida.

**Por que é relevante:** o gestor deixa de discutir metas no feeling e passa a comparar cenários com números do próprio pipeline. Por exemplo, ele vê quanto vale aumentar a conversão versus focar só nos negócios com score alto.

> Esta funcionalidade aparecia como backlog ("Revenue Simulator") no planejamento inicial e já está disponível na aplicação.

## 3. Próxima melhor ação, negócio por negócio (Next Best Action)

![Próxima melhor ação com filtros](./screenshots/03-proxima-melhor-acao.png)

**Página:** Comercial → Next Best Action · **Data:** 13/12/2026

A prioridade vira execução. Para cada negócio, a recomendação diz o que fazer, por qual canal, quando agir e como conduzir o contato. A recomendação não altera o score nem a chance de ganho, e a referência histórica é 31/12/2017.

**Filtros combináveis:** base de dados, vendedor, tipo de ação e busca por conta, produto ou ID. Na tela, os filtros estão em "Dados reais do CRM", vendedor **Darcel Schlecht** e "Todas as ações".

| Indicador do recorte | Valor | Significado |
|---|---|---|
| Negócios na fila | **194** | no recorte atual |
| Ações para hoje | **86** | prioridade ou requalificação |
| Para requalificar | **83** | além do ciclo histórico |
| Receita esperada | **$380k** | chance × valor, não realizada |

**Primeira ação da fila:**

- **Finjob · GTX Plus Pro** (XETF5BVH), de Darcel Schlecht: score **81**, faixa **"Atacar agora"**, chance de **76%** e **$4.166** de receita esperada.
- **Próxima ação:** agendar reunião de descoberta hoje.
- **Motivo:** alto potencial ainda não engajado. Cada dia sem contato é um negócio esfriando.
- **Canal e prazo:** telefone e e-mail, hoje. Cada cartão também abre o objetivo, as etapas e um roteiro de contato.

O botão **"Baixar plano do dia"** exporta a fila de ações para o vendedor trabalhar fora da aplicação.

**Por que é relevante:** responde ao pedido da Head de RevOps, de que o vendedor abra a ferramenta e saiba onde focar. Em vez de só ordenar negócios, a tela diz qual é a próxima ação concreta e separa o que deve ser atacado do que deve ser requalificado.

---

**Autor:** Ítalo Araújo · [LinkedIn](https://www.linkedin.com/in/italoruanns) · [italorsaraujo.com.br](https://italorsaraujo.com.br/): conteúdos sobre negócios, TI e IA.
