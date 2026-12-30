# Visibilidade por validade — delta para revisão

## ADDED Requirements

### Requirement: Visibilidade até o último dia inclusive
Rule: BR-VIS-01
Decision: approved

Para dois dias inteiros, `dia` (consultado) e `ultimo` (último de validade), o mural MUST exibir o cartão se e somente se `dia <= ultimo`; MUST ocultá-lo se `dia > ultimo`. Sem relógio ou fuso. Para quem consulta o mural, a igualdade ainda é visível: autoridade e razão são a validade inclusiva aprovada em [D-07](../../../../../DECISAO.md), linha 3. Proveniência, limites e roteiro de revisão: [design.md](../../design.md).

#### Scenario: Consulta no dia anterior ao último dia
Scenario ID: AC-VIS-ANTES
- **GIVEN** último dia de validade `10`
- **WHEN** o dia consultado é `9`
- **THEN** o cartão é visível, pois `9 < 10`

#### Scenario: Consulta no próprio último dia
Scenario ID: AC-VIS-LIMITE
- **GIVEN** último dia de validade `10`
- **WHEN** o dia consultado é `10`
- **THEN** o cartão é visível, pois `10 = 10` e a validade inclui esse dia

#### Scenario: Consulta no dia seguinte ao último dia
Scenario ID: AC-VIS-DEPOIS
- **GIVEN** último dia de validade `10`
- **WHEN** o dia consultado é `11`
- **THEN** o cartão é oculto, pois `11 > 10`
