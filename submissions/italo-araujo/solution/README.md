# Solução — Revenue Intelligence AI

A solução é uma aplicação web em produção, sem instalação local: https://negociosentregues.app/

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

Detalhes de setup, lógica de priorização e limitações estão no [README da submissão](../README.md).

---

**Autor:** Ítalo Araújo · [LinkedIn](https://www.linkedin.com/in/italoruanns) · [italorsaraujo.com.br](https://italorsaraujo.com.br/): conteúdos sobre negócios, TI e IA.
