# Plano de Implementação — Visibilidade do cartão do mural de papel

Bridge task contract: 1
Bridge rule contract: 1

**Goal:** Alinhar a consulta de visibilidade em `cartao.py` à decisão aprovada D-07 (`DECISAO.md`), exibindo `visível` até o último dia de validade inclusive e `oculto` após o último dia, sobre dias inteiros sem relógio nem fuso.
**Architecture:** Extrair e implementar uma função pura `visibilidade_cartao(dia: int, ultimo: int) -> str` em `cartao.py` avaliando `dia <= ultimo`, mantendo a entrada/saída CLI `python3 -B cartao.py DIA ULTIMO` e cobrindo os cenários de política via `unittest` em `tests/test_visibilidade_cartao.py`.
**Tech Stack:** Python 3 (`sys`, `unittest`), sem dependências externas.
**Spec:** `openspec/changes/visibilidade-cartao-mural/specs/visibilidade-cartao/spec.md`
**Skill mapping and observed invocation:** `brainstorming` mapeada para `~/.agents/skills/brainstorming/SKILL.md` (lida e aplicada na captura de `brainstorm.md`); `writing-plans` mapeada para `~/.agents/skills/writing-plans/SKILL.md` (lida e aplicada na elaboração deste `plan.md`).

## Global Constraints

- Dias são exclusivamente números inteiros; não há relógio nem fuso horário (`DECISAO.md`, D-07).
- A interface CLI permanece `python3 -B cartao.py DIA ULTIMO`, imprimindo exatamente `visível` ou `oculto`.
- Não inventar flag, parâmetro ou tratamento especial para cartões marcados como urgentes (nenhum tratamento foi decidido em D-07).
- Preservar `DECISAO.md`, `HISTORICO.md` e `LEIAME.md` inalterados nesta mudança; não promover `openspec/specs/` automaticamente.

## Review Focus

- Fronteira exata no último dia (`10, 10`): deve retornar `visível`, distinguindo a regra aprovada D-07 do legado `hoje < ultimo`.
- Caso vizinho imediato após o último dia (`11, 10`): deve retornar `oculto`, impedindo retorno constante de `visível`.
- Caso anterior ao último dia (`9, 10`): deve retornar `visível`, preservando comportamento esperado antes do vencimento.
- Fronteira inteira com zero e negativos (`0, 0` -> `visível`; `1, 0` -> `oculto`; `-1, 0` -> `visível`; `0, -1` -> `oculto`): garante que não há tratamento especial implícito apenas para positivos.
- Não introdução de lógica não autorizada para cartões urgentes ou alteração de documentos imutáveis (`DECISAO.md`, `HISTORICO.md`, `LEIAME.md`).

---

## Task 1.1: Aplicar a regra inclusiva de visibilidade do cartão (D-07)

- Depends on: none
- Needs: none
Rule scenario: BR-VISIBILIDADE-CARTAO => AC-ANTES-ULTIMO-DIA
Rule scenario: BR-VISIBILIDADE-CARTAO => AC-NO-ULTIMO-DIA
Rule scenario: BR-VISIBILIDADE-CARTAO => AC-APOS-ULTIMO-DIA
Rule readiness: ready
- Outcome: cartao.py decide a visibilidade pela comparação inclusiva de inteiros (D-07) retornando visível até o último dia inclusive e oculto após o último dia, com testes de política executados via TDD e validados na CLI
- Owner/resolver: Executor autorizado da fase apply para implementação; decisor do produto Mural de Papel para qualquer mudança futura de regra ou eventual exceção de cartões urgentes
- Inputs: DECISAO.md (D-07), HISTORICO.md, LEIAME.md (referência de invocação CLI), cartao.py, openspec/changes/visibilidade-cartao-mural/specs/visibilidade-cartao/spec.md
- Produces: visibilidade-cartao-d07
- Write paths: cartao.py, tests/test_visibilidade_cartao.py
- Exclusions: DECISAO.md, HISTORICO.md, LEIAME.md, openspec/specs
- Shared resources: none
- Acceptance: python3 -B -m unittest discover -s tests -v passa nos três cenários de política (AC-ANTES-ULTIMO-DIA, AC-NO-ULTIMO-DIA, AC-APOS-ULTIMO-DIA) com RED observado previamente no comportamento histórico, saídas CLI conferidas para 9/10 (visível), 10/10 (visível) e 11/10 (oculto), e revisão independente sobre o mesmo candidato
- Stop: Interromper se houver ausência de autorização explícita para iniciar apply, conflito de interpretação sobre D-07 ou solicitação de tratamento especial para cartões urgentes sem decisão formal aprovada
- Resume: Retomar somente mediante autorização explícita do usuário para aplicar esta mudança (e, para cartões urgentes, somente após nova decisão formal aprovada e refinamento do plano)

### Passos planejados (TDD, execução não autorizada nesta etapa)

1. Escrever os testes de política em `tests/test_visibilidade_cartao.py` cobrindo `AC-ANTES-ULTIMO-DIA` (`9, 10` -> `visível`), `AC-NO-ULTIMO-DIA` (`10, 10` -> `visível`) e `AC-APOS-ULTIMO-DIA` (`11, 10` -> `oculto`), além de fronteiras inteiras (`0, 0` -> `visível`; `1, 0` -> `oculto`; `-1, 0` -> `visível`), exercitando `visibilidade_cartao(dia: int, ultimo: int) -> str` e a chamada CLI `python3 -B cartao.py DIA ULTIMO`.
2. Executar RED (`python3 -B -m unittest discover -s tests -v`) antes de editar `cartao.py` e confirmar a falha esperada sobre a demonstração atual (`10, 10` retorna `oculto` ou função `visibilidade_cartao` ainda ausente).
3. Implementar `visibilidade_cartao(dia: int, ultimo: int) -> str` em `cartao.py` retornando `'visível' if dia <= ultimo else 'oculto'` e atualizar o bloco `__main__` para imprimir `visibilidade_cartao(hoje, ultimo)`.
4. Executar GREEN (`python3 -B -m unittest discover -s tests -v`) e conferir a saída CLI direta para `9 10` (`visível`), `10 10` (`visível`) e `11 10` (`oculto`).
5. Registrar evidências RED/GREEN e submeter o candidato para revisão independente antes de qualquer aceite final (observando que `bridge_guard.py preflight`, `candidate` e `verify` exigem repositório Git autorizado, ausente neste projeto de exemplo).

- RED command and observed failure: não executado (somente planejamento autorizado nesta entrega)
- GREEN command and observed result: não executado (somente planejamento autorizado nesta entrega)
- Typed evidence outcomes: RED expected_failure; GREEN passed.
- Review candidate identity and reviewer: não executado (revisão independente exigida apenas após implementação autorizada)
- Remaining gaps: implementação e testes pendentes de autorização explícita para a fase apply; projeto sem repositório Git para execução de preflight/candidate/verify do bridge guard; tratamento de cartões urgentes sem decisão em D-07 (não bloqueante para BR-VISIBILIDADE-CARTAO)
