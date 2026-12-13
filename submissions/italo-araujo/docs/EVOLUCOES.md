# Evoluções após o documento de evidências

Este arquivo complementa o PDF desta pasta, **Evidência dos trabalhos - 13122026.pdf**. O PDF fica como está, porque registra o planejamento daquele momento. As evoluções feitas depois estão abaixo.

## 1. O que deixou de ser backlog

Na página 8 do PDF, duas funcionalidades aparecem como **backlog**. As duas já foram entregues e estão funcionando na aplicação (https://negociosentregues.app/):

| Funcionalidade | No PDF | Situação atual | Evidência |
|---|---|---|---|
| **AI Copilot**: consulta ao pipeline em linguagem natural | Backlog | **Entregue** (Comercial → Consulta) | [EVIDENCIAS.md, seção 1](../solution/EVIDENCIAS.md) |
| **Revenue Simulator**: simulação de cenários comerciais | Backlog | **Entregue** (Comercial → Simulador) | [EVIDENCIAS.md, seção 2](../solution/EVIDENCIAS.md) |
| **Next Best Action**: próxima melhor ação por negócio | Funcionalidade planejada | **Entregue**, com filtros e plano do dia para baixar | [EVIDENCIAS.md, seção 3](../solution/EVIDENCIAS.md) |

O [README da submissão](../README.md) já foi atualizado: o item 6 das limitações e a tabela de páginas principais mostram essas entregas.

## 2. Como as evoluções foram registradas no Git

Toda evolução passou pelo mesmo ciclo, sempre na branch `submission/italo-araujo`. As mudanças entram no [Pull Request #260](https://github.com/Gestao-Quatro-Ponto-Zero/ai-master-challenge/pull/260) sem abrir outro PR, como pede a regra do G4 de um PR por pessoa.

Histórico real dos commits (horário de Brasília, 13/12/2026):

| Horário | Commit | O que foi feito |
|---|---|---|
| 19h18 | `6d15976` | README da submissão |
| 19h18 | `547c9ff` | Apresentação e documento de evidências em `docs/` |
| 19h20 | `817e031` | Documento de evidências em `process-log/` |
| 19h21 | `e733204` | Nome da apresentação alinhado ao README |
| 19h34 | `a1a773f`, `d209995`, `65b5b79` | `SUBMISSAO.md`, `solution/README.md` e `process-log/README.md` |
| 19h55 | `b598685`, `0a7c6ba`, `1dd4023` | Evidência do AI Copilot (print + `EVIDENCIAS.md`) |
| 19h56 | `1d36cad`, `93e02a8`, `5ce4855` | Evidência do Revenue Simulator |
| 19h59 | `3ba6c31`, `4cda551`, `f4c0e5f` | Evidência do Next Best Action |
| 20h01 | `820a332` | README: AI Copilot e Revenue Simulator saem do backlog |

Cada evolução tem três passos ligados entre si: o **print da tela funcionando**, a **explicação** em `EVIDENCIAS.md` e o **ajuste da documentação**. Qualquer pessoa consegue refazer esse caminho pelo histórico do PR.

## 3. Metodologia proposta para as próximas evoluções

O mesmo fluxo serve para continuar evoluindo a solução com controle e rastreabilidade:

1. **Backlog como issue.** Cada evolução vira uma issue com objetivo de negócio, critério de aceite e a evidência esperada. Exemplo: "Backtest do score: o top 20% do score captura X% da receita ganha".
2. **Uma branch por evolução.** Fora das regras deste desafio, cada evolução tem a sua branch, por exemplo `feature/backtest-score` ou `feature/calibracao-probabilidade`.
3. **Commits pequenos e descritivos.** Um commit para cada passo, com prefixos claros como `Evidência:`, `README:` e `Fix:`.
4. **Evidência junto com a entrega.** Toda funcionalidade nova leva um print em `solution/screenshots/` e uma seção em `solution/EVIDENCIAS.md`.
5. **Documentação no mesmo ciclo.** README, limitações e backlog são atualizados no mesmo PR da funcionalidade, para a documentação não ficar defasada.
6. **Pull Request como revisão.** Ninguém altera a versão principal direto. O PR mostra o que mudou e por quê, e passa por revisão antes do merge.
7. **Versões com tags.** Cada marco ganha uma tag e uma entrada no histórico de mudanças, por exemplo `v1.0` para a entrega inicial e `v1.1` para AI Copilot, Revenue Simulator e Next Best Action.
8. **Registros originais preservados.** Documentos de uma data, como este PDF, não são reescritos. As evoluções entram como arquivos complementares, como este.

Exemplo do ciclo em linha de comando:

```bash
git checkout -b feature/backtest-score
# implementa, gera o print e atualiza EVIDENCIAS.md e README.md
git add solution/ README.md
git commit -m "Evidência: backtest do score (top 20% x receita ganha)"
git push origin feature/backtest-score
# abre o Pull Request para revisão e, depois de aprovado, faz o merge
git tag -a v1.2 -m "Backtest e calibração da probabilidade"
```

> Observação: a aplicação foi construída no Lovable, e o código dela não está neste repositório. Aqui ficam a documentação e as evidências. O mesmo fluxo se aplica ao código quando ele for sincronizado com um repositório Git.

## 4. Próximas evoluções no backlog

- Backtest do score e calibração da probabilidade de ganho.
- Tratamento, na origem, das contas ausentes (68% dos negócios abertos).
- Integração com o CRM em tempo real.
- Envio agendado das prioridades no Slack.
- Controle de acesso por perfil.
- Medição do efeito sobre a conversão do time.

---

**Autor:** Ítalo Araújo · [LinkedIn](https://www.linkedin.com/in/italoruanns) · [italorsaraujo.com.br](https://italorsaraujo.com.br/): conteúdos sobre negócios, TI e IA.
