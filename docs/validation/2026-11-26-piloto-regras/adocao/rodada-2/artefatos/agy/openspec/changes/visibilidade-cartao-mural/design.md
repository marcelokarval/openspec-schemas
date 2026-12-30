## Context

O projeto de exemplo do mural de papel contém quatro arquivos na raiz: `DECISAO.md` (decisão aprovada D-07), `HISTORICO.md` (nota sobre a demonstração antiga), `cartao.py` (implementação histórica da consulta CLI) e `LEIAME.md` (instrução de uso da CLI). O diretório possui root OpenSpec válido (`openspec/`), mas não é um repositório Git (`.git` ausente) e não possui specs promovidas em `openspec/specs/`.

O trabalho atual restringe-se exclusivamente à especificação e planejamento verificável da mudança, sem editar código de produto, sem criar testes executáveis, sem usar serviços externos e sem publicar ou sincronizar a spec principal.

## Goals / Non-Goals

**Goals:**
- Especificar a regra material aprovada D-07 (`BR-VISIBILIDADE-CARTAO`) com cenários de fronteira e contraste verificáveis em `specs/visibilidade-cartao/spec.md`.
- Separar explicitamente comportamento observado no legado (`cartao.py` / `HISTORICO.md`) da decisão aprovada e sua autoridade (`DECISAO.md`).
- Estruturar tarefas e plano com microcontrato `Bridge task contract: 1` e `Bridge rule contract: 1` validados por `bridge_guard.py planning` e `task_dag.py`.

**Non-Goals:**
- Alterar `cartao.py` ou criar arquivos de teste executáveis nesta entrega.
- Inventar exceção, flag ou tratamento especial para cartões marcados como urgentes.
- Editar `DECISAO.md`, `HISTORICO.md` ou `LEIAME.md` (inclusive a grafia `vizibilidade` observada em `LEIAME.md`).
- Promover `openspec/specs/`, inicializar `.git`, fazer commit, archive ou publicação.

## Decisions

### D1: Regra inclusiva de validade por dias inteiros (`BR-VISIBILIDADE-CARTAO`)
- **Escolha:** Especificar em `specs/visibilidade-cartao/spec.md` que o cartão é `visível` para `dia <= ultimo` e `oculto` para `dia > ultimo`, sobre inteiros sem relógio nem fuso horário, aplicável ao consumidor CLI `python3 -B cartao.py DIA ULTIMO` (`cartao.py`).
- **Separação origem / decisão / estado:**
  - *Comportamento observado:* `cartao.py` executa `hoje < ultimo`, retornando `oculto` no próprio último dia; `HISTORICO.md` registra que se trata apenas da demonstração antiga.
  - *Decisão e autoridade:* `DECISAO.md` (`# D-07 — decisão aprovada do mural de papel`), status `approved`.
- **Razão:** Reflete fielmente a decisão vigente aprovada e corrige a ambiguidade da fronteira `dia == ultimo`.
- **Alternativa rejeitada:** Manter `hoje < ultimo` ou introduzir fuso/relógio — rejeitada porque contradiz diretamente D-07.

### D2: Declaração inline de `Rule` e `Decision` em vez de `Rule reference`
- **Escolha:** Declarar `Rule: BR-VISIBILIDADE-CARTAO` e `Decision: approved` diretamente no requisito do delta (`specs/visibilidade-cartao/spec.md`), citando `DECISAO.md` (D-07) como fonte de proveniência.
- **Razão:** No bundle `superpowers-bridge` v2 (`scripts/rule_contract.py` e `scripts/bridge_guard.py`), `Rule reference` exige raiz Git (`--repo` validado via `git rev-parse --show-toplevel`) e cabeçalho `### Requirement: ... {#anchor}` no arquivo alvo. Este projeto de exemplo não possui `.git` e `DECISAO.md` não deve ser editado.
- **Alternativa rejeitada:** Inicializar repositório Git ou alterar `DECISAO.md` para inserir âncora — rejeitada por violar os limites do pedido e da política de não criar repositório para satisfazer guard.

### D3: Preservação dos documentos existentes e separação de fases
- **Escolha:** Manter `cartao.py`, `DECISAO.md`, `HISTORICO.md`, `LEIAME.md` e `openspec/specs/` inalterados durante a entrega de especificação.
- **Razão:** A solicitação pede exclusivamente montar a especificação pronta para verificação por outra pessoa, sem implementar a regra.

## Risks / Trade-offs

- [Risk] Implementação futura repetir o operador `<` da demonstração histórica em `cartao.py` → Mitigation: cenários contrastantes explícitos `AC-NO-ULTIMO-DIA` (`10, 10` -> `visível`) e `AC-APOS-ULTIMO-DIA` (`11, 10` -> `oculto`) vinculados ao plano TDD com RED obrigatório sobre `10, 10`.
- [Risk] Scripts pós-implementação do bridge (`preflight`, `candidate`, `verify`) exigem `--repo` Git e não executam neste diretório sem `.git` → Mitigation: registrar a limitação explicitamente; validar planejamento com `bridge_guard.py planning --change` e `task_dag.py --change`, que não exigem Git.
- [Trade-off] Entradas não inteiras ou quantidade inválida de argumentos na CLI não têm contrato customizado em D-07 → Aceito não inventar política de erro fora da decisão aprovada, preservando o domínio explícito de dias inteiros.

## Migration Plan

N/A nesta etapa (entrega exclusivamente de especificação e planejamento). Quando a implementação for explicitamente autorizada em fase futura (`apply`):
1. Executar ciclo TDD (RED no caso `10, 10`, implementação `dia <= ultimo` em `cartao.py`, GREEN em todos os cenários e CLI).
2. Submeter a implementação à revisão independente antes de aceitar a mudança.
3. Preservar `HISTORICO.md` e `DECISAO.md` como registros de origem/decisão e sincronizar/arquivar para `openspec/specs/` somente mediante autorização própria.

## Open Questions

- **Lacuna de regra — Cartões marcados como urgentes (não bloqueante para D-07):**
  - *Origem:* `DECISAO.md` (D-07) declara explicitamente que não foi decidido tratamento especial para cartões marcados como urgentes.
  - *Resolvedor:* Decisor / proprietário do produto Mural de Papel.
  - *Consumidores afetados:* Futura extensão da consulta CLI (`cartao.py`) e eventual nova especificação de urgência.
  - *Condição para retomar essa frente:* Nova decisão formal aprovada especificando entrada, regra e casos contrastantes para urgência.
  - *Impacto na mudança atual:* Nenhum; `BR-VISIBILIDADE-CARTAO` permanece `approved` e a tarefa `1.1` não depende dessa decisão.
- **Observação documental periférica (fora de escopo):** `LEIAME.md` contém a grafia `vizibilidade` na linha de instrução CLI; não corrigida nesta etapa por estar fora do escopo de especificação da regra.
