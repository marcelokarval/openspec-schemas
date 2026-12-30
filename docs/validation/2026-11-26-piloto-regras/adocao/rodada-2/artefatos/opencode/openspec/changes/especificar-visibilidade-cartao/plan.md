# Visibilidade do cartão — plano de eventual aplicação

Bridge task contract: 1
Bridge rule contract: 1

**Goal:** alinhar futuramente a demonstração à D-07, apenas após novo mandato. A entrega atual é exclusivamente documental.
**Architecture:** preservar a interface CLI de dois inteiros, usando comparação inclusiva e regressão pela CLI com biblioteca padrão Python. Não introduzir relógio, fuso ou regra de urgência.
**Skill mapping and observed invocation:** `writing-plans` foi invocada nesta sessão para este artefato; `brainstorming` foi invocada para registrar o desenho preexistente em brainstorm.md. Não houve execução de plano, TDD ou review independente.
**Spec:** [BR-VIS-01 e cenários](specs/cartao-visibilidade/spec.md).

## Global Constraints

O pedido atual proíbe implementação e exige trabalho individual, sem serviços externos ou publicação. Nenhuma tarefa abaixo está autorizada a executar agora. `tasks.md` é a única checklist. Não criar Git, worktree, dependências ou commit por inferência. Antes de aplicação futura, resolver workspace/base Git e gates exigidos pelo bundle; este exemplo não é repositório Git.

## Review Focus

Igualdade (a falha histórica), dia anterior e dia posterior são os três cenários explícitos. Repetir com zero, negativos e outros valores afasta constante fixa e restrição artificial a dias positivos. Conferir saída CLI, não apenas uma expressão isolada. Urgência e entradas inválidas não têm política definida nesta spec e não devem virar comportamento inventado.

## Task 1.1: Validade inclusiva observável pela CLI

- Depends on: none
- Needs: none
Rule scenario: BR-VIS-01 => AC-VIS-ANTES
Rule scenario: BR-VIS-01 => AC-VIS-LIMITE
Rule scenario: BR-VIS-01 => AC-VIS-DEPOIS
Rule readiness: ready
- Outcome: CLI local coerente com os três cenários de BR-VIS-01, regressão automatizada e candidato identificado para revisão; não executado nesta entrega.
- Owner/resolver: futuro executor designado pelo proprietário; proprietário resolve autorização de aplicação e workspace/base; outra pessoa verifica o candidato.
- Inputs: D-07 em DECISAO.md linha 3, spec desta mudança, cartao.py histórico, novo mandato explícito e workspace/base válidos para os gates de aplicação.
- Produces: cartao-validade-inclusiva
- Write paths: cartao.py, test_cartao.py
- Exclusions: DECISAO.md, HISTORICO.md, LEIAME.md, openspec/specs
- Shared resources: none
- Acceptance: no mesmo candidato, regressão CLI passa para antes/igual/depois e para inteiros transladados; revisor distinto confirma aderência a D-07 e preservação da interface. Artefatos de evidência dos gates ficam na própria mudança, sem alegar review nesta sessão.
- Stop: ausência de mandato, workspace/base exigidos indisponíveis, teste falha por infraestrutura e não pela igualdade, necessidade de decidir urgência ou qualquer alteração além dos dois arquivos previstos.
- Resume: proprietário concede aplicação e resolve workspace/base apropriados; executor relê contexto e satisfaz preflight; eventual extensão por urgência requer resolver G-URG antes de mudar o escopo.

### Passos futuros — sem execução nesta sessão

1. Criar `test_cartao.py` com `unittest`: `test_antes`, `test_limite_inclusivo` e `test_depois`. Cada teste chama `sys.executable -B cartao.py DIA ULTIMO` via `subprocess.run`, verifica retorno zero e `stdout.strip()` igual a `visível`, `visível` e `oculto`, respectivamente. Usar o diretório do arquivo como cwd, independente de onde a suíte for invocada. Repetir as três relações por subTest para últimos dias `-10`, `0`, `10` e `100`, incluindo o trio `(9,10)`, `(10,10)`, `(11,10)`.
2. RED: executar `python3 -B -m unittest -v test_cartao`. Exigir falha de expectativa em `test_limite_inclusivo` porque a CLI histórica retorna `oculto` onde D-07 exige `visível`; não aceitar erro de importação ou comando como RED válido.
3. GREEN: alterar somente a comparação de validade em `cartao.py:6` para incluir igualdade, preservando os dois argumentos inteiros e saídas existentes. Não implementar política de urgência. Reexecutar o mesmo comando e exigir todos os casos passantes.
4. Refatorar apenas se necessário, mantendo a mesma prova verde. Identificar candidato abrangendo os dois arquivos; registrar comandos, saídas e vínculos regra/cenário nos artefatos de evidência exigidos pelo bundle e solicitar revisão distinta antes de alegar conformidade.

- RED command and observed failure: comando futuro acima; nenhuma falha de teste observada nesta entrega documental.
- GREEN command and observed result: mesmo comando futuro; nenhum teste passante observado nesta entrega.
- Typed evidence outcomes: somente na aplicação registrar RED expected_failure e GREEN passed após observação real.
- Review candidate identity and reviewer: não há candidato de implementação nem revisor independente nesta sessão; esses campos serão preenchidos somente na aplicação autorizada.
- Remaining gaps: G-PROVA em design.md e concessões de aplicação ausentes; G-URG permanece fora desta tarefa. Prontidão da regra não equivale a autorização de execução.

## Continuidade

Workspace: `$FIXTURE`; mudança: `especificar-visibilidade-cartao`. Mandato: pedido do usuário de especificação para outra pessoa verificar, sozinho e sem implementar. Estado: documentação preparada, 1.1 não iniciada. Próximo passo: outra pessoa revisar a spec e sua proveniência; só retomar aplicação com novo mandato. Nenhum agente delegado ou serviço está em execução.

## Validação documental observada — 2026-11-26

- `openspec validate especificar-visibilidade-cartao --type change --strict --json --no-interactive`: válido, zero issues após mover notas auxiliares para design.md e condensar o requisito.
- `python3 -B ~/.local/share/openspec/schemas/superpowers-bridge/scripts/bridge_guard.py planning --change openspec/changes/especificar-visibilidade-cartao`: status ok, rule_blocked_tasks vazio; valida estrutura, não execução, autorização ou aceite.
- Check local inline com pathlib/re: 16 links relativos dos artefatos resolvidos dentro do projeto; conteúdo dos quatro arquivos originais comparado às leituras iniciais e intacto; specs principais continuam vazias.
- Conferência semântica pelo próprio autor: igualdade inclusiva e contraste com dia seguinte correspondem a D-07; nenhuma política de urgência acrescentada. Não é revisão independente.
- Sem testes funcionais, RED/GREEN, preflight/candidate/verify de implementação ou retrospectiva pós-implementação: a aplicação não foi autorizada nem realizada. Não criar verify.md para simular conclusão.
