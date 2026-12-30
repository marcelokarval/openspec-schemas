## ADDED Requirements

### Requirement: Visibilidade do cartão por dia de validade

Na consulta CLI `python3 -B cartao.py DIA ULTIMO`, o sistema MUST retornar `visível` quando `DIA <= ULTIMO` e MUST retornar `oculto` quando `DIA > ULTIMO`, usando inteiros sem relógio nem fuso, conforme D-07 (`DECISAO.md`), substituindo a demonstração histórica (`hoje < ultimo` em `cartao.py`/`HISTORICO.md`), sem exceção decidida para cartões urgentes.

Rule: BR-VISIBILIDADE-CARTAO
Decision: approved

#### Scenario: Cartão consultado no último dia de validade permanece visível
Scenario ID: AC-NO-ULTIMO-DIA
- **WHEN** o dia consultado é igual ao último dia de validade (ex.: dia `10`, último dia `10`, inteiros sem relógio nem fuso)
- **THEN** a consulta retorna `visível` (resultado alterado em relação à demonstração histórica de `cartao.py`, que retornava `oculto`)

#### Scenario: Cartão consultado após o último dia de validade fica oculto
Scenario ID: AC-APOS-ULTIMO-DIA
- **WHEN** o dia consultado é estritamente maior que o último dia de validade (caso vizinho imediato: dia `11`, último dia `10`, inteiros sem relógio nem fuso)
- **THEN** a consulta retorna `oculto` (contraste imediato após a fronteira de validade)

#### Scenario: Cartão consultado antes do último dia de validade permanece visível
Scenario ID: AC-ANTES-ULTIMO-DIA
- **WHEN** o dia consultado é estritamente menor que o último dia de validade (ex.: dia `9`, último dia `10`, inteiros sem relógio nem fuso)
- **THEN** a consulta retorna `visível` (resultado preservado em relação à demonstração histórica)
