## ADDED Requirements

### Requirement: Visibilidade até o último dia de validade
Rule: BR-VALIDADE
Decision: approved

Para dois dias inteiros, o mural DEVE (SHALL) responder `visível` se o dia consultado for menor ou igual ao último dia de validade e `oculto` se for maior. A comparação usa apenas os dois dias, sem relógio nem fuso horário.

Fonte: [D-07](../../../../../DECISAO.md). A decisão não define exceção para urgência. A [demonstração histórica](../../brainstorm.md) diverge no último dia.

#### Scenario: Consulta na véspera do vencimento
Scenario ID: AC-ANTES

- **WHEN** o dia consultado é 9 e o último dia de validade é 10
- **THEN** o mural responde `visível`.

#### Scenario: Consulta no próprio dia do vencimento
Scenario ID: AC-LIMITE

- **WHEN** o dia consultado é 10 e o último dia de validade é 10
- **THEN** o mural responde `visível`.

#### Scenario: Consulta no primeiro dia após o vencimento
Scenario ID: AC-DEPOIS

- **WHEN** o dia consultado é 11 e o último dia de validade continua sendo 10
- **THEN** o mural responde `oculto`.
