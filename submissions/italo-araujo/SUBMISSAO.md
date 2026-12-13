# Submissão — Ítalo Araújo — Challenge 003 (Lead Scorer / RevOps)

Concluí minha submissão do AI Master Challenge. Escolhi o Challenge 003 (Lead Scorer / RevOps). A entrega já está no repositório oficial do G4, pelo Pull Request, como pede o guia de submissão.

> **Sobre o autor:** Ítalo Araújo, com quase 20 anos unindo estratégia de negócios, tecnologia e dados. Escrevo sobre negócios, TI e IA no site **[italorsaraujo.com.br](https://italorsaraujo.com.br/)** e no **[LinkedIn](https://www.linkedin.com/in/italoruanns)**.

## 1. Onde está a entrega

- **Pull Request #260:** https://github.com/Gestao-Quatro-Ponto-Zero/ai-master-challenge/pull/260
- **Título:** [Submission] Ítalo Araújo — Challenge 003
- **Branch:** `submission/italo-araujo` (fork em `solucoesnegociosentregas/ai-master-challenge`)
- Todos os arquivos estão dentro de `submissions/italo-araujo/`:
  - `README.md`: resumo, setup, lógica de priorização, dados, limitações e uso de IA
  - `process-log/`: documento "Evidência dos trabalhos", que é o diário do processo com prints, decisões e uso de IA
  - `docs/`: a apresentação da solução e o documento de evidências

## 2. A solução: Revenue Intelligence AI

O problema era um time de 35 vendedores, com 85 contas, 7 produtos e cerca de 8.800 oportunidades, priorizando "no feeling". Em vez de um notebook, a resposta é uma aplicação web em produção. O vendedor abre a aplicação, vê o pipeline e sabe onde focar.

- **Aplicação online:** https://negociosentregues.app/
- Usa os dados reais do CRM do desafio, com as quatro tabelas integradas e as 8.800 oportunidades.
- Calcula um score de 0 a 100 por oportunidade e explica cada fator: valor, histórico do vendedor no produto, estágio, tempo no pipeline, conta e produto.
- Estima a chance de ganho e a receita esperada (chance × valor), e distribui as oportunidades em faixas de prioridade, como "Atacar agora".
- Marca como "para requalificar" os negócios parados há mais de 138 dias, que é o maior ciclo de um negócio fechado. Assim, eles não aparecem como prioridade.
- **Visão do vendedor:** Meu foco, pipeline em Kanban e lista, filtros e próxima ação sugerida em cada cartão.
- **Visão do gestor:** relatórios por vendedor, gerente, região, produto e conta, além da saúde do pipeline.
- **Ferramentas:** exportações, linha de comando, uma API de score com explicação e o envio das prioridades do dia para o Slack.
- **Governança:** acesso com aprovação do administrador e páginas de Arquitetura, Metodologia e Documentação dentro da própria aplicação.

## 3. O que os dados mostraram

- 2.089 negócios abertos. A taxa de ganho entre os encerrados é de cerca de 63%.
- 1.291 dos 1.589 negócios em negociação (81%) passam de 138 dias, sinal de pipeline parado.
- 1.425 dos negócios abertos (68%) estão sem conta informada.
- A conversão varia pouco entre produtos, de 60% a 65%.

## 4. Como acessar

- **Endereço:** https://negociosentregues.app/
- **Usuário de teste do G4:** G4aimaster (já aprovado)
- Por segurança, a senha não está no repositório. Envio por WhatsApp quando solicitarem: +55 61 98140-0289.

## 5. Processo e uso de IA

Comecei pelo problema de negócio, com um mapa mental feito à mão, antes de abrir qualquer ferramenta. Usei o Claude para auditar os dados, o Lovable para construir a aplicação e o ChatGPT para validar a tese de forma independente, sem acesso ao mapa. Todas as decisões, ajustes e correções estão registrados com prints no process log.

## 6. Limitações, declaradas com transparência

O score é uma priorização por regras explicáveis, validada de forma funcional (checklist EV-001 a EV-020) e com conferência dos números sobre os CSVs. O backtest contra resultados históricos e a calibração da probabilidade são os próximos passos, e estão detalhados no README.

---

Fico à disposição para uma demonstração ao vivo ou para aprofundar qualquer ponto da solução.

Muito obrigado pela oportunidade!

**Ítalo Araújo**
WhatsApp: +55 61 98140-0289
LinkedIn: https://www.linkedin.com/in/italoruanns
Site e blog (negócios, TI e IA): https://italorsaraujo.com.br/
GitHub: solucoesnegociosentregas
